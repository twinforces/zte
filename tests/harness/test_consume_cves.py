import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from consume_cves import Finding, load_allowlist, unexpected  # noqa: E402


def test_fabric_allowlist_has_peer_snapshot() -> None:
    allow = load_allowlist(ROOT / "docs" / "security" / "consume-allow-fabric.txt")
    assert "go-2026-7052" in allow
    assert "go-2026-5942" in allow


def test_allowlist_covers_pillow_and_time() -> None:
    allow = load_allowlist(ROOT / "docs" / "security" / "consume-allow.txt")
    pillow = Finding("GHSA-rr9w-vmjp-9cg9", "pip-audit")
    pillow.keys.add("cve-2026-137940")
    time_hit = Finding("RUSTSEC-2026-0009", "osv-crates")
    time_hit.keys.add("cve-2026-25727")
    new = Finding("GO-2099-1", "govulncheck")
    assert unexpected([pillow, time_hit], allow) == []
    assert unexpected([pillow, time_hit, new], allow) == [new]
