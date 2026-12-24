"""AirPrint/IPP submits letter PDFs. Harness never spools CUPS."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app import create_app
from http_helpers import cmd, commit_cmd
from observability import MemoryObservabilityDriver
from print_ipp import (
    CupsPrintDriver,
    MemoryPrintDriver,
    ObservedPrintDriver,
    observe_print,
    pdf_page_count,
)


def _tiny_pdf() -> bytes:
    from layout import paint_book_pdf

    return paint_book_pdf(
        {
            "@type": "ZTE.BallotBook",
            "ballot_style_id": "s",
            "printed_code": "U-PREVIEW",
            "page_count": 1,
            "faces": [],
        }
    )


def test_observed_print_meters_omit_job_ids() -> None:
    obs = MemoryObservabilityDriver()
    inner = MemoryPrintDriver()
    drv = observe_print(inner, obs)
    rec = drv.submit_pdf("memory", _tiny_pdf(), job_name="secret-job")
    drv.list_printers()
    assert observe_print(drv, obs) is drv
    assert isinstance(drv, ObservedPrintDriver)
    names = [c["name"] for c in obs.counts]
    assert names == ["submit_pdf.PrintDriver", "list_printers.PrintDriver"]
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert rec["job_id"] not in blob
    assert rec["pdf_sha256"] not in blob
    assert "secret-job" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_observed_print_error_count_omits_printer_id() -> None:
    obs = MemoryObservabilityDriver()
    drv = observe_print(MemoryPrintDriver(), obs)
    try:
        drv.submit_pdf("Ghost", b"%PDF-1.4\n", job_name="secret-job")
        raise AssertionError("expected unknown printer")
    except ValueError as e:
        assert "unknown" in str(e)
    names = [c["name"] for c in obs.counts]
    assert "submit_pdf.PrintDriver" in names
    assert "submit_pdf.PrintDriver.error" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert "Ghost" not in blob
    assert "secret-job" not in blob
    for c in obs.counts:
        assert "id" not in c["tags"]


def test_memory_driver_records_pdf() -> None:
    drv = MemoryPrintDriver()
    pdf = _tiny_pdf()
    assert pdf.startswith(b"%PDF")
    rec = drv.submit_pdf("memory", pdf, job_name="t")
    assert rec["pdf_sha256"]
    assert rec["pages"] >= 1
    assert drv.jobs[0]["pdf"].startswith(b"%PDF")


def test_cups_unknown_printer(monkeypatch) -> None:
    drv = CupsPrintDriver()
    monkeypatch.setattr("print_ipp.list_cups_printers", lambda: [])
    try:
        drv.submit_pdf("Ghost", b"%PDF-1.4\n")
        raise AssertionError("expected unknown printer")
    except ValueError as e:
        assert "unknown" in str(e)


def test_registration_wraps_print_driver() -> None:
    obs = MemoryObservabilityDriver()
    printer = MemoryPrintDriver()
    client = TestClient(
        create_app(":memory:", print_driver=printer, observability=obs)
    )
    issued = commit_cmd(client, "IssueBallotSheet", {"precinct_id": "p1"})
    out = commit_cmd(
        client,
        "PrintIssuedSheet",
        {"printed_code": issued["printed_code"], "printer_id": "memory"},
    )
    names = [c["name"] for c in obs.counts]
    assert "submit_pdf.PrintDriver" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert issued["printed_code"] not in blob
    assert out["pdf_sha256"] not in blob
    assert client.get("/health").json()["print"] == "MemoryPrintDriver"


def test_print_issued_sheet_http() -> None:
    printer = MemoryPrintDriver()
    client = TestClient(create_app(":memory:", print_driver=printer))
    denied = cmd(
        client, "PrintIssuedSheet", "party-a", {"printed_code": "nope"}
    )
    assert denied.status_code == 403
    listed = client.get(
        "/queries/ListPrinters", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    assert listed.status_code == 200
    assert listed.json()["body"]["printers"][0]["id"] == "memory"
    missing = cmd(
        client, "PrintIssuedSheet", "gov", {"printed_code": "missing"}
    )
    assert missing.status_code == 404
    issued = commit_cmd(client, "IssueBallotSheet", {"precinct_id": "p1"})
    out = commit_cmd(
        client,
        "PrintIssuedSheet",
        {"printed_code": issued["printed_code"], "printer_id": "memory"},
    )
    assert out["pdf_sha256"]
    assert out["pages"] >= 1
    assert printer.jobs[-1]["pdf_sha256"] == out["pdf_sha256"]
    pdf = client.get(
        "/preview/ballot.pdf",
        params={"printed_code": issued["printed_code"], "precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert pdf_page_count(pdf.content) >= 1
    style_pdf = client.get(
        "/preview/ballot-style.pdf",
        params={"printed_code": issued["printed_code"], "precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    overlay_pdf = client.get(
        "/preview/ballot-overlay.pdf",
        params={"printed_code": issued["printed_code"], "precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert style_pdf.status_code == 200
    assert overlay_pdf.status_code == 200
    assert style_pdf.content.startswith(b"%PDF")
    assert overlay_pdf.content.startswith(b"%PDF")
    assert style_pdf.content != overlay_pdf.content
    assert client.get("/health").json()["print"] == "MemoryPrintDriver"


def test_print_issued_batch_ten() -> None:
    printer = MemoryPrintDriver()
    client = TestClient(create_app(":memory:", print_driver=printer))
    out = commit_cmd(
        client,
        "PrintIssuedBatch",
        {"count": 10, "precinct_id": "p1", "printer_id": "memory"},
    )
    assert out["count"] == 10
    codes = [s["printed_code"] for s in out["sheets"]]
    assert len(set(codes)) == 10
    assert len(printer.jobs) == 10
