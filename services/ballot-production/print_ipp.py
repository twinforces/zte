"""IPP / AirPrint via CUPS. Device XML stays on the printer; CQRS stays JSON."""

from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def pdf_sha256(pdf: bytes) -> str:
    return hashlib.sha256(pdf).hexdigest()


def pdf_page_count(pdf: bytes) -> int:
    # Count page objects without a PDF library. Enough for letter books.
    return max(pdf.count(b"/Type /Page"), pdf.count(b"/Type/Page"), 1)


@dataclass
class MemoryPrintDriver:
    """Harness queue. Never talks to CUPS."""

    printers: list[dict] = field(
        default_factory=lambda: [
            {
                "id": "memory",
                "name": "Memory",
                "uri": "memory://zte",
                "airprint": True,
            }
        ]
    )
    jobs: list[dict] = field(default_factory=list)

    def list_printers(self) -> list[dict]:
        return list(self.printers)

    def submit_pdf(
        self, printer_id: str, pdf: bytes, *, job_name: str = "zte-ballot"
    ) -> dict:
        if not pdf.startswith(b"%PDF"):
            raise ValueError("not a PDF")
        ids = {p["id"] for p in self.printers}
        if printer_id not in ids:
            raise ValueError("unknown printer")
        rec = {
            "@type": "ZTE.PrintJob",
            "job_id": str(len(self.jobs) + 1),
            "printer_id": printer_id,
            "job_name": job_name,
            "pdf_sha256": pdf_sha256(pdf),
            "pages": pdf_page_count(pdf),
            "submitted_at": utc_now(),
            "bytes": len(pdf),
        }
        self.jobs.append({**rec, "pdf": pdf})
        return rec


class ObservedPrintDriver:
    """Meter identity is method.PrintDriver. Job ids and hashes are not tags."""

    def __init__(self, inner: Any, obs: Any) -> None:
        self.inner = inner
        self.obs = obs

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)

    def list_printers(self) -> list[dict]:
        with self.obs.time("list_printers.PrintDriver"):
            return self.inner.list_printers()

    def submit_pdf(
        self, printer_id: str, pdf: bytes, *, job_name: str = "zte-ballot"
    ) -> dict:
        try:
            with self.obs.time("submit_pdf.PrintDriver"):
                return self.inner.submit_pdf(printer_id, pdf, job_name=job_name)
        except Exception:
            self.obs.count("submit_pdf.PrintDriver.error", 1)
            raise


def observe_print(inner: Any, obs: Any) -> Any:
    if isinstance(inner, ObservedPrintDriver):
        return inner
    return ObservedPrintDriver(inner, obs)


def list_cups_printers() -> list[dict]:
    """Parse `lpstat -a`. Empty list if CUPS is not running."""
    try:
        out = subprocess.run(
            ["lpstat", "-a"],
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []
    printers: list[dict] = []
    for line in (out.stdout or "").splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        name = parts[0]
        printers.append(
            {
                "id": name,
                "name": name,
                "uri": f"ipp://localhost/printers/{name}",
                "airprint": True,
            }
        )
    return printers


class CupsPrintDriver:
    """Submit letter PDFs with `lp`. AirPrint queues show up in CUPS on macOS."""

    def list_printers(self) -> list[dict]:
        return list_cups_printers()

    def submit_pdf(
        self, printer_id: str, pdf: bytes, *, job_name: str = "zte-ballot"
    ) -> dict:
        if not pdf.startswith(b"%PDF"):
            raise ValueError("not a PDF")
        names = {p["id"] for p in self.list_printers()}
        if printer_id not in names:
            raise ValueError("unknown printer")
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(pdf)
            path = tmp.name
        try:
            proc = subprocess.run(
                [
                    "lp",
                    "-d",
                    printer_id,
                    "-t",
                    job_name,
                    "-o",
                    "media=Letter",
                    "-o",
                    "fit-to-page",
                    path,
                ],
                check=False,
                capture_output=True,
                text=True,
                timeout=30,
            )
        finally:
            Path(path).unlink(missing_ok=True)
        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "lp failed").strip()
            raise RuntimeError(err)
        job_id = (proc.stdout or "").strip() or "cups"
        return {
            "@type": "ZTE.PrintJob",
            "job_id": job_id,
            "printer_id": printer_id,
            "job_name": job_name,
            "pdf_sha256": pdf_sha256(pdf),
            "pages": pdf_page_count(pdf),
            "submitted_at": utc_now(),
            "bytes": len(pdf),
        }


def default_print_driver():
    if os.environ.get("ZTE_PRINT", "memory") == "cups":
        return CupsPrintDriver()
    return MemoryPrintDriver()
