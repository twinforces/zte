"""Lab oracles for the comic-book fake election. Not SSA/SAVE.

Felon oracle: middle name Villain. PO-box oracle: residence colocator PO:.
Either denial is enough. Lookups stay VRI-shaped and omit civil names.
"""

from __future__ import annotations

import os
from typing import Any

from comic_voters import MIDDLE_VILLAIN
from irs990_addresses import colocator_kind
from oracle import NullOracleDriver

VRI_RESPONSE = "VRI.VoterRecordsResponse"


def _middle(record: dict | None) -> str:
    if not record:
        return ""
    voter = record.get("Voter") or {}
    name = voter.get("Name") or {}
    mid = name.get("MiddleName")
    if isinstance(mid, list) and mid:
        return str(mid[0])
    if isinstance(mid, str):
        return mid
    return str(record.get("middle_name") or "")


def _colocator(record: dict | None) -> str:
    if not record:
        return ""
    return str(record.get("colocator") or "")


class ComicFelonOracle:
    """Villain middle names are felons. Office classification is not this port."""

    def eligibility(self, voter_id: str, record: dict | None = None) -> dict:
        del voter_id
        if _middle(record) == MIDDLE_VILLAIN:
            return {
                "@type": VRI_RESPONSE,
                "eligible": False,
                "alive": True,
                "VoterClassification": [
                    {
                        "@type": "VRI.VoterClassification",
                        "Type": "felon",
                        "Assertion": "yes",
                    }
                ],
            }
        return {"@type": VRI_RESPONSE, "eligible": True, "alive": True}

    def alive(self, voter_id: str, record: dict | None = None) -> bool:
        del voter_id
        return bool(record)

    def commit_test_ballot(self, wire: dict) -> dict:
        return NullOracleDriver().commit_test_ballot(wire)

    def note_image_commitment(self, commit_id: str) -> None:
        del commit_id

    def note_printed(self, printed_code: str) -> None:
        del printed_code

    def reveal_test_ballot(self, commit_id: str) -> dict:
        raise ValueError("early reveal")


class PoBoxResidenceOracle:
    """A PO: colocator is not a residence. People do not live at a post office."""

    def eligibility(self, voter_id: str, record: dict | None = None) -> dict:
        del voter_id
        if colocator_kind(_colocator(record)) == "po":
            return {
                "@type": VRI_RESPONSE,
                "eligible": False,
                "alive": True,
                "OtherReason": "po-box-residence",
            }
        return {"@type": VRI_RESPONSE, "eligible": True, "alive": True}

    def alive(self, voter_id: str, record: dict | None = None) -> bool:
        del voter_id
        return bool(record)

    def commit_test_ballot(self, wire: dict) -> dict:
        return NullOracleDriver().commit_test_ballot(wire)

    def note_image_commitment(self, commit_id: str) -> None:
        del commit_id

    def note_printed(self, printed_code: str) -> None:
        del printed_code

    def reveal_test_ballot(self, commit_id: str) -> dict:
        raise ValueError("early reveal")


class ConjunctionOracle:
    """Eligible only if every inner oracle agrees. First denial wins."""

    def __init__(self, inners: list[Any]) -> None:
        self.inners = list(inners)

    def eligibility(self, voter_id: str, record: dict | None = None) -> dict:
        last = {"@type": VRI_RESPONSE, "eligible": True, "alive": True}
        for inner in self.inners:
            last = inner.eligibility(voter_id, record=record)
            if not last.get("eligible"):
                return last
        return last

    def alive(self, voter_id: str, record: dict | None = None) -> bool:
        if not self.inners:
            return False
        return all(inner.alive(voter_id, record=record) for inner in self.inners)

    def commit_test_ballot(self, wire: dict) -> dict:
        return self.inners[0].commit_test_ballot(wire)

    def note_image_commitment(self, commit_id: str) -> None:
        for inner in self.inners:
            inner.note_image_commitment(commit_id)

    def note_printed(self, printed_code: str) -> None:
        for inner in self.inners:
            note = getattr(inner, "note_printed", None)
            if note:
                note(printed_code)

    def reveal_test_ballot(self, commit_id: str) -> dict:
        return self.inners[0].reveal_test_ballot(commit_id)


def demo_oracles() -> ConjunctionOracle:
    return ConjunctionOracle([ComicFelonOracle(), PoBoxResidenceOracle()])


def oracle_from_env() -> Any:
    name = (os.environ.get("ZTE_ORACLE") or "").strip().lower()
    if name in {"demo", "lane", "comic"}:
        return demo_oracles()
    return None
