"""Obvious fake roll names: First Hero|Villain Last from comic catalog lines.

Two or more whitespace-separated words. The middle token is the alignment,
not a civil middle name. One-word catalog lines stay clone labels, not voters.
"""

from __future__ import annotations

from pathlib import Path

from clone_names import CLONE_NAMES, NAMES_PATH

MIDDLE_HERO = "Hero"
MIDDLE_VILLAIN = "Villain"

VILLAINS_PATH = NAMES_PATH.with_name("villains.txt")


def load_villain_names(path: Path | None = None) -> frozenset[str]:
    p = path or VILLAINS_PATH
    names = []
    for line in p.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            names.append(s)
    return frozenset(names)


VILLAIN_NAMES = load_villain_names()


def is_villain(catalog_name: str) -> bool:
    return catalog_name in VILLAIN_NAMES


def comic_person(catalog_name: str) -> dict | None:
    """Split a catalog line into given / Hero|Villain / family. Skip 1-word."""
    parts = [p for p in catalog_name.split() if p]
    if len(parts) < 2:
        return None
    middle = MIDDLE_VILLAIN if is_villain(catalog_name) else MIDDLE_HERO
    return {
        "catalog_name": catalog_name,
        "given_name": parts[0],
        "middle_name": middle,
        "family_name": parts[-1],
        "alignment": middle.lower(),
    }


def comic_roll(names: tuple[str, ...] | None = None) -> list[dict]:
    people = []
    for n in names if names is not None else CLONE_NAMES:
        person = comic_person(n)
        if person:
            people.append(person)
    return people


def vri_name(person: dict) -> dict:
    return {
        "@type": "VRI.Name",
        "FirstName": person["given_name"],
        "MiddleName": [person["middle_name"]],
        "LastName": person["family_name"],
        "FullName": f"{person['given_name']} {person['middle_name']} {person['family_name']}",
    }
