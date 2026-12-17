package main

import (
	"bytes"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	"encoding/json"
	"encoding/pem"
	"fmt"
	"io"
	"math/big"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"time"
)

// Report is the operator JSON. Happy-path TLS is not enough.
type Report struct {
	Type       string           `json:"@type"`
	OK         bool             `json:"ok"`
	GoTLS      GoTLS            `json:"go_tls"`
	OpenSSL    *OpenSSLReport   `json:"openssl"`
	Rustls     *RustlsReport    `json:"rustls"`
	Wycheproof WycheproofReport `json:"wycheproof"`
	Note       string           `json:"note"`
}

// RustlsReport is the sibling rustls/ring checker. Not OS libssl.
type RustlsReport struct {
	Present  bool            `json:"present"`
	OK       bool            `json:"ok"`
	Provider string          `json:"provider,omitempty"`
	Detail   string          `json:"detail,omitempty"`
	Body     json.RawMessage `json:"body,omitempty"`
}

type GoTLS struct {
	ValidHandshake           bool   `json:"valid_handshake"`
	InvalidSignatureRejected bool   `json:"invalid_signature_rejected"`
	InvalidSignatureError    string `json:"invalid_signature_error,omitempty"`
}

type OpenSSLReport struct {
	Present                  bool   `json:"present"`
	Version                  string `json:"version,omitempty"`
	InvalidSignatureRejected bool   `json:"invalid_signature_rejected"`
	Detail                   string `json:"detail,omitempty"`
}

func run() (Report, error) {
	rep := Report{
		Type: "ZTE.SslPlatform",
		Note: "Invalid signatures must fail. Go crypto/tls and rustls/ring are not OS libssl. Python ssl is OpenSSL. FIPS CAVP is not this test.",
	}

	caKey, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return rep, err
	}
	leafKey, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return rep, err
	}
	caDER, err := createCert(caKey, nil, caKey, true, "zte-ssl-ca")
	if err != nil {
		return rep, err
	}
	ca, err := x509.ParseCertificate(caDER)
	if err != nil {
		return rep, err
	}
	leafDER, err := createCert(leafKey, ca, caKey, false, "zte-ssl-leaf")
	if err != nil {
		return rep, err
	}
	pool := x509.NewCertPool()
	pool.AddCert(ca)

	good := tls.Certificate{
		Certificate: [][]byte{leafDER, caDER},
		PrivateKey:  leafKey,
	}
	if err := handshake(good, pool); err != nil {
		rep.GoTLS.ValidHandshake = false
		return rep, fmt.Errorf("valid handshake failed: %w", err)
	}
	rep.GoTLS.ValidHandshake = true

	badDER := tamper(leafDER)
	bad := tls.Certificate{
		Certificate: [][]byte{badDER, caDER},
		PrivateKey:  leafKey,
	}
	if err := handshake(bad, pool); err == nil {
		rep.GoTLS.InvalidSignatureRejected = false
		rep.GoTLS.InvalidSignatureError = "handshake succeeded with a tampered signature"
	} else {
		rep.GoTLS.InvalidSignatureRejected = true
		rep.GoTLS.InvalidSignatureError = err.Error()
	}

	rep.OpenSSL = probeOpenSSL(caDER, badDER)
	ossl := ""
	if rep.OpenSSL != nil && rep.OpenSSL.Present {
		if p, err := exec.LookPath("openssl"); err == nil {
			ossl = p
		}
	}
	rep.Wycheproof = runWycheproof(ossl)
	rep.Rustls = probeRustls()
	rep.OK = rep.GoTLS.ValidHandshake && rep.GoTLS.InvalidSignatureRejected && rep.Wycheproof.OK
	if rep.OpenSSL.Present && !rep.OpenSSL.InvalidSignatureRejected {
		rep.OK = false
	}
	if rep.Rustls.Present && !rep.Rustls.OK {
		rep.OK = false
	}
	return rep, nil
}

func probeRustls() *RustlsReport {
	bin := rustlsBin()
	if bin == "" {
		return &RustlsReport{Present: false, Detail: "zte-ssl-platform-rust not built (cargo)"}
	}
	cmd := exec.Command(bin)
	out, err := cmd.Output()
	rep := &RustlsReport{Present: true, Body: json.RawMessage(bytes.TrimSpace(out))}
	if err != nil {
		if ee, ok := err.(*exec.ExitError); ok {
			rep.Detail = string(bytes.TrimSpace(ee.Stderr))
			var body map[string]any
			if json.Unmarshal(out, &body) == nil {
				rep.OK, _ = body["ok"].(bool)
				if p, ok := body["provider"].(string); ok {
					rep.Provider = p
				}
			}
			return rep
		}
		rep.OK = false
		rep.Detail = err.Error()
		return rep
	}
	var body map[string]any
	if err := json.Unmarshal(out, &body); err != nil {
		rep.OK = false
		rep.Detail = err.Error()
		return rep
	}
	rep.OK, _ = body["ok"].(bool)
	if p, ok := body["provider"].(string); ok {
		rep.Provider = p
	}
	return rep
}

