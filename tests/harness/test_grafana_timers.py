"""Grafana timer dashboard charts ObservabilityDriver p95, not bulletin JSON.

Handlers never import Grafana.
"""

from __future__ import annotations

import json
from pathlib import Path

JSON_DIR = (
    Path(__file__).resolve().parents[2]
    / "infra"
    / "compose"
    / "grafana"
    / "provisioning"
    / "dashboards"
    / "json"
)
TIMERS = JSON_DIR / "zte-timers.json"
BULLETIN = JSON_DIR / "zte-bulletin.json"
NATIVE_DS = (
    Path(__file__).resolve().parents[2]
    / "infra"
    / "grafana"
    / "native"
    / "provisioning"
    / "datasources"
    / "datasources.yml"
)


def test_timer_dashboard_is_otlp_not_opensearch() -> None:
    doc = json.loads(TIMERS.read_text(encoding="utf-8"))
    assert doc["uid"] == "zte-timers"
    blob = json.dumps(doc)
    assert "zte-otlp" in blob
    assert "zte_timer_p95" in blob
    assert "zte_timer_m1_rate" in blob
    assert "ObservabilityDriver" in blob
    assert "elasticsearch" not in blob
    assert "zte-opensearch" not in blob
    assert "@type:ZTE.OccupancyWires" not in blob
    assert "zte-bulletin" not in blob
    ds = {p.get("datasource", {}).get("uid") for p in doc["panels"] if p.get("datasource")}
    assert ds == {"zte-otlp"}
    native = NATIVE_DS.read_text(encoding="utf-8")
    assert "uid: zte-otlp" in native
    bulletin = json.loads(BULLETIN.read_text(encoding="utf-8"))
    assert bulletin["uid"] == "zte-bulletin"
    assert bulletin["uid"] != doc["uid"]
