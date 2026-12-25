"""Two-party occupancy log. Original bits stay. Split is DETECTED."""

from __future__ import annotations

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from emoji_designer import SLOPPY_EXAMPLE_ALLOW_LIST
from layout import layout_ballot, paint_book_png
from observability import MemoryObservabilityDriver

_CAPTURE_APP = Path(__file__).resolve().parents[2] / "services" / "capture" / "app.py"


def _create_app():
    spec = importlib.util.spec_from_file_location("zte_capture_app_adjudication", _CAPTURE_APP)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.create_app


def _cmd(client: TestClient, name: str, body: dict, actor: str = "gov"):
    return client.post(
        f"/commands/{name}",
        json={"meta": {"actor_key_id": actor}, "body": body},
    )


def _book():
    spec = {
        "ballot_style_id": "style-demo",
        "printed_code": "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeadju",
        "title": "Adjudication Town 2026",
        "allow_list": SLOPPY_EXAMPLE_ALLOW_LIST,
        "party_glyph": {"a": "🐴"},
        "contests": [
            {
                "id": "mayor",
                "name": "Mayor",
                "vote_for": 1,
                "options": [
                    {
                        "id": "dan",
                        "name": "Dan Sullivan",
                        "party_id": "a",
                        "sequence": ["🐴", "🍎"],
                    },
                    {
                        "id": "ada",
                        "name": "Ada Lovelace",
                        "party_id": "a",
                        "sequence": ["🐴", "⚽"],
                    },
                ],
            }
        ],
    }
    book, errors = layout_ballot(spec)
    assert errors == []
    png = paint_book_png(book, {"dan"})
    return book, png


def test_adjudication_log_keeps_original_and_splits() -> None:
    client = TestClient(_create_app()())
    book, png = _book()
    u = book["printed_code"]
    sha = client.put("/objects", content=png).json()["png_sha256"]
    assert (
        _cmd(
            client,
            "CommitImagePair",
            {
                "pair_id": u,
                "png_sha256_a": sha,
                "png_sha256_b": sha,
                "book": book,
                "vote_for": {"mayor": 1},
            },
        ).status_code
        == 200
    )
    empty = client.get("/queries/AdjudicationLog")
    assert empty.status_code == 200
    assert empty.json()["body"]["@type"] == "ZTE.AdjudicationLog"
    a = _cmd(
        client,
        "RecordBallotInterpretation",
        {
            "printed_code": u,
            "party_id": "DEM",
            "marks": [
                {"option_id": "dan", "state": "no_mark"},
                {"option_id": "ada", "state": "mark"},
            ],
        },
        actor="party-a",
    )
    assert a.status_code == 200, a.text
    same = _cmd(
        client,
        "RecordBallotInterpretation",
        {
            "printed_code": u,
            "party_id": "DEM",
            "marks": [
                {"option_id": "dan", "state": "mark"},
                {"option_id": "ada", "state": "no_mark"},
            ],
        },
        actor="party-b",
    )
    assert same.status_code == 409
    assert same.json()["code"] == "same_party"
    split = _cmd(
        client,
        "RecordBallotInterpretation",
        {
            "printed_code": u,
            "party_id": "REP",
            "marks": [
                {"option_id": "dan", "state": "mark"},
                {"option_id": "ada", "state": "no_mark"},
            ],
        },
        actor="party-b",
    )
    assert split.status_code == 200, split.text
    assert split.json()["body"]["status"] == "disagreed"
    log = client.get("/queries/AdjudicationLog").json()["body"]
    assert log["sheet_count"] == 1
    entry = log["entries"][0]
    assert entry["printed_code"] == u
    orig = {m["option_id"]: m["state"] for m in entry["original_marks"]}
    assert orig["dan"] == "mark"
    assert entry["status"] == "disagreed"
    assert entry["disagreement"]["@type"] == "ZTE.AdjudicationDisagreement"
    assert len(entry["interpretations"]) == 2
    review = client.get("/queries/BallotReviewQueue").json()["body"]["sheets"][0]
    assert {m["option_id"]: m["state"] for m in review["original_marks"]}["dan"] == "mark"
    camera = client.get(f"/objects/{review['camera_png_sha256']}")
    assert camera.status_code == 200


def test_agreed_change_is_logged_not_a_remake() -> None:
    client = TestClient(_create_app()())
    book, png = _book()
    u = book["printed_code"]
    sha = client.put("/objects", content=png).json()["png_sha256"]
    _cmd(
        client,
        "CommitImagePair",
        {
            "pair_id": u,
            "png_sha256_a": sha,
            "png_sha256_b": sha,
            "book": book,
            "vote_for": {"mayor": 1},
        },
    )
    marks = [
        {"option_id": "dan", "state": "no_mark"},
        {"option_id": "ada", "state": "mark"},
    ]
    assert (
        _cmd(
            client,
            "RecordBallotInterpretation",
            {"printed_code": u, "party_id": "DEM", "marks": marks},
            actor="party-a",
        ).status_code
        == 200
    )
    b = _cmd(
        client,
        "RecordBallotInterpretation",
        {"printed_code": u, "party_id": "REP", "marks": marks},
        actor="party-b",
    )
    assert b.status_code == 200
    assert b.json()["body"]["status"] == "agreed"
    bits = b.json()["body"]["changed_bits"]
    assert {"option_id": "dan", "from": "mark", "to": "no_mark"} in bits
    entry = client.get("/queries/AdjudicationLog").json()["body"]["entries"][0]
    assert entry["status"] == "agreed"
    orig = {m["option_id"]: m["state"] for m in entry["original_marks"]}
    assert orig["dan"] == "mark"


def test_adjudication_log_meter_omits_u() -> None:
    obs = MemoryObservabilityDriver()
    client = TestClient(_create_app()(observability=obs))
    fake = "u-should-not-appear"
    r = client.get("/queries/AdjudicationLog", params={"id": fake})
    assert r.status_code == 200
    names = [c["name"] for c in obs.counts]
    assert "query.AdjudicationLog" in names
    blob = "".join(c["name"] + "".join(c["tags"].values()) for c in obs.counts)
    assert fake not in blob