func rustlsBin() string {
	if p := os.Getenv("ZTE_SSL_PLATFORM_RUST"); p != "" {
		if _, err := os.Stat(p); err == nil {
			return p
		}
	}
	exe, err := os.Executable()
	if err != nil {
		return ""
	}
	dir := filepath.Dir(exe)
	cands := []string{
		filepath.Join(dir, "zte-ssl-platform-rust"),
		filepath.Join(dir, "..", "..", "rust", "target", "release", "zte-ssl-platform-rust"),
	}
	for _, p := range cands {
		if st, err := os.Stat(p); err == nil && !st.IsDir() {
			return p
		}
	}
	return ""
}

func createCert(pub *ecdsa.PrivateKey, parent *x509.Certificate, parentKey *ecdsa.PrivateKey, isCA bool, cn string) ([]byte, error) {
	serial, err := rand.Int(rand.Reader, new(big.Int).Lsh(big.NewInt(1), 62))
	if err != nil {
		return nil, err
	}
	tpl := &x509.Certificate{
		SerialNumber:          serial,
		Subject:               pkix.Name{CommonName: cn, Organization: []string{"ZTE"}},
		NotBefore:             time.Now().Add(-time.Hour),
		NotAfter:              time.Now().Add(2 * time.Hour),
		KeyUsage:              x509.KeyUsageDigitalSignature,
		ExtKeyUsage:           []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
		BasicConstraintsValid: true,
		IsCA:                  isCA,
		IPAddresses:           []net.IP{net.ParseIP("127.0.0.1")},
	}
	if isCA {
		tpl.KeyUsage |= x509.KeyUsageCertSign
		tpl.ExtKeyUsage = nil
	}
	if parent == nil {
		parent = tpl
	}
	return x509.CreateCertificate(rand.Reader, tpl, parent, &pub.PublicKey, parentKey)
}

func tamper(der []byte) []byte {
	out := make([]byte, len(der))
	copy(out, der)
	if len(out) == 0 {
		return out
	}
	out[len(out)-1] ^= 0xff
	if out[len(out)-1] == der[len(der)-1] && len(out) > 1 {
		out[len(out)-2] ^= 0xff
	}
	return out
}

func handshake(cert tls.Certificate, roots *x509.CertPool) error {
	ln, err := tls.Listen("tcp", "127.0.0.1:0", &tls.Config{
		Certificates: []tls.Certificate{cert},
		MinVersion:   tls.VersionTLS12,
	})
	if err != nil {
		return err
	}
	defer ln.Close()
	errCh := make(chan error, 1)
	go func() {
		c, err := ln.Accept()
		if err != nil {
			errCh <- err
			return
		}
		defer c.Close()
		_, _ = io.Copy(io.Discard, c)
		errCh <- nil
	}()

	d := &tls.Dialer{Config: &tls.Config{
		RootCAs:    roots,
		ServerName: "127.0.0.1",
		MinVersion: tls.VersionTLS12,
	}}
	conn, err := d.Dial("tcp", ln.Addr().String())
	if err != nil {
		return err
	}
	_ = conn.Close()
	select {
	case <-errCh:
	case <-time.After(2 * time.Second):
	}
	return nil
}

func probeOpenSSL(caDER, badDER []byte) *OpenSSLReport {
	path, err := exec.LookPath("openssl")
	if err != nil {
		return &OpenSSLReport{Present: false, Detail: "openssl not on PATH"}
	}
	out, err := exec.Command(path, "version").CombinedOutput()
	rep := &OpenSSLReport{Present: true, Version: string(trimNL(out))}
	dir, err := os.MkdirTemp("", "zte-ssl-platform-*")
	if err != nil {
		rep.Detail = err.Error()
		return rep
	}
	defer os.RemoveAll(dir)
	caPath := filepath.Join(dir, "ca.pem")
	badPath := filepath.Join(dir, "bad.pem")
	if err := os.WriteFile(caPath, pemCert(caDER), 0o600); err != nil {
		rep.Detail = err.Error()
		return rep
	}
	if err := os.WriteFile(badPath, pemCert(badDER), 0o600); err != nil {
		rep.Detail = err.Error()
		return rep
	}
	cmd := exec.Command(path, "verify", "-CAfile", caPath, badPath)
	vout, verr := cmd.CombinedOutput()
	rep.Detail = string(trimNL(vout))
	if verr != nil {
		rep.InvalidSignatureRejected = true
		return rep
	}
	rep.InvalidSignatureRejected = false
	if rep.Detail == "" {
		rep.Detail = "openssl verify succeeded on a tampered signature"
	}
	return rep
}

func pemCert(der []byte) []byte {
	return pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der})
}

func trimNL(b []byte) []byte {
	for len(b) > 0 && (b[len(b)-1] == '\n' || b[len(b)-1] == '\r') {
		b = b[:len(b)-1]
	}
	return b
}
