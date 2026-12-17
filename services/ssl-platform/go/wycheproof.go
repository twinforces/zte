package main

import (
	"crypto"
	"crypto/ecdsa"
	"crypto/rsa"
	"crypto/x509"
	"embed"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path"
	"path/filepath"
	"strings"
)

//go:embed testdata/wycheproof/*.json
var wycheproofFS embed.FS

type wycheproofFile struct {
	Algorithm  string          `json:"algorithm"`
	TestGroups []wycheproofGrp `json:"testGroups"`
}

type wycheproofGrp struct {
	Type         string           `json:"type"`
	SHA          string           `json:"sha"`
	PublicKeyPEM string           `json:"publicKeyPem"`
	Tests        []wycheproofCase `json:"tests"`
}

type wycheproofCase struct {
	TcID    int      `json:"tcId"`
	Comment string   `json:"comment"`
	Msg     string   `json:"msg"`
	Sig     string   `json:"sig"`
	Result  string   `json:"result"`
	Flags   []string `json:"flags"`
}

// WycheproofReport is C2SP vectors through this host's verifiers.
type WycheproofReport struct {
	OK      bool          `json:"ok"`
	Source  string        `json:"source"`
	Suites  []SuiteReport `json:"suites"`
	Summary string        `json:"summary"`
}

type SuiteReport struct {
	File    string        `json:"file"`
	Go      DriverReport  `json:"go"`
	OpenSSL *DriverReport `json:"openssl,omitempty"`
}

type DriverReport struct {
	ValidOK         int      `json:"valid_ok"`
	ValidFail       []int    `json:"valid_fail,omitempty"`
	InvalidRejected int      `json:"invalid_rejected"`
	InvalidAccepted []int    `json:"invalid_accepted,omitempty"`
	Acceptable      int      `json:"acceptable"`
	FirstFailures   []string `json:"first_failures,omitempty"`
}

func (d DriverReport) ok() bool {
	return len(d.ValidFail) == 0 && len(d.InvalidAccepted) == 0
}

func runWycheproof(openssl string) WycheproofReport {
	rep := WycheproofReport{
		Source: "C2SP/wycheproof testdata/wycheproof (Apache-2.0)",
	}
	names := []string{
		"ecdsa_secp256r1_sha256_test.json",
		"rsa_signature_2048_sha256_test.json",
	}
	ok := true
	var tmp string
	if openssl != "" {
		var err error
		tmp, err = os.MkdirTemp("", "zte-wycheproof-*")
		if err != nil {
			ok = false
			rep.Summary = err.Error()
			rep.OK = false
			return rep
		}
		defer os.RemoveAll(tmp)
	}
	for _, name := range names {
		suite, err := runSuite(name, openssl, tmp)
		if err != nil {
			ok = false
			rep.Suites = append(rep.Suites, SuiteReport{
				File: name,
				Go:   DriverReport{FirstFailures: []string{err.Error()}},
			})
			continue
		}
		rep.Suites = append(rep.Suites, suite)
		if !suite.Go.ok() {
			ok = false
		}
		if suite.OpenSSL != nil && !suite.OpenSSL.ok() {
			ok = false
		}
	}
	rep.OK = ok
	if ok {
		rep.Summary = "valid verified; invalid rejected (Go crypto; OpenSSL if present)"
	} else {
		rep.Summary = "a public Wycheproof vector disagreed with this host"
	}
	return rep
}

func runSuite(name, openssl, tmp string) (SuiteReport, error) {
	raw, err := wycheproofFS.ReadFile(path.Join("testdata/wycheproof", name))
	if err != nil {
		return SuiteReport{}, err
	}
	var file wycheproofFile
	if err := json.Unmarshal(raw, &file); err != nil {
		return SuiteReport{}, err
	}
	s := SuiteReport{File: name}
	s.Go = driveGo(file)
	if openssl != "" && tmp != "" {
		ossl := driveOpenSSL(file, openssl, tmp, name)
		s.OpenSSL = &ossl
	}
	return s, nil
}

func driveGo(file wycheproofFile) DriverReport {
	var d DriverReport
	for _, g := range file.TestGroups {
		pub, err := parsePEMKey(g.PublicKeyPEM)
		hash, errHash := hashFor(g.SHA)
		for _, t := range g.Tests {
			if t.Result == "acceptable" {
				d.Acceptable++
				continue
			}
			if err != nil || errHash != nil {
				noteFail(&d, t, fmt.Errorf("key/hash: %v %v", err, errHash))
				continue
			}
			msg, errM := hex.DecodeString(t.Msg)
			sig, errS := hex.DecodeString(t.Sig)
			if errM != nil || errS != nil {
				noteFail(&d, t, fmt.Errorf("hex: %v %v", errM, errS))
				continue
			}
			ok := goVerify(pub, hash, msg, sig)
			record(&d, t.Result, t.TcID, ok, t.Comment)
		}
	}
	return d
}

