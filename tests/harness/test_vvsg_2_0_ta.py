"""VVSG 2.0 Test Assertions v1.4 map to pytest, na, or refuse. Not a VSTL."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "docs" / "contracts" / "vvsg-2.0-ta.json"
DISPOSITIONS = {"pass", "na", "refuse", "dont_know"}


def _mapping() -> dict:
    return json.loads(CONTRACT.read_text())


def _def_exists(nodeid: str) -> bool:
    path, name = nodeid.split("::", 1)
    src = ROOT / path
    if not src.is_file():
        return False
    return f"def {name}(" in src.read_text()


def test_contract_pins_eac_pdfs_and_does_not_vendor_them() -> None:
    body = _mapping()
    assert body["@type"] == "ZTE.Vvsg20TestAssertions"
    assert body["assertions_version"] == "1.4"
    assert "VVSG_2.0_Test_Assertions" in body["assertions_url"]
    assert "Voluntary_Voting_System_Guidelines_Version_2_0.pdf" in body["requirements_url"]
    assert "not a vstl" in body["note"].lower()
    vendored = list((ROOT / "docs").rglob("*VVSG_2.0*.pdf")) + list(
        (ROOT / "third_party").rglob("*VVSG*.pdf")
    )
    assert vendored == []


def test_every_pass_row_names_an_existing_test() -> None:
    body = _mapping()
    ids = [row["id"] for row in body["rows"]]
    assert len(ids) == len(set(ids))
    for row in body["rows"]:
        assert row["disposition"] in DISPOSITIONS, row["id"]
        if row["disposition"] == "pass":
            tests = row.get("tests") or []
            assert tests, row["id"]
            for nodeid in tests:
                assert _def_exists(nodeid), f"{row['id']} missing {nodeid}"
        else:
            assert row.get("why"), row["id"]


def test_paper_si_passes_and_e2e_receipts_are_refused() -> None:
    by_id = {row["id"]: row for row in _mapping()["rows"]}
    assert by_id["TA9.1.1-A.1 1"]["disposition"] == "pass"
    assert by_id["TA9.1.1-A.1 2"]["disposition"] == "refuse"
    assert by_id["TA9.1.6"]["disposition"] == "refuse"
    assert by_id["TA3.2-E"]["disposition"] == "pass"
    assert any("test_signed_hash" in t for t in by_id["TA3.2-E"]["tests"])
    assert by_id["TA14.3-C"]["disposition"] == "pass"
    assert by_id["per-device-error-catalog"]["disposition"] == "refuse"
    assert "GELF" in by_id["per-device-error-catalog"]["why"]
    assert by_id["EMI-EMC"]["disposition"] == "na"
    assert by_id["TA3.2-D"]["disposition"] == "pass"
    assert by_id["TA14.2-E"]["disposition"] == "pass"
    assert by_id["TA-L&A-test-deck-scanner-blind"]["disposition"] == "pass"
    assert by_id["TA15-delete-audit-trail"]["disposition"] == "refuse"
    assert by_id["TA14.2-C-wireless"]["disposition"] == "dont_know"
    assert by_id["TA13-MFA-admin"]["disposition"] == "dont_know"
    assert by_id["TA14-secure-boot"]["disposition"] == "dont_know"
    assert "dont_know" in _mapping()["note"]
    assert "exodus 20:7" in _mapping()["note"].lower()
