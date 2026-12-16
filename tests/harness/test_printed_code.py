"""Printed ballot U is random. UUIDv7 would timestamp the sheet."""

from __future__ import annotations

from fastapi.testclient import TestClient

from uuidv7 import uuid_version, uuidv4, uuidv7


def test_uuidv7_carries_version_7() -> None:
    assert uuid_version(uuidv7()) == 7


def test_uuidv4_is_random_version() -> None:
    a = uuidv4()
    b = uuidv4()
    assert uuid_version(a) == 4
    assert uuid_version(b) == 4
    assert a != b


def test_next_printed_code_is_uuidv4(client: TestClient) -> None:
    denied = client.get("/queries/NextPrintedCode")
    assert denied.status_code == 401
    r = client.get(
        "/queries/NextPrintedCode",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert r.status_code == 200
    body = r.json()["body"]
    assert body["@type"] == "ZTE.PrintedCode"
    assert body["uuid_version"] == 4
    assert uuid_version(body["printed_code"]) == 4
    assert uuid_version(body["printed_code"]) != 7