func driveOpenSSL(file wycheproofFile, openssl, tmp, suite string) DriverReport {
	var d DriverReport
	safe := strings.ReplaceAll(suite, ".", "_")
	for gi, g := range file.TestGroups {
		pubPath := filepath.Join(tmp, fmt.Sprintf("%s-g%d.pem", safe, gi))
		if err := os.WriteFile(pubPath, []byte(g.PublicKeyPEM), 0o600); err != nil {
			d.FirstFailures = append(d.FirstFailures, err.Error())
			continue
		}
		flag, errHash := opensslHashFlag(g.SHA)
		for _, t := range g.Tests {
			if t.Result == "acceptable" {
				d.Acceptable++
				continue
			}
			if errHash != nil {
				noteFail(&d, t, errHash)
				continue
			}
			msg, errM := hex.DecodeString(t.Msg)
			sig, errS := hex.DecodeString(t.Sig)
			if errM != nil || errS != nil {
				noteFail(&d, t, fmt.Errorf("hex: %v %v", errM, errS))
				continue
			}
			ok, err := opensslVerify(openssl, flag, pubPath, tmp, gi, t.TcID, msg, sig)
			if err != nil {
				noteFail(&d, t, err)
				continue
			}
			record(&d, t.Result, t.TcID, ok, t.Comment)
		}
	}
	return d
}

func goVerify(pub any, hash crypto.Hash, msg, sig []byte) bool {
	sum := hash.New()
	_, _ = sum.Write(msg)
	digest := sum.Sum(nil)
	switch k := pub.(type) {
	case *ecdsa.PublicKey:
		return ecdsa.VerifyASN1(k, digest, sig)
	case *rsa.PublicKey:
		return rsa.VerifyPKCS1v15(k, hash, digest, sig) == nil
	default:
		return false
	}
}

func opensslVerify(openssl, hashFlag, pubPath, tmp string, group, tc int, msg, sig []byte) (bool, error) {
	msgPath := filepath.Join(tmp, fmt.Sprintf("m-%d-%d.bin", group, tc))
	sigPath := filepath.Join(tmp, fmt.Sprintf("s-%d-%d.bin", group, tc))
	if err := os.WriteFile(msgPath, msg, 0o600); err != nil {
		return false, err
	}
	if err := os.WriteFile(sigPath, sig, 0o600); err != nil {
		return false, err
	}
	cmd := exec.Command(openssl, "dgst", hashFlag, "-verify", pubPath, "-signature", sigPath, msgPath)
	cmd.Stdout = io.Discard
	cmd.Stderr = io.Discard
	err := cmd.Run()
	if err == nil {
		return true, nil
	}
	if _, ok := err.(*exec.ExitError); ok {
		return false, nil
	}
	return false, err
}

func parsePEMKey(pemStr string) (any, error) {
	block, _ := pem.Decode([]byte(pemStr))
	if block == nil {
		return nil, fmt.Errorf("no PEM")
	}
	return x509.ParsePKIXPublicKey(block.Bytes)
}

func hashFor(name string) (crypto.Hash, error) {
	switch strings.ToUpper(strings.ReplaceAll(name, "-", "")) {
	case "SHA256":
		return crypto.SHA256, nil
	case "SHA384":
		return crypto.SHA384, nil
	case "SHA512":
		return crypto.SHA512, nil
	default:
		return 0, fmt.Errorf("hash %q", name)
	}
}

func opensslHashFlag(name string) (string, error) {
	switch strings.ToUpper(strings.ReplaceAll(name, "-", "")) {
	case "SHA256":
		return "-sha256", nil
	case "SHA384":
		return "-sha384", nil
	case "SHA512":
		return "-sha512", nil
	default:
		return "", fmt.Errorf("hash %q", name)
	}
}

func record(d *DriverReport, result string, tc int, verified bool, comment string) {
	switch result {
	case "valid":
		if verified {
			d.ValidOK++
		} else {
			d.ValidFail = append(d.ValidFail, tc)
			pushFail(d, fmt.Sprintf("tcId %d valid not accepted: %s", tc, comment))
		}
	case "invalid":
		if !verified {
			d.InvalidRejected++
		} else {
			d.InvalidAccepted = append(d.InvalidAccepted, tc)
			pushFail(d, fmt.Sprintf("tcId %d invalid accepted: %s", tc, comment))
		}
	}
}

func noteFail(d *DriverReport, t wycheproofCase, err error) {
	if t.Result == "valid" {
		d.ValidFail = append(d.ValidFail, t.TcID)
	} else {
		d.InvalidAccepted = append(d.InvalidAccepted, t.TcID)
	}
	pushFail(d, fmt.Sprintf("tcId %d: %v", t.TcID, err))
}

func pushFail(d *DriverReport, s string) {
	if len(d.FirstFailures) < 8 {
		d.FirstFailures = append(d.FirstFailures, s)
	}
}
