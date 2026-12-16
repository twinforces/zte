"""Pretty flow-style YAML for on-disk Ballot Definition export.

CQRS HTTP stays compact JSON. This is the forest on disk: local !ZTE.* tags,
2-space indent, wrap at 100. Aliases are identity when a later writer emits them.
Ingest still refuses language-runtime tags.
"""

from __future__ import annotations

import json
from typing import Any

WRAP = 100


class Tagged(dict):
    """Mapping that dumps as !ZTE.* with the @type field stripped into the tag."""

    def __init__(self, tag: str, value: dict):
        super().__init__(value)
        self.tag = tag


def tag_zte(obj: Any) -> Any:
    """Turn @type maps into Tagged nodes so dump emits !ZTE.*."""
    if isinstance(obj, dict):
        inner = {k: tag_zte(v) for k, v in obj.items() if k != "@type"}
        if "@type" in obj:
            return Tagged(str(obj["@type"]), inner)
        return inner
    if isinstance(obj, list):
        return [tag_zte(x) for x in obj]
    return obj


def _scalar(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    text = str(value)
    needs_quote = (
        text == ""
        or text.strip() != text
        or text in {"true", "false", "null", "True", "False", "None"}
        or any(ch in text for ch in ":#{}[],&*!|>%@`'\n\t")
        or text[:1] in "-?"
    )
    if needs_quote:
        return json.dumps(text, ensure_ascii=False)
    return text


def _budget(indent: int) -> int:
    return max(20, WRAP - indent * 2)


def _emit(value: Any, indent: int) -> str:
    if isinstance(value, Tagged):
        return _emit_map(dict(value), indent, tag=value.tag)
    if isinstance(value, dict):
        return _emit_map(value, indent, tag=None)
    if isinstance(value, list):
        return _emit_seq(value, indent)
    return _scalar(value)


def _inline_item(value: Any) -> str | None:
    """One-line form if the node is small enough to sit in a parent line."""
    if isinstance(value, Tagged):
        inner = _inline_map(dict(value), tag=value.tag)
        return inner
    if isinstance(value, dict):
        return _inline_map(value, tag=None)
    if isinstance(value, list):
        return _inline_seq(value)
    return _scalar(value)


def _inline_map(data: dict, tag: str | None) -> str | None:
    parts = []
    for key, val in data.items():
        item = _inline_item(val)
        if item is None:
            return None
        parts.append(f"{key}: {item}")
    body = ", ".join(parts)
    head = f"!{tag} " if tag else ""
    return f"{head}{{{body}}}"


def _inline_seq(data: list) -> str | None:
    parts = []
    for val in data:
        item = _inline_item(val)
        if item is None:
            return None
        parts.append(item)
    return "[" + ", ".join(parts) + "]"


def _emit_map(data: dict, indent: int, tag: str | None) -> str:
    inline = _inline_map(data, tag)
    if inline is not None and len(inline) <= _budget(indent):
        return inline
    head = f"!{tag} {{" if tag else "{"
    lines = [head]
    inner = indent + 1
    pad = "  " * inner
    items = list(data.items())
    for i, (key, val) in enumerate(items):
        comma = "," if i < len(items) - 1 else ""
        child = _emit(val, inner)
        if "\n" in child:
            lines.append(f"{pad}{key}: {child}{comma}")
        else:
            line = f"{pad}{key}: {child}{comma}"
            if len(line) <= WRAP:
                lines.append(line)
            else:
                lines.append(f"{pad}{key}:")
                nested = _emit(val, inner + 1)
                lines.append("  " * (inner + 1) + nested + comma)
    lines.append("  " * indent + "}")
    return "\n".join(lines)


def _emit_seq(data: list, indent: int) -> str:
    inline = _inline_seq(data)
    if inline is not None and len(inline) <= _budget(indent):
        return inline
    lines = ["["]
    inner = indent + 1
    pad = "  " * inner
    for i, val in enumerate(data):
        comma = "," if i < len(data) - 1 else ""
        child = _emit(val, inner)
        if "\n" in child:
            first, *rest = child.split("\n")
            lines.append(f"{pad}{first}")
            for row in rest:
                lines.append(row)
            if comma:
                lines[-1] = lines[-1] + comma
        else:
            lines.append(f"{pad}{child}{comma}")
    lines.append("  " * indent + "]")
    return "\n".join(lines)


def dump_flow(obj: Any) -> str:
    """One document, pretty flow, wrap 100. Not a REST body."""
    return _emit(tag_zte(obj), 0) + "\n"


def dump_forest(docs: list[Any]) -> str:
    """Multi-document YAML (--- between roots)."""
    parts = [dump_flow(doc).rstrip() for doc in docs]
    return "".join("---\n" + p + "\n" for p in parts)
