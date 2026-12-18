"""Spawn Go/Rust CQRS HTTP binaries that print READY host:port."""

from __future__ import annotations

import shutil
import socket
import subprocess
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def have_cxx() -> bool:
    return shutil.which("clang++") is not None or shutil.which("g++") is not None


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def need_bin(path: Path, build: Path, tool: str) -> Path:
    if path.is_file():
        return path
    if not shutil.which(tool):
        pytest.skip(f"{tool} toolchain missing")
    subprocess.run(["/bin/sh", str(build)], check=True, cwd=ROOT)
    assert path.is_file()
    return path


def spawn(binary: Path):
    port = free_port()
    proc = subprocess.Popen(
        [str(binary), "-listen", f"127.0.0.1:{port}"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    ready = False
    deadline = time.time() + 12
    while time.time() < deadline:
        line = proc.stdout.readline() if proc.stdout else ""
        if line.startswith("READY"):
            ready = True
            break
        if proc.poll() is not None:
            err = proc.stderr.read() if proc.stderr else ""
            pytest.fail(f"{binary.name} exited: {err}")
    if not ready:
        proc.kill()
        pytest.fail(f"{binary.name} never printed READY")
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
