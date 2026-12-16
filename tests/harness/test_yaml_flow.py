"""On-disk YAML is pretty flow with !ZTE tags. Not a REST body."""

from __future__ import annotations

import yaml

from yaml_flow import WRAP, dump_flow, dump_forest


def _load_zte_forest(text: str) -> list:
    class Loader(yaml.SafeLoader):
        pass

    def ctor(loader, suffix, node):
        if isinstance(node, yaml.MappingNode):
            data = loader.construct_mapping(node, deep=True)
            data["@type"] = suffix
            return data
        if isinstance(node, yaml.SequenceNode):
            return loader.construct_sequence(node, deep=True)
        return loader.construct_scalar(node)

    Loader.add_multi_constructor("!", ctor)
    return list(yaml.load_all(text, Loader=Loader))


def test_dump_forest_tags_and_wraps() -> None:
    book = {
        "@type": "ZTE.BallotBook",
        "ballot_style_id": "style-demo",
        "printed_code": "style-demo",
        "template": True,
        "page_count": 1,
        "faces": [
            {
                "@type": "ZTE.BallotFace",
                "ballot_style_id": "style-demo",
                "page": 1,
                "printed_code": "style-demo",
                "selection_regions": [],
            }
        ],
    }
    text = dump_forest([book])
    assert text.startswith("---\n")
    assert "!ZTE.BallotBook" in text
    assert "!ZTE.BallotFace" in text
    assert "!!python" not in text
    for line in text.splitlines():
        assert len(line) <= WRAP
    loaded = _load_zte_forest(text)
    assert loaded[0]["@type"] == "ZTE.BallotBook"
    assert loaded[0]["ballot_style_id"] == "style-demo"


def test_dump_flow_is_not_one_giant_line() -> None:
    obj = {"@type": "ZTE.BallotBook", "faces": [{"k": i} for i in range(20)]}
    text = dump_flow(obj)
    assert "\n" in text.rstrip()
