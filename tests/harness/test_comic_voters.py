"""Comic catalog lines become First Hero|Villain Last. Not legal names."""

from __future__ import annotations

from comic_voters import (
    MIDDLE_HERO,
    MIDDLE_VILLAIN,
    VILLAIN_NAMES,
    comic_person,
    comic_roll,
    vri_name,
)
from irs990_addresses import load_comic_addresses


def test_two_word_hero_and_villain() -> None:
    iron = comic_person("Iron Man")
    assert iron is not None
    assert iron["given_name"] == "Iron"
    assert iron["family_name"] == "Man"
    assert iron["middle_name"] == MIDDLE_HERO
    doom = comic_person("Doctor Doom")
    assert doom is not None
    assert doom["given_name"] == "Doctor"
    assert doom["family_name"] == "Doom"
    assert doom["middle_name"] == MIDDLE_VILLAIN
    assert "Doctor Doom" in VILLAIN_NAMES
    assert comic_person("Loki") is None


def test_roll_skips_one_word_and_keeps_alignment() -> None:
    people = comic_roll()
    assert all(p["middle_name"] in {MIDDLE_HERO, MIDDLE_VILLAIN} for p in people)
    villains = [p for p in people if p["middle_name"] == MIDDLE_VILLAIN]
    heroes = [p for p in people if p["middle_name"] == MIDDLE_HERO]
    assert len(people) >= 1000
    assert len(villains) >= 20
    assert len(heroes) > len(villains)
    name = vri_name(doom_person())
    assert name["MiddleName"] == [MIDDLE_VILLAIN]
    assert "Villain" in name["FullName"]
    addrs = load_comic_addresses()
    assert len(addrs) == len(people)
    assert {a["colocator_kind"] for a in addrs} >= {"ll", "po"}
    assert len({a.get("state") for a in addrs}) > 20


def doom_person() -> dict:
    person = comic_person("Doctor Doom")
    assert person is not None
    return person
