"""Occupancy bits → NIST CVR + ERR hashes. No voter ids. No silent hash mix."""

from __future__ import annotations

from copy import deepcopy

from nist_out import (
    canonical_sha256,
    compare_counter_reports,
    counter_report,
    occupancy_cvr,
    occupancy_err,
    occupancy_log,
)

STAMP = "2026-12-16T16:00:00Z"
OPTION_CONTEST = {
    "dan": "mayor",
    "ada": "mayor",
    "mayor:write-in": "mayor",
}


def _wire(*marked: str) -> dict:
    ids = ["ada", "dan", "mayor:write-in"]
    return {
        "ballot_id": "U-FIX-1",
        "marks": [
            {"option_id": oid, "state": "mark" if oid in marked else "no_mark"}
            for oid in ids
        ],
    }


def test_cvr_has_required_nist_keys_and_no_voter_id() -> None:
    cvr = occupancy_cvr([_wire("dan")], OPTION_CONTEST, generated_at=STAMP)
    for key in (
        "@type",
        "Election",
        "GeneratedDate",
        "GpUnit",
        "ReportGeneratingDeviceIds",
        "ReportingDevice",
        "Version",
    ):
        assert key in cvr
    assert cvr["@type"] == "CVR.CastVoteRecordReport"
    row = cvr["CVR"][0]
    assert row["BallotPrePrintedId"] == "U-FIX-1"
    assert "VoterId" not in row
    assert "PartyIds" not in row
    sel = row["CVRSnapshot"][0]["CVRContest"][0]["CVRContestSelection"]
    by = {s["ContestSelectionId"]: s["SelectionPosition"][0]["HasIndication"] for s in sel}
    assert by["dan"] == "yes"
    assert by["ada"] == "no"


def test_err_counts_occupancy_marks() -> None:
    err = occupancy_err(
        [_wire("dan"), _wire("dan", "ada")],
        OPTION_CONTEST,
        generated_at=STAMP,
        vote_for={"mayor": 1},
    )
    assert err["@type"] == "ElectionResults.ElectionReport"
    contest = err["Election"][0]["Contest"][0]
    assert contest["VotesAllowed"] == 1
    counts = {
        s["@id"]: s["VoteCounts"][0]["Count"] for s in contest["ContestSelection"]
    }
    assert counts["dan"] == 2
    assert counts["ada"] == 1
    assert counts["mayor:write-in"] == 0
    wi = next(s for s in contest["ContestSelection"] if s["@id"] == "mayor:write-in")
    assert wi["IsWriteIn"] is True


def test_matching_occupancy_hashes_agree() -> None:
    wires = [_wire("dan")]
    a = counter_report(
        counter_id="cpp",
        image_set_id="set-cvr",
        wires=wires,
        option_contest=OPTION_CONTEST,
        generated_at=STAMP,
        completed_at=STAMP,
    )["report"]
    b = counter_report(
        counter_id="go",
        image_set_id="set-cvr",
        wires=deepcopy(wires),
        option_contest=OPTION_CONTEST,
        generated_at=STAMP,
        completed_at=STAMP,
    )["report"]
    c = counter_report(
        counter_id="rust",
        image_set_id="set-cvr",
        wires=deepcopy(wires),
        option_contest=OPTION_CONTEST,
        generated_at=STAMP,
        completed_at=STAMP,
    )["report"]
    assert a["cvr_report_sha256"] == b["cvr_report_sha256"] == c["cvr_report_sha256"]
    assert len(a["cvr_report_sha256"]) == 64
    out = compare_counter_reports([a, b, c], image_set_id="set-cvr", decided_at=STAMP)
    assert out["disagreement"] is None
    assert out["agreement"]["status"] == "agreed"


def test_flipped_occupancy_hash_is_detected() -> None:
    """Catalog: one counter's CVR/ERR hashes diverge → DETECTED."""
    good = [_wire("dan")]
    bad = [_wire("ada")]
    a = counter_report(
        counter_id="cpp",
        image_set_id="set-flip",
        wires=good,
        option_contest=OPTION_CONTEST,
        generated_at=STAMP,
        completed_at=STAMP,
    )["report"]
    b = counter_report(
        counter_id="go",
        image_set_id="set-flip",
        wires=deepcopy(good),
        option_contest=OPTION_CONTEST,
        generated_at=STAMP,
        completed_at=STAMP,
    )["report"]
    c = counter_report(
        counter_id="rust",
        image_set_id="set-flip",
        wires=bad,
        option_contest=OPTION_CONTEST,
        generated_at=STAMP,
        completed_at=STAMP,
    )["report"]
    assert a["cvr_report_sha256"] != c["cvr_report_sha256"]
    out = compare_counter_reports([a, b, c], image_set_id="set-flip", decided_at=STAMP)
    assert out["agreement"]["status"] == "disagreed"
    ev = out["disagreement"]
    assert ev["@type"] == "ZTE.CounterDisagreement"
    assert "no silent average" in ev["summary"]
    assert canonical_sha256(occupancy_log(good)) == a["interpretation_log_sha256"]
