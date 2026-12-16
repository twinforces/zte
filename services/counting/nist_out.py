"""Occupancy WireBallot → NIST CVR + ERR-shaped aggregates + hashes.

Does not classify marks. Does not put voter ids on ordinary CVRs.
GeneratedDate is an input so hashes are deterministic.
"""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict

from agree import utc_now
from uuidv7 import uuidv7


def canonical_sha256(obj: object) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def _i18n(text: str) -> dict:
    return {
        "@type": "ElectionResults.InternationalizedText",
        "Text": [
            {
                "@type": "ElectionResults.LanguageString",
                "Content": text,
                "Language": "en",
            }
        ],
    }


def _sorted_wires(wires: list[dict]) -> list[dict]:
    return sorted(wires, key=lambda w: (w.get("ballot_id") or "", w.get("id") or ""))


def option_contest_from_book(book: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for face in book.get("faces") or []:
        for r in face.get("selection_regions") or []:
            oid = r.get("option_id")
            cid = r.get("contest_id")
            if oid and cid:
                out[oid] = cid
    return out


def occupancy_cvr(
    wires: list[dict],
    option_contest: dict[str, str],
    *,
    generated_at: str,
    election_id: str = "election-occupancy",
    gp_id: str = "gp-occupancy",
    device_id: str = "device-occupancy",
) -> dict:
    contests: dict[str, set[str]] = defaultdict(set)
    for oid, cid in option_contest.items():
        contests[cid].add(oid)
    contest_list = []
    for cid in sorted(contests):
        sels = [
            {"@id": oid, "@type": "CVR.ContestSelection"}
            for oid in sorted(contests[cid])
        ]
        contest_list.append(
            {
                "@id": cid,
                "@type": "CVR.Contest",
                "ContestSelection": sels,
                "Name": cid,
            }
        )
    if not contest_list:
        contest_list = [
            {
                "@id": "empty",
                "@type": "CVR.Contest",
                "ContestSelection": [{"@id": "none", "@type": "CVR.ContestSelection"}],
                "Name": "empty",
            }
        ]
    cvr_rows = []
    for i, w in enumerate(_sorted_wires(wires)):
        snap_id = f"snap-{i}"
        by_contest: dict[str, list[dict]] = defaultdict(list)
        for m in w.get("marks") or []:
            oid = m.get("option_id") or ""
            cid = option_contest.get(oid) or "unknown"
            indicated = "yes" if m.get("state") == "mark" else "no"
            by_contest[cid].append(
                {
                    "@type": "CVR.CVRContestSelection",
                    "ContestSelectionId": oid,
                    "SelectionPosition": [
                        {
                            "@type": "CVR.SelectionPosition",
                            "HasIndication": indicated,
                            "NumberVotes": 1 if indicated == "yes" else 0,
                        }
                    ],
                }
            )
        cvr_contests = [
            {
                "@type": "CVR.CVRContest",
                "ContestId": cid,
                "CVRContestSelection": sorted(
                    sels, key=lambda s: s["ContestSelectionId"]
                ),
            }
            for cid, sels in sorted(by_contest.items())
        ]
        cvr_rows.append(
            {
                "@type": "CVR.CVR",
                "BallotPrePrintedId": w.get("ballot_id") or "",
                "CurrentSnapshotId": snap_id,
                "ElectionId": election_id,
                "CVRSnapshot": [
                    {
                        "@id": snap_id,
                        "@type": "CVR.CVRSnapshot",
                        "Type": "original",
                        "CVRContest": cvr_contests,
                    }
                ],
            }
        )
    return {
        "@type": "CVR.CastVoteRecordReport",
        "Version": "1.0.0",
        "GeneratedDate": generated_at,
        "Election": [
            {
                "@id": election_id,
                "@type": "CVR.Election",
                "Contest": contest_list,
                "ElectionScopeId": gp_id,
                "Name": "occupancy",
            }
        ],
        "GpUnit": [{"@id": gp_id, "@type": "CVR.GpUnit", "Type": "precinct"}],
        "ReportingDevice": [
            {
                "@id": device_id,
                "@type": "CVR.ReportingDevice",
                "Application": "zte-occupancy",
            }
        ],
        "ReportGeneratingDeviceIds": [device_id],
        "CVR": cvr_rows,
    }


def occupancy_err(
    wires: list[dict],
    option_contest: dict[str, str],
    *,
    generated_at: str,
    gp_id: str = "gp-occupancy",
    vote_for: dict[str, int] | None = None,
) -> dict:
    vote_for = vote_for or {}
    counts: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for w in wires:
        for m in w.get("marks") or []:
            if m.get("state") != "mark":
                continue
            oid = m.get("option_id") or ""
            cid = option_contest.get(oid) or "unknown"
            counts[cid][oid] += 1
    contests_out = []
    for cid in sorted(set(option_contest.values()) | set(counts)):
        oids = sorted(
            {oid for oid, c in option_contest.items() if c == cid} | set(counts[cid])
        )
        selections = []
        for oid in oids:
            selections.append(
                {
                    "@id": oid,
                    "@type": "ElectionResults.CandidateSelection",
                    "IsWriteIn": ":write-in" in oid,
                    "VoteCounts": [
                        {
                            "@type": "ElectionResults.VoteCounts",
                            "Count": counts[cid][oid],
                            "GpUnitId": gp_id,
                            "Type": "total",
                        }
                    ],
                }
            )
        contests_out.append(
            {
                "@id": cid,
                "@type": "ElectionResults.CandidateContest",
                "ElectionDistrictId": gp_id,
                "Name": _i18n(cid),
                "VotesAllowed": int(vote_for.get(cid) or 1),
                "ContestSelection": selections,
            }
        )
    return {
        "@type": "ElectionResults.ElectionReport",
        "Format": "summary-contest",
        "GeneratedDate": generated_at,
        "Issuer": "ZTE occupancy",
        "IssuerAbbreviation": "ZTE",
        "SequenceStart": 1,
        "SequenceEnd": 1,
        "Status": "unofficial-complete",
        "VendorApplicationId": "zte-occupancy",
        "GpUnit": [
            {"@id": gp_id, "@type": "ElectionResults.ReportingUnit", "Type": "precinct"}
        ],
        "Election": [
            {
                "@type": "ElectionResults.Election",
                "ElectionScopeId": gp_id,
                "StartDate": generated_at[:10],
                "EndDate": generated_at[:10],
                "Name": _i18n("occupancy"),
                "Type": "general",
                "Contest": contests_out,
            }
        ],
    }


def occupancy_log(wires: list[dict]) -> dict:
    rows = []
    for w in _sorted_wires(wires):
        marks = sorted(
            (w.get("marks") or []),
            key=lambda m: m.get("option_id") or "",
        )
        rows.append(
            {
                "ballot_id": w.get("ballot_id") or "",
                "marks": [
                    {"option_id": m.get("option_id"), "state": m.get("state")}
                    for m in marks
                ],
            }
        )
    return {"@type": "ZTE.OccupancyLog", "ballots": rows}


def counter_report(
    *,
    counter_id: str,
    image_set_id: str,
    wires: list[dict],
    option_contest: dict[str, str],
    generated_at: str,
    vote_for: dict[str, int] | None = None,
    completed_at: str | None = None,
) -> dict:
    cvr = occupancy_cvr(wires, option_contest, generated_at=generated_at)
    err = occupancy_err(
        wires, option_contest, generated_at=generated_at, vote_for=vote_for
    )
    log = occupancy_log(wires)
    return {
        "report": {
            "@type": "ZTE.CounterReport",
            "counter_id": counter_id,
            "image_set_id": image_set_id,
            "cvr_report_sha256": canonical_sha256(cvr),
            "contest_result_sha256": canonical_sha256(err),
            "interpretation_log_sha256": canonical_sha256(log),
            "completed_at": completed_at or utc_now(),
        },
        "cvr": cvr,
        "err": err,
    }


def compare_counter_reports(
    reports: list[dict],
    *,
    image_set_id: str | None = None,
    decided_at: str | None = None,
) -> dict:
    """Hash-level DETECTED. Does not average SHA-256 values."""
    if len(reports) != 3:
        raise ValueError("agreement needs exactly three counters")
    ids = [r["counter_id"] for r in reports]
    if len(set(ids)) != 3:
        raise ValueError("counter_ids must be distinct")
    triples = [
        (
            r["cvr_report_sha256"],
            r["contest_result_sha256"],
            r["interpretation_log_sha256"],
        )
        for r in reports
    ]
    agreed = len(set(triples)) == 1
    stamp = decided_at or utc_now()
    set_id = image_set_id or reports[0].get("image_set_id") or uuidv7()
    agreement = {
        "@type": "ZTE.CounterAgreement",
        "image_set_id": set_id,
        "status": "agreed" if agreed else "disagreed",
        "counter_ids": ids,
        "decided_at": stamp,
    }
    if agreed:
        return {"agreement": agreement, "disagreement": None}
    return {
        "agreement": agreement,
        "disagreement": {
            "@type": "ZTE.CounterDisagreement",
            "image_set_id": set_id,
            "counter_ids": ids,
            "summary": "CVR/ERR/log hashes differ; no silent average",
            "detected_at": stamp,
        },
    }
