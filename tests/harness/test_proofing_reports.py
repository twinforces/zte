"""Ten named proofing reports, not ninety vendor reports."""

from __future__ import annotations

from fastapi.testclient import TestClient

from http_helpers import commit_cmd
from proofing import proofing_reports


def test_proofing_reports_are_ten() -> None:
    body = proofing_reports(published=None, contests=[], print_jobs=[])
    assert body["@type"] == "ZTE.ProofingReports"
    assert body["report_count"] == 10
    ids = [r["id"] for r in body["reports"]]
    assert ids == [
        "roster",
        "vote_for",
        "page_column",
        "oval_count",
        "similar_name_emoji",
        "language",
        "style_hash",
        "overlay_u",
        "precinct_style",
        "printer_pdf",
    ]


def test_similar_names_fail_without_distinct_emoji() -> None:
    contests = [
        {
            "id": "mayor",
            "name": "Mayor",
            "vote_for": 1,
            "options": [
                {"id": "dan", "name": "Dan Sullivan", "sequence": ["🐴", "🍎"]},
                {"id": "dan2", "name": "Danny Sullivan", "sequence": ["🐴", "🍎"]},
            ],
        }
    ]
    body = proofing_reports(published={"id": "d1"}, contests=contests)
    similar = next(r for r in body["reports"] if r["id"] == "similar_name_emoji")
    assert similar["status"] == "fail"


def test_proofing_reports_http(client: TestClient) -> None:
    denied = client.get("/queries/ProofingReports")
    assert denied.status_code == 401
    empty = client.get(
        "/queries/ProofingReports",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert empty.status_code == 200
    assert empty.headers.get("cache-control") == "no-store"
    assert empty.json()["body"]["report_count"] == 10
    mayor = commit_cmd(
        client,
        "DefineContest",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Dan Sullivan",
            "party_id": "a",
            "sequence": ["🐴", "🍎"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Ada Lovelace",
            "party_id": "a",
            "sequence": ["🐴", "⚽"],
        },
    )
    commit_cmd(client, "PublishBallotDefinition", {"precinct_id": "p1"})
    q = client.get(
        "/queries/ProofingReports",
        params={"precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert q.status_code == 200, q.text
    body = q.json()["body"]
    assert body["@type"] == "ZTE.ProofingReports"
    assert body["report_count"] == 10
    roster = next(r for r in body["reports"] if r["id"] == "roster")
    assert roster["row_count"] >= 2
    vote = next(r for r in body["reports"] if r["id"] == "vote_for")
    assert vote["rows"][0]["vote_for"] == 1
    ovals = next(r for r in body["reports"] if r["id"] == "oval_count")
    assert ovals["status"] in {"ok", "fail"}
