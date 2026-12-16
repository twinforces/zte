"""Live native Fabric gateway. Skip when the laptop peer is down.

Mocked Fabric lives in test_fabric_ledger.py. This file talks to
http://127.0.0.1:7474 when `./infra/fabric/native/up.sh` is up.
"""

from __future__ import annotations

import os

import httpx
import pytest

from fabric_ledger import FABRIC_VERSION, FabricLedgerDriver
from uuidv7 import uuidv7

LIVE_URL = os.environ.get("ZTE_FABRIC_GATEWAY", "http://127.0.0.1:7474")


def _live_driver() -> FabricLedgerDriver:
    client = httpx.Client(timeout=5.0)
    try:
        FabricLedgerDriver(LIVE_URL, client=client).list_facts()
    except (httpx.ConnectError, OSError) as exc:
        pytest.skip(f"native Fabric gateway not listening at {LIVE_URL}: {exc}")
    return FabricLedgerDriver(LIVE_URL, client=client)


def test_live_peer_list_facts_when_gateway_up() -> None:
    drv = _live_driver()
    listed = drv.list_facts()
    assert isinstance(listed, list)


def test_live_peer_append_and_query() -> None:
    drv = _live_driver()
    fid = uuidv7()
    fact = {"@type": "ZTE.LabLivePeer", "id": fid, "note": "harness"}
    tx = drv.append(fact)
    assert tx
    got = drv.query(fid)
    assert got["id"] == fid
    assert got["@type"] == "ZTE.LabLivePeer"
    ids = [row.get("id") for row in drv.list_facts()]
    assert fid in ids


def test_live_peer_still_pins_2_5_16() -> None:
    assert FABRIC_VERSION == "2.5.16"
