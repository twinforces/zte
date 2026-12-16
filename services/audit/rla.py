"""Ballot-comparison RLA sample. Public seed. Alpha is a knob, not a constant.

Does not read marks. Does not fetch camera originals. Domain zte-rla:
so a count shuffle seed cannot collide.
"""

from __future__ import annotations

import hashlib
import json
import math

from uuidv7 import uuidv7


def canonical_sha256(obj: object) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(raw).hexdigest()


def permute_ids(ids: list[str], seed: str) -> list[str]:
    """Fisher–Yates with SHA-256(zte-rla:{seed}:{i}). Does not mutate ids."""
    out = list(ids)
    n = len(out)
    for i in range(n - 1, 0, -1):
        digest = hashlib.sha256(f"zte-rla:{seed}:{i}".encode("utf-8")).digest()
        j = int.from_bytes(digest[:8], "big") % (i + 1)
        out[i], out[j] = out[j], out[i]
    return out


def comparison_n(*, alpha: float, diluted_margin: float, universe: int) -> int:
    """Ballots to draw if the CVR matches paper. Caller supplies alpha.

    n = ceil( ln(alpha) / ln(1 - diluted_margin) ), capped at the universe.
    Zero margin cannot confirm. Alpha must be in (0, 1).
    """
    if not 0 < alpha < 1:
        raise ValueError("alpha_knob")
    if not 0 < diluted_margin <= 1:
        raise ValueError("diluted_margin")
    if universe < 1:
        raise ValueError("empty_universe")
    n = math.ceil(math.log(alpha) / math.log(1.0 - diluted_margin))
    if n < 1:
        n = 1
    return min(n, universe)


def draw_sample(
    ids: list[str],
    *,
    seed: str,
    alpha: float,
    diluted_margin: float,
    image_set_id: str,
    as_of: str,
    contest_id: str | None = None,
    sample_id: str | None = None,
    n: int | None = None,
) -> dict:
    if not seed.strip():
        raise ValueError("missing_seed")
    unique = list(dict.fromkeys(ids))
    need = comparison_n(
        alpha=alpha, diluted_margin=diluted_margin, universe=len(unique)
    )
    if n is None:
        size = need
    else:
        if n < 1:
            raise ValueError("bad_n")
        if n < need:
            raise ValueError("under_sample")
        size = min(n, len(unique))
    order = permute_ids(unique, seed)[:size]
    rec = {
        "@type": "ZTE.RLASample",
        "id": sample_id or uuidv7(),
        "image_set_id": image_set_id,
        "seed": seed,
        "alpha": alpha,
        "diluted_margin": diluted_margin,
        "n": size,
        "order": order,
        "order_sha256": canonical_sha256(order),
        "as_of": as_of,
    }
    if contest_id:
        rec["contest_id"] = contest_id
    return rec


def expand_sample(rec: dict, ids: list[str], *, extra: int) -> dict:
    if extra < 1:
        raise ValueError("bad_n")
    unique = list(dict.fromkeys(ids))
    full = permute_ids(unique, rec["seed"])
    have = list(rec.get("order") or [])
    nxt = [x for x in full if x not in have]
    take = nxt[:extra]
    order = have + take
    out = dict(rec)
    out["n"] = len(order)
    out["order"] = order
    out["order_sha256"] = canonical_sha256(order)
    out["expanded"] = True
    return out


def order_matches(rec: dict, claimed: list[str]) -> bool:
    return claimed == list(rec.get("order") or [])


def occupancy_fp(wire: dict) -> tuple:
    marks = tuple(
        sorted((m.get("option_id") or "", m.get("state") or "") for m in (wire.get("marks") or []))
    )
    return (wire.get("ballot_id") or "", marks)


def compare_paper(
    rec: dict,
    *,
    ballot_id: str,
    cvr_wire: dict,
    paper_marks: list[dict],
    detected_at: str,
) -> dict:
    """Two humans read paper. CVR is published occupancy. No silent majority. No auto-expand."""
    if ballot_id not in (rec.get("order") or []):
        raise ValueError("not_in_sample")
    if len(paper_marks) < 2:
        raise ValueError("need_two_readers")
    papers = []
    actors = []
    for row in paper_marks:
        actors.append(row.get("actor_id") or "")
        papers.append(occupancy_fp(row.get("wire") or {}))
    if any(p[0] and p[0] != ballot_id for p in papers):
        raise ValueError("ballot_mismatch")
    cvr_fp = occupancy_fp(cvr_wire)
    if cvr_fp[0] and cvr_fp[0] != ballot_id:
        raise ValueError("ballot_mismatch")
    if len(set(papers)) != 1:
        return {
            "status": "paper_disagreed",
            "ballot_id": ballot_id,
            "sample_id": rec["id"],
            "disagreement": {
                "@type": "ZTE.RLAPaperDisagreement",
                "sample_id": rec["id"],
                "ballot_id": ballot_id,
                "actor_ids": actors,
                "summary": "paper readers differ; no silent majority",
                "detected_at": detected_at,
            },
        }
    if papers[0] != cvr_fp:
        return {
            "status": "cvr_mismatch",
            "ballot_id": ballot_id,
            "sample_id": rec["id"],
            "disagreement": {
                "@type": "ZTE.RLADiscrepancy",
                "sample_id": rec["id"],
                "ballot_id": ballot_id,
                "summary": "paper occupancy differs from CVR; expand is a command",
                "detected_at": detected_at,
            },
        }
    return {
        "status": "match",
        "ballot_id": ballot_id,
        "sample_id": rec["id"],
        "disagreement": None,
        "decided_at": detected_at,
    }
