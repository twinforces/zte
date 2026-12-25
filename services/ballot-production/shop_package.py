"""Shop interchange for a published Ballot Definition.

ClearCount BDF is a vendor file. ZTE's analog is JSON of the frozen
BallotBook plus hashes. YAML forest stays the authoring dump. CQRS stays JSON.
"""

from __future__ import annotations

import hashlib
import json


def canonical_book_json(book: dict) -> str:
    return json.dumps(book, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def json_sha256(book: dict) -> str:
    return hashlib.sha256(canonical_book_json(book).encode("utf-8")).hexdigest()


def shop_package(published: dict) -> dict:
    book = published.get("book") or {}
    return {
        "@type": "ZTE.BallotDefinitionShopPackage",
        "definition_id": published.get("id"),
        "precinct_id": published.get("precinct_id"),
        "ballot_style_id": published.get("ballot_style_id"),
        "page_count": published.get("page_count"),
        "yaml_sha256": published.get("yaml_sha256"),
        "json_sha256": json_sha256(book),
        "book": book,
        "note": "Shop interchange is this JSON. YAML forest is authoring. Not vendor BDF.",
    }
