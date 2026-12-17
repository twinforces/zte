"""Platform TLS: invalid signatures must fail. Happy-path is not the test."""

from __future__ import annotations

import json
import subprocess

from native_cqrs import ROOT, need_bin

BIN = ROOT / "services" / "ssl-platform" / "go" / "build" / "zte-ssl-platform"
BUILD = ROOT / "services" / "ssl-platform" / "go" / "build.sh"


def _bin() -> str:
    if BIN.is_file():
        BIN.unlink()
    return str(need_bin(BIN, BUILD, "go"))


def test_platform_rejects_invalid_signature() -> None:
    r = subprocess.run([_bin()], text=True, capture_output=True, check=False)
    assert r.returncode == 0, r.stderr
    body = json.loads(r.stdout)
    assert body["@type"] == "ZTE.SslPlatform"
    assert body["ok"] is True
    assert body["go_tls"]["valid_handshake"] is True
    assert body["go_tls"]["invalid_signature_rejected"] is True
    ossl = body["openssl"]
    if ossl.get("present"):
        assert ossl["invalid_signature_rejected"] is True
    rustls = body["rustls"]
    assert rustls["present"] is True
    assert rustls["ok"] is True
    assert rustls.get("provider") == "rustls/ring"
    wp = body["wycheproof"]
    assert wp["ok"] is True
    files = {s["file"] for s in wp["suites"]}
    assert "ecdsa_secp256r1_sha256_test.json" in files
    assert "rsa_signature_2048_sha256_test.json" in files
    for s in wp["suites"]:
        assert s["go"]["valid_ok"] > 0
        assert s["go"]["invalid_rejected"] > 0
        assert not s["go"].get("invalid_accepted")
        if s.get("openssl"):
            assert not s["openssl"].get("invalid_accepted")
