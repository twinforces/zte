"""NotificationDriver: out-of-band ACKs. Never ballot content.

Default is Null. Pytest uses Memory. Live wrap is the mobile OS later.
Handlers must not import APNs or FCM.
"""

from __future__ import annotations

from typing import Any, Protocol

ACK_ALLOWED = frozenset({"@type", "kind", "at", "note"})
VOTER_KINDS = frozenset({"participation", "provisional"})
OFFICIAL_KINDS = frozenset({"disagreement", "mulligan"})
VOTER_TYPE = "ZTE.PersonalViewAck"
OFFICIAL_TYPE = "ZTE.OfficialAlert"


class NotificationDriver(Protocol):
    def send(self, channel: str, payload: dict) -> dict: ...


def validate_payload(payload: dict) -> dict:
    """ACK or EEL-derived official alert. Ballot images and marks are forbidden."""
    if not isinstance(payload, dict):
        raise ValueError("payload must be an object")
    extra = set(payload) - ACK_ALLOWED
    if extra:
        raise ValueError(f"forbidden field {sorted(extra)[0]}")
    kind = payload.get("kind")
    typ = payload.get("@type")
    if typ == VOTER_TYPE:
        if kind not in VOTER_KINDS:
            raise ValueError("unknown voter kind")
    elif typ == OFFICIAL_TYPE:
        if kind not in OFFICIAL_KINDS:
            raise ValueError("unknown official kind")
    else:
        raise ValueError("unknown notification type")
    for v in payload.values():
        if isinstance(v, (bytes, bytearray)):
            raise ValueError("binary payload forbidden")
    return {k: payload[k] for k in ACK_ALLOWED if k in payload}


class NullNotificationDriver:
    """Stub. ACKs vanish. Pytest default. No mobile OS required."""

    def send(self, channel: str, payload: dict) -> dict:
        if not channel:
            raise ValueError("missing channel")
        return validate_payload(payload)


class MemoryNotificationDriver:
    """Harness fake. Same DTO, no push."""

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    def send(self, channel: str, payload: dict) -> dict:
        if not channel:
            raise ValueError("missing channel")
        body = validate_payload(payload)
        self.sent.append({"channel": channel, "payload": dict(body)})
        return body


class ObservedNotificationDriver:
    """Meter identity is send.NotificationDriver. Channel and voter ids are not tags."""

    def __init__(self, inner: NotificationDriver, obs: Any) -> None:
        self.inner = inner
        self.obs = obs

    def send(self, channel: str, payload: dict) -> dict:
        try:
            with self.obs.time("send.NotificationDriver"):
                return self.inner.send(channel, payload)
        except Exception:
            self.obs.count("send.NotificationDriver.error", 1)
            raise


def observe_notify(inner: NotificationDriver, obs: Any) -> NotificationDriver:
    if isinstance(inner, ObservedNotificationDriver):
        return inner
    return ObservedNotificationDriver(inner, obs)
