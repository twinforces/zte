package main

import (
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/rand"
	"crypto/x509"
	"testing"
)

func TestTamperChangesBytes(t *testing.T) {
	in := []byte{1, 2, 3, 4}
	out := tamper(in)
	if string(out) == string(in) {
		t.Fatal("tamper left DER unchanged")
	}
}

func TestValidHandshakeAndReject(t *testing.T) {
	rep, err := run()
	if err != nil {
		t.Fatal(err)
	}
	if !rep.GoTLS.ValidHandshake {
		t.Fatal("valid handshake must succeed or the reject test is meaningless")
	}
	if !rep.GoTLS.InvalidSignatureRejected {
		t.Fatalf("invalid signature was accepted: %s", rep.GoTLS.InvalidSignatureError)
	}
	if !rep.OK {
		t.Fatalf("platform not ok: %+v", rep)
	}
}

func TestCreateCertParses(t *testing.T) {
	k, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		t.Fatal(err)
	}
	der, err := createCert(k, nil, k, true, "ca")
	if err != nil {
		t.Fatal(err)
	}
	if _, err := x509.ParseCertificate(der); err != nil {
		t.Fatal(err)
	}
}
