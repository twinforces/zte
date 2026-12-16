"""Grafana dashboard JSON must name public occupancy and RLA types.

Handlers never import Grafana. The JSON is a viewer over BulletinBoardDriver.
"""

from __future__ import annotations

import json
from pathlib import Path

DASH = (
    Path(__file__).resolve().parents[2]
    / "infra"
    / "compose"
    / "grafana"
    / "provisioning"
    / "dashboards"
    / "json"
    / "zte-bulletin.json"
)

REQUIRED = (
    "ZTE.PublicAggregates",
    "ZTE.CounterAgreement",
    "ZTE.OccupancyWires",
    "ZTE.RLASample",
    "ZTE.OccupancyTamper",
    "ZTE.RLADiscrepancy",
    "ZTE.RLASampleBias",
    "ZTE.WriteInDisagreement",
    "ZTE.Mulligan",
    "ZTE.PublishedImageSet",
    "ZTE.ObserverReportIndex",
    "ZTE.VirtualShuffle",
    "ZTE.ScanDisagreement",
)


def test_bulletin_dashboard_names_occupancy_and_rla_types() -> None:
    raw = DASH.read_text(encoding="utf-8")
    doc = json.loads(raw)
    assert doc["uid"] == "zte-bulletin"
    blob = json.dumps(doc)
    for name in REQUIRED:
        assert name in blob, name
    assert "OccupancyDriver" in blob or "counting" in blob.lower()
    queries = [
        t.get("query")
        for p in doc.get("panels") or []
        for t in p.get("targets") or []
    ]
    assert "@type:ZTE.OccupancyTamper" in queries
    assert "@type:ZTE.RLASampleBias" in queries
    assert "@type:ZTE.RLADiscrepancy" in queries
    assert "@type:ZTE.WriteInDisagreement" in queries
    assert "@type:ZTE.RLAPaperDisagreement" in queries
    assert "@type:ZTE.CounterDisagreement" in queries
    assert "@type:ZTE.Mulligan" in queries
    assert "@type:ZTE.PublishedImageSet" in queries
    assert "@type:ZTE.ObserverReportIndex" in queries
    assert "@type:ZTE.VirtualShuffle" in queries
    assert "@type:ZTE.ScanDisagreement" in queries
    assert "p95 latency lives on ObservabilityDriver" in blob
    assert "not this OpenSearch bulletin JSON" in blob
