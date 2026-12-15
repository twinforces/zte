"""ViewModel vectors: ACK screen must refuse PII even if a query lies."""

from viewmodel import public_board, screen_from_personal_status


def test_participation_ack() -> None:
    screen = screen_from_personal_status(
        {
            "@type": "ZTE.PersonalViewAck",
            "kind": "participation",
            "at": "2026-12-15T20:00:00Z",
            "note": "registered",
        }
    )
    assert screen["headline"] == "You voted. We got it."
    assert "Lovelace" not in str(screen)


def test_provisional_ack() -> None:
    screen = screen_from_personal_status(
        {
            "@type": "ZTE.PersonalViewAck",
            "kind": "provisional",
            "at": "2026-12-15T20:00:00Z",
            "note": "soft-deleted",
        }
    )
    assert screen["headline"] == "Provisional. We got it."


def test_leaked_family_name_is_an_error_not_a_headline() -> None:
    screen = screen_from_personal_status(
        {
            "@type": "ZTE.PersonalViewAck",
            "kind": "participation",
            "at": "2026-12-15T20:00:00Z",
            "family_name": "Lovelace",
        }
    )
    assert screen == {"error": "pii_leak", "field": "family_name"}


def test_checksum_fields_forbidden() -> None:
    for field in ("checksum_id", "E", "U", "marks", "ballot_id"):
        screen = screen_from_personal_status(
            {
                "@type": "ZTE.PersonalViewAck",
                "kind": "participation",
                "at": "2026-12-15T20:00:00Z",
                field: "nope",
            }
        )
        assert screen["error"] == "pii_leak"
        assert screen["field"] == field


def test_public_board_is_counts() -> None:
    board = public_board(
        {"active_count": 2, "removed_count": 1, "cutoff_at": None},
        [{"lastname": "Smith", "count": 2}],
        [{"firstname": "Ada", "count": 1}],
    )
    assert board["active_count"] == 2
    assert board["last_names"][0]["count"] == 2
