import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_consume():
    path = ROOT / "scripts" / "consume_cves.py"
    spec = importlib.util.spec_from_file_location("zte_consume_cves", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


_consume = _load_consume()
Finding = _consume.Finding
load_allowlist = _consume.load_allowlist
unexpected = _consume.unexpected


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


def test_consume_loader_does_not_shadow_counting_virtual_election() -> None:
    import virtual_election

    path = str(virtual_election.__file__).replace("\\", "/")
    assert path.endswith("services/counting/virtual_election.py")
