"""Canary glass: Patriot greeting plus occupancy record. No civil name."""

from viewmodel import CANARY_GREETING, screen_from_canary_page


def test_canary_greeting_and_record() -> None:
    screen = screen_from_canary_page(
        {
            "@type": "ZTE.CanaryPage",
            "revealed_at": "2026-11-03T21:00:00Z",
            "image_asset": "CanaryBallot",
            "recorded": [
                {"contest": "Mayor", "option": "Dan Sullivan", "state": "no_mark"},
                {"contest": "Mayor", "option": "Ada Lovelace", "state": "mark"},
                {
                    "contest": "Shall the city keep the parks in trust?",
                    "option": "Yes",
                    "state": "mark",
                },
                {
                    "contest": "Shall the city keep the parks in trust?",
                    "option": "No",
                    "state": "no_mark",
                },
            ],
        }
    )
    assert screen["greeting"] == CANARY_GREETING
    assert screen["image_asset"] == "CanaryBallot"
    assert screen["greeting"].startswith("Greetings Patriot")
    assert screen["contests"][0]["name"] == "Mayor"
    assert screen["contests"][0]["options"][1] == {
        "name": "Ada Lovelace",
        "marked": True,
    }
    assert screen["contests"][1]["options"][0]["marked"] is True


def test_canary_refuses_civil_name() -> None:
    screen = screen_from_canary_page(
        {
            "@type": "ZTE.CanaryPage",
            "given_name": "Ada",
            "recorded": [{"contest": "Mayor", "option": "Ada Lovelace", "state": "mark"}],
        }
    )
    assert screen == {"error": "pii_leak", "field": "given_name"}


def test_canary_needs_record() -> None:
    screen = screen_from_canary_page({"@type": "ZTE.CanaryPage"})
    assert screen == {"error": "missing_record"}
