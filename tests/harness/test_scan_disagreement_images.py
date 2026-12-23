"""Same-U kitchen PNGs that dual-scan cannot occupy together."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from hand_marks import disagreement_pair, write_fixture_pngs
from wire_read import png_to_wire

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"
_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "scan_disagreement"


def _capture_create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_disagree", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": "gov"}, "body": body},
    )


def test_fixture_pngs_disagree_on_occupancy() -> None:
    book, ada, dan = disagreement_pair()
    wa = png_to_wire(ada, book, printed_code=book["printed_code"], vote_for={"mayor": 1})
    wb = png_to_wire(dan, book, printed_code=book["printed_code"], vote_for={"mayor": 1})
    states_a = {m["option_id"]: m["state"] for m in wa["marks"]}
    states_b = {m["option_id"]: m["state"] for m in wb["marks"]}
    assert states_a["ada"] == "mark"
    assert states_a["dan"] == "no_mark"
    assert states_b["dan"] == "mark"
    assert states_b["ada"] == "no_mark"
    written = write_fixture_pngs(_FIXTURES)
    assert written["pass_a_ada.png"].stat().st_size > 1000
    assert written["pass_b_dan.png"].read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_commit_pair_of_fixture_images_is_scan_disagreement() -> None:
    client = TestClient(_capture_create_app()())
    book, ada, dan = disagreement_pair()
    sha_a = client.put("/objects", content=ada).json()["png_sha256"]
    sha_b = client.put("/objects", content=dan).json()["png_sha256"]
    bad = _cmd(
        client,
        "CommitImagePair",
        {
            "pair_id": book["printed_code"],
            "png_sha256_a": sha_a,
            "png_sha256_b": sha_b,
            "book": book,
            "vote_for": {"mayor": 1},
        },
    )
    assert bad.status_code == 409
    assert bad.json()["code"] == "dual_scan_mismatch"
    review = client.get("/queries/BallotReviewQueue").json()["body"]["sheets"][0]
    assert review["fills"]["ada"] > 0.1
    img = client.get(f"/objects/{review['oriented_png_sha256']}")
    assert img.content[:8] == b"\x89PNG\r\n\x1a\n"
