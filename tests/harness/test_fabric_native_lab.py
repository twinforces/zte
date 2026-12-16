"""Native Fabric lab: pin, no Docker requirement, hard-delete refused at the HTTP shim."""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GATEWAY = ROOT / "infra" / "fabric" / "native" / "gateway.py"
VERSION = (ROOT / "infra" / "fabric" / "VERSION").read_text().strip()


def _load_gateway():
    spec = importlib.util.spec_from_file_location("zte_fabric_gateway", GATEWAY)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def test_native_lab_pin_matches_version_file() -> None:
    gw = _load_gateway()
    assert VERSION == "2.5.16"
    assert gw.PIN == VERSION


def test_gateway_forbids_hard_delete_names() -> None:
    gw = _load_gateway()
    for name in ("HardDelete", "Purge", "Erase", "delete"):
        assert name in gw.FORBIDDEN


def test_chaincode_lists_facts_and_refuses_overwrite() -> None:
    text = (
        ROOT / "infra" / "fabric" / "native" / "chaincode" / "zte-ledger" / "main.go"
    ).read_text()
    assert "ListFacts" in text
    assert "GetStateByRange" in text
    assert "fact_exists" in text


def test_fetch_script_does_not_pull_docker() -> None:
    text = (ROOT / "infra" / "fabric" / "native" / "fetch.sh").read_text()
    assert "docker hub" not in text.lower()
    assert "docker pull" not in text.lower()
    assert "2.5.16" in text
    assert "github.com/hyperledger/fabric/releases" in text
