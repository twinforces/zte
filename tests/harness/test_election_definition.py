"""Candidates, initiatives, and propositions are election definition, not VRI."""

from __future__ import annotations

from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image

from http_helpers import cmd, commit_cmd, commit_register
from layout import HEIGHT, WIDTH


def test_preview_png_needs_actor_and_paints_empty_definition(client: TestClient) -> None:
    denied = client.get("/preview/ballot.png")
    assert denied.status_code == 401
    png = client.get(
        "/preview/ballot.png",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert png.status_code == 200
    assert png.headers["content-type"].startswith("image/png")
    assert png.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_register_candidate_is_not_a_roll_command(client: TestClient) -> None:
    r = cmd(client, "RegisterCandidate", "gov", {"name": "Dan"})
    assert r.status_code == 404


def test_define_contest_is_gov_clerk(client: TestClient) -> None:
    denied = cmd(
        client,
        "DefineContest",
        "party-a",
        {"name": "Mayor", "kind": "candidate_office", "vote_for": 1},
    )
    assert denied.status_code == 403
    assert denied.json()["code"] == "gov_required"
    r = cmd(
        client,
        "DefineContest",
        "gov",
        {
            "name": "Mayor",
            "kind": "candidate_office",
            "vote_for": 1,
            "VoteVariation": "n-of-m",
            "VotesAllowed": 1,
            "NumberElected": 1,
            "HasRotation": False,
        },
    )
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"
    listed = client.get("/queries/ListContests")
    assert listed.status_code == 401
    live = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    contests = live.json()["body"]["contests"]
    names = [c["name"] for c in contests]
    assert names == ["Mayor"]
    assert contests[0]["VoteVariation"] == "n-of-m"
    assert contests[0]["NumberElected"] == 1


def test_candidate_and_proposition_layout(client: TestClient) -> None:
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
    prop = commit_cmd(
        client,
        "DefineContest",
        {"name": "Measure A parks", "kind": "proposition", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": prop,
            "name": "Yes",
            "party_id": "measure",
            "sequence": ["🔑", "🎯"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": prop,
            "name": "No",
            "party_id": "measure",
            "sequence": ["🔑", "🚗"],
        },
    )
    listed = client.get(
        "/queries/ListContests", headers={"X-ZTE-Actor-Key-Id": "gov"}
    )
    kinds = {c["kind"] for c in listed.json()["body"]["contests"]}
    assert kinds == {"candidate_office", "proposition"}
    preview = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": "U-ADMIN-1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert preview.status_code == 200, preview.text
    book = preview.json()["body"]
    assert book["@type"] == "ZTE.BallotBook"
    assert book["printed_code"] == "U-ADMIN-1"
    names = {r["option_id"] for f in book["faces"] for r in f["selection_regions"]}
    assert len(names) == 4
    # Voter roll is a different ledger table.
    commit_register(client, "Ada", "Lovelace")
    voters = client.get("/queries/PublicAggregates").json()["body"]
    assert voters["active_count"] == 1
    png = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-ADMIN-1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert png.status_code == 200, png.text[:200]
    assert png.headers["content-type"].startswith("image/png")
    assert png.content[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(png.content) > 1000


def test_write_in_contest_previews_without_named_options(client: TestClient) -> None:
    cid = commit_cmd(
        client,
        "DefineContest",
        {
            "name": "Mayor",
            "kind": "candidate_office",
            "vote_for": 1,
            "write_in": True,
        },
    )["contest_id"]
    preview = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": "U-WRITEIN-1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert preview.status_code == 200, preview.text
    book = preview.json()["body"]
    ids = {r["option_id"] for f in book["faces"] for r in f["selection_regions"]}
    assert ids == {f"{cid}:write-in"}
    boxes = [b for f in book["faces"] for b in f.get("write_in_boxes") or []]
    assert len(boxes) == 1


def test_local_measure_and_hints_are_per_precinct(client: TestClient) -> None:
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
    parks = commit_cmd(
        client,
        "DefineContest",
        {"name": "Parks levy", "kind": "initiative", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": parks,
            "name": "Yes",
            "party_id": "measure",
            "sequence": ["🔑", "🎯"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": parks,
            "name": "No",
            "party_id": "measure",
            "sequence": ["🔑", "🚗"],
        },
    )
    denied = cmd(
        client,
        "AssignStyleContest",
        "party-a",
        {"precinct_id": "p-city", "contest_id": mayor},
    )
    assert denied.status_code == 403
    commit_cmd(
        client,
        "AssignStyleContest",
        {"precinct_id": "p-city", "contest_id": mayor},
    )
    commit_cmd(
        client,
        "AssignStyleContest",
        {
            "precinct_id": "p-city",
            "contest_id": parks,
            "break_before": True,
        },
    )
    commit_cmd(
        client,
        "AssignStyleContest",
        {"precinct_id": "p-rural", "contest_id": mayor},
    )
    city = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": "U-CITY", "precinct_id": "p-city"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    rural = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": "U-RURAL", "precinct_id": "p-rural"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert city.status_code == 200, city.text
    assert rural.status_code == 200, rural.text
    city_book = city.json()["body"]
    rural_book = rural.json()["body"]
    city_ids = {
        r["contest_id"]
        for f in city_book["faces"]
        for r in f["selection_regions"]
    }
    rural_ids = {
        r["contest_id"]
        for f in rural_book["faces"]
        for r in f["selection_regions"]
    }
    assert city_ids == {mayor, parks}
    assert rural_ids == {mayor}
    assert city_book["page_count"] == 2
    assert rural_book["page_count"] == 1
    assert city_book["ballot_style_id"] == "p-city"
    styles = client.get(
        "/queries/ListBallotStyles",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["styles"]
    precincts = {s["precinct_id"] for s in styles}
    assert precincts == {"p-city", "p-rural"}
    headers = {"X-ZTE-Actor-Key-Id": "gov"}
    p1 = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-CITY", "precinct_id": "p-city", "page": 1},
        headers=headers,
    )
    p2 = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-CITY", "precinct_id": "p-city", "page": 2},
        headers=headers,
    )
    missing = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-CITY", "precinct_id": "p-city", "page": 9},
        headers=headers,
    )
    assert p1.status_code == 200, p1.text[:200]
    assert p2.status_code == 200, p2.text[:200]
    assert missing.status_code == 404
    assert Image.open(BytesIO(p1.content)).size == (WIDTH, HEIGHT)
    assert Image.open(BytesIO(p2.content)).size == (WIDTH, HEIGHT)


def test_option_requires_accepted_contest(client: TestClient) -> None:
    r = cmd(
        client,
        "DefineOption",
        "gov",
        {
            "contest_id": "nope",
            "name": "Yes",
            "sequence": ["🐴", "🍎"],
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "no_contest"


def test_soft_delete_contest_drops_preview(client: TestClient) -> None:
    cid = commit_cmd(
        client,
        "DefineContest",
        {"name": "Initiative 1", "kind": "initiative", "vote_for": 1},
    )["contest_id"]
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": cid,
            "name": "Yes",
            "party_id": "measure",
            "sequence": ["🍕", "🍎"],
        },
    )
    commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": cid,
            "name": "No",
            "party_id": "measure",
            "sequence": ["🍕", "⚽"],
        },
    )
    commit_cmd(client, "SoftDeleteContest", {"record_id": cid})
    preview = client.get(
        "/queries/BallotFacePreview",
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    regions = [
        r
        for f in preview.json()["body"]["faces"]
        for r in f["selection_regions"]
    ]
    assert regions == []


def test_publish_ballot_definition_then_query(client: TestClient) -> None:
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
    denied = cmd(client, "PublishBallotDefinition", "party-a", {"precinct_id": "p1"})
    assert denied.status_code == 403
    missing = client.get(
        "/queries/PublishedBallotDefinition",
        params={"precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert missing.status_code == 404
    pub = commit_cmd(client, "PublishBallotDefinition", {"precinct_id": "p1"})
    assert pub["definition_id"]
    assert pub["page_count"] >= 1
    assert len(pub["yaml_sha256"]) == 64
    q = client.get(
        "/queries/PublishedBallotDefinition",
        params={"precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert q.status_code == 200, q.text
    body = q.json()["body"]
    assert body["@type"] == "ZTE.PublishedBallotDefinition"
    assert body["id"] == pub["definition_id"]
    assert body["book"]["template"] is True
    assert body["book"]["faces"][0]["barcode"]["payload"] == "p1/p1"
    assert "!ZTE.BallotBook" in body["yaml"]
    yml = client.get(
        "/export/ballot-definition.yaml",
        params={"precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert yml.status_code == 200
    assert yml.text == body["yaml"]
    shop = client.get(
        "/export/ballot-definition.json",
        params={"precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert shop.status_code == 200, shop.text
    pack = shop.json()
    assert pack["@type"] == "ZTE.BallotDefinitionShopPackage"
    assert pack["definition_id"] == pub["definition_id"]
    assert pack["book"]["template"] is True
    assert len(pack["json_sha256"]) == 64
    assert pack["json_sha256"] == pub["json_sha256"]
    assert pack["json_sha256"] == body["json_sha256"]
    assert pack["yaml_sha256"] == pub["yaml_sha256"]
    png_a = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-SHEET-A", "precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    png_b = client.get(
        "/preview/ballot.png",
        params={"printed_code": "U-SHEET-B", "precinct_id": "p1"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert png_a.status_code == 200
    assert png_b.status_code == 200
    assert png_a.content != png_b.content


def test_style_rotation_and_split_hints(client: TestClient) -> None:
    mayor = commit_cmd(
        client,
        "DefineContest",
        {
            "name": "Mayor",
            "kind": "candidate_office",
            "vote_for": 1,
            "HasRotation": True,
        },
    )["contest_id"]
    dan = commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Dan Sullivan",
            "party_id": "a",
            "sequence": ["🐴", "🍎"],
        },
    )["option_id"]
    ada = commit_cmd(
        client,
        "DefineOption",
        {
            "contest_id": mayor,
            "name": "Ada Lovelace",
            "party_id": "a",
            "sequence": ["🐴", "⚽"],
        },
    )["option_id"]
    commit_cmd(
        client,
        "AssignStyleContest",
        {
            "precinct_id": "p1-east",
            "contest_id": mayor,
            "rotation_index": 1,
            "split_of": "p1",
        },
    )
    preview = client.get(
        "/queries/BallotFacePreview",
        params={"printed_code": "U-SPLIT", "precinct_id": "p1-east"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    )
    assert preview.status_code == 200, preview.text
    oids = [
        r["option_id"]
        for f in preview.json()["body"]["faces"]
        for r in f["selection_regions"]
        if r.get("contest_id") == mayor
    ]
    assert oids == [ada, dan]
    styles = client.get(
        "/queries/ListBallotStyles",
        params={"precinct_id": "p1-east"},
        headers={"X-ZTE-Actor-Key-Id": "gov"},
    ).json()["body"]["styles"]
    assert styles[0]["split_of"] == "p1"
    assert styles[0]["assignments"][0]["rotation_index"] == 1
