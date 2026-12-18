from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient

from app import create_app


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(":memory:"))


def pytest_terminal_summary(terminalreporter, exitstatus, config) -> None:
    if os.environ.get("ZTE_CI_REQUIRE_NATIVE") != "1":
        return
    needles = (
        "toolchain missing",
        "clang++ missing",
        "clang++/g++ missing",
        "clang++/g++ and cmake missing",
        "cargo not on PATH",
        "go not on PATH",
    )
    hits = []
    for rep in terminalreporter.stats.get("skipped", []):
        text = str(getattr(rep, "longrepr", ""))
        if any(n in text for n in needles):
            hits.append(text)
    if hits:
        terminalreporter.write_sep("=", "ZTE_CI_REQUIRE_NATIVE: toolchain skip is a fail")
        for h in hits:
            terminalreporter.write_line(h)
        pytest.exit("native CI must build C++/Go/Rust, not skip", returncode=1)
