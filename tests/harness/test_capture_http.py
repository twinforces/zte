"""Capture CQRS HTTP: no-store GETs. Query meters omit ids."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_http", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def test_capture_get_is_no_store() -> None:
    client = TestClient(_capture_create_app()())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers.get("Cache-Control") == "no-store"
