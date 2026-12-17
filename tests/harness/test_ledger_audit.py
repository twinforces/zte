"""Go ledger auditor: store keys that no command wrote are DETECTED."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from native_cqrs import ROOT, need_bin

BIN = ROOT / "services" / "ledger-audit" / "go" / "build" / "zte-ledger-audit"
BUILD = ROOT / "services" / "ledger-audit" / "go" / "build.sh"


def _bin() -> str:
    return str(need_bin(BIN, BUILD, "go"))


def _run(journal: dict, store: dict, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    jpath = tmp_path / "journal.json"
    spath = tmp_path / "store.json"
    jpath.write_text(json.dumps(journal), encoding="utf-8")
    spath.write_text(json.dumps(store), encoding="utf-8")
    return subprocess.run(
        [_bin(), str(jpath), str(spath)],
        text=True,
        capture_output=True,
        check=False,
    )


def test_clean_store_exits_zero(tmp_path: Path) -> None:
    r = _run(
        {"commands": [{"key": "voter/a", "value_sha256": "aa", "command": "SetVoterStatus"}]},
        {"keys": {"voter/a": "aa"}},
        tmp_path,
    )
    assert r.returncode == 0
    body = json.loads(r.stdout)
    assert body["@type"] == "ZTE.StoreDrift"
    assert body["drifted"] is False
    assert body["drifts"] == []


def test_uncommanded_key_is_drift(tmp_path: Path) -> None:
    r = _run({"commands": []}, {"keys": {"voter/ghost": "bb"}}, tmp_path)
    assert r.returncode == 1
    body = json.loads(r.stdout)
    assert body["drifted"] is True
    assert body["drifts"][0]["kind"] == "uncommanded"
    assert body["drifts"][0]["key"] == "voter/ghost"


def test_mismatch_is_drift(tmp_path: Path) -> None:
    r = _run(
        {"commands": [{"key": "voter/a", "value_sha256": "aa"}]},
        {"keys": {"voter/a": "zz"}},
        tmp_path,
    )
    assert r.returncode == 1
    assert json.loads(r.stdout)["drifts"][0]["kind"] == "mismatch"
