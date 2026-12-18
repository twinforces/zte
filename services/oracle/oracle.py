"""OracleDriver: eligibility, aliveness, test-ballot commit/reveal.

The office does not solely grade the tests. Reveal is after image commitment.
Default is Null. Pytest uses Memory. Handlers must not import an SSA or SAVE SDK.
"""

from __future__ import annotations

import uuid
from typing import Any, Protocol

VRI_FORBIDDEN = frozenset(
    {
        "marks",
        "ballot_id",
        "checksum_id",
        "E",
        "U",
        "printed_code",
        "family_name",
        "given_name",
        "boxes",
        "cvr",
        "choices",
    }
)


class OracleDriver(Protocol):
    def eligibility(self, voter_id: str, record: dict | None = None) -> dict: ...

    def alive(self, voter_id: str, record: dict | None = None) -> bool: ...

    def commit_test_ballot(self, wire: dict) -> dict: ...

    def note_image_commitment(self, commit_id: str) -> None: ...

    def note_printed(self, printed_code: str) -> None: ...

    def reveal_test_ballot(self, commit_id: str) -> dict: ...


def _require_wire(wire: dict) -> dict:
    if not isinstance(wire, dict) or wire.get("@type") != "ZTE.WireBallot":
        raise ValueError("not a WireBallot")
    return dict(wire)


class NullOracleDriver:
    """Stub. Lookups vanish. Pytest default when no oracle is injected."""

    def eligibility(self, voter_id: str, record: dict | None = None) -> dict:
        del voter_id, record
        return {"@type": "VRI.VoterRecordsResponse", "eligible": False}

    def alive(self, voter_id: str, record: dict | None = None) -> bool:
        del voter_id, record
        return False

    def commit_test_ballot(self, wire: dict) -> dict:
        _require_wire(wire)
        return {"@type": "ZTE.TestBallotCommit", "id": "null"}

    def note_image_commitment(self, commit_id: str) -> None:
        del commit_id

    def note_printed(self, printed_code: str) -> None:
        del printed_code

    def reveal_test_ballot(self, commit_id: str) -> dict:
        del commit_id
        raise ValueError("early reveal")


class MemoryOracleDriver:
    """Harness fake. Same DTOs, no SSA/SAVE."""

    def __init__(self) -> None:
        self.roll: dict[str, dict] = {}
        self.commits: dict[str, dict] = {}
        self.committed_images: set[str] = set()

    def put_eligibility(self, voter_id: str, *, eligible: bool, alive: bool) -> None:
        self.roll[voter_id] = {
            "@type": "VRI.VoterRecordsResponse",
            "eligible": bool(eligible),
            "alive": bool(alive),
        }

    def eligibility(self, voter_id: str, record: dict | None = None) -> dict:
        del record
        rec = self.roll.get(voter_id)
        if rec is None:
            return {"@type": "VRI.VoterRecordsResponse", "eligible": False}
        return {k: v for k, v in rec.items() if k not in VRI_FORBIDDEN}

    def alive(self, voter_id: str, record: dict | None = None) -> bool:
        del record
        rec = self.roll.get(voter_id)
        if rec is None:
            return False
        return bool(rec.get("alive"))

    def commit_test_ballot(self, wire: dict) -> dict:
        body = _require_wire(wire)
        cid = str(uuid.uuid4())
        rec = {"@type": "ZTE.TestBallotCommit", "id": cid, "wire": body}
        self.commits[cid] = rec
        return {"@type": "ZTE.TestBallotCommit", "id": cid}

    def note_image_commitment(self, commit_id: str) -> None:
        if commit_id not in self.commits:
            raise ValueError("unknown commit")
        self.committed_images.add(commit_id)

    def note_printed(self, printed_code: str) -> None:
        """Same hop as canary NoteImageCommitment. Unknown U is a no-op."""
        for cid, rec in self.commits.items():
            if rec["wire"].get("ballot_id") == printed_code:
                self.committed_images.add(cid)

    def reveal_test_ballot(self, commit_id: str) -> dict:
        rec = self.commits.get(commit_id)
        if rec is None:
            raise ValueError("unknown commit")
        if commit_id not in self.committed_images:
            raise ValueError("early reveal")
        return {
            "@type": "ZTE.TestBallotReveal",
            "id": commit_id,
            "wire": rec["wire"],
        }


class ObservedOracleDriver:
    """Meter identity is method.OracleDriver. Voter ids and wires are not tags."""

    def __init__(self, inner: OracleDriver, obs: Any) -> None:
        self.inner = inner
        self.obs = obs

    def _call(self, method: str, fn: Any) -> Any:
        name = f"{method}.OracleDriver"
        try:
            with self.obs.time(name):
                return fn()
        except Exception:
            self.obs.count(f"{name}.error", 1)
            raise

    def eligibility(self, voter_id: str, record: dict | None = None) -> dict:
        return self._call(
            "eligibility", lambda: self.inner.eligibility(voter_id, record=record)
        )

    def alive(self, voter_id: str, record: dict | None = None) -> bool:
        return self._call("alive", lambda: self.inner.alive(voter_id, record=record))

    def commit_test_ballot(self, wire: dict) -> dict:
        return self._call(
            "commit_test_ballot", lambda: self.inner.commit_test_ballot(wire)
        )

    def note_image_commitment(self, commit_id: str) -> None:
        return self._call(
            "note_image_commitment",
            lambda: self.inner.note_image_commitment(commit_id),
        )

    def note_printed(self, printed_code: str) -> None:
        note = getattr(self.inner, "note_printed", None)
        if note is None:
            return None
        return self._call("note_printed", lambda: note(printed_code))

    def reveal_test_ballot(self, commit_id: str) -> dict:
        return self._call(
            "reveal_test_ballot", lambda: self.inner.reveal_test_ballot(commit_id)
        )


def observe_oracle(inner: OracleDriver, obs: Any) -> OracleDriver:
    if isinstance(inner, ObservedOracleDriver):
        return inner
    return ObservedOracleDriver(inner, obs)
