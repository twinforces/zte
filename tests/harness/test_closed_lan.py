"""VVSG 14.2-E: the voting system does not join an external network."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "docs" / "contracts" / "closed-lan.json"


def _contract() -> dict:
    return json.loads(CONTRACT.read_text())


def test_compose_is_lab_not_an_epollbook_uplink() -> None:
    spec = _contract()
    compose = yaml.safe_load((ROOT / spec["compose_file"]).read_text())
    services = compose.get("services") or {}
    for name in spec["forbidden_service_names"]:
        assert name not in services
    for svc in services.values():
        assert svc.get("network_mode") != "host"
    blob = (ROOT / spec["compose_file"]).read_text().lower()
    assert "epollbook" not in blob
    assert "cellular" not in blob


def test_product_tree_does_not_call_vendor_hash_urls() -> None:
    spec = _contract()
    hits = []
    skip = {".png", ".jpg", ".webp", ".pdf", ".mp4", ".webm"}
    for rel in spec["scan_roots"]:
        base = ROOT / rel
        if not base.exists():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix.lower() in skip:
                continue
            if "demo/app/assets" in str(path):
                continue
            if path.name == "closed-lan.json":
                continue
            text = path.read_text(errors="ignore")
            for needle in spec["forbidden_substrings"]:
                if needle in text:
                    hits.append(f"{path.relative_to(ROOT)}:{needle}")
    assert hits == []


def test_gelf_default_is_null_not_the_internet() -> None:
    log = (ROOT / "docs" / "contracts" / "drivers" / "LogDriver.md").read_text()
    assert "NullLogDriver" in log
    assert "ZTE_GELF_UDP" in log
