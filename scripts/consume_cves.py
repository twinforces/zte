#!/usr/bin/env python3
"""Inventory ZTE lockfiles, join cve-terminator, fail on unexpected hits.

Known-deferred ids live in docs/security/consume-allow.txt.
Does not patch. Does not grow the mill (`run`).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
import shutil
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOW = ROOT / "docs" / "security" / "consume-allow.txt"
GO_MODULES = [
    ROOT / "infra" / "fabric" / "native" / "chaincode" / "zte-ledger",
    ROOT / "services" / "ssl-platform" / "go",
    ROOT / "services" / "ledger-audit" / "go",
    ROOT / "services" / "load" / "go",
    ROOT / "services" / "audit" / "http-go",
    ROOT / "services" / "capture" / "http-go",
    ROOT / "services" / "registration" / "http-go",
    ROOT / "services" / "counting" / "http-go",
    ROOT / "services" / "observability" / "timer" / "go",
    ROOT / "services" / "counting" / "shuffle" / "go",
    ROOT / "services" / "counting" / "agree" / "go",
    ROOT / "services" / "counters" / "go",
]


@dataclass
class Finding:
    ident: str
    source: str
    detail: str = ""
    keys: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.keys.add(norm(self.ident))


def norm(raw: str) -> str:
    return raw.strip().casefold()


def load_allowlist(path: Path) -> set[str]:
    out: set[str] = set()
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.add(norm(line.split()[0]))
    return out


def run_cmd(argv: list[str], *, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(argv, cwd=cwd, text=True, capture_output=True, check=False)


def pip_audit_findings() -> list[Finding]:
    req = ROOT / "requirements.txt"
    r = run_cmd([sys.executable, "-m", "pip_audit", "-r", str(req), "--format", "json"])
    if not r.stdout.strip():
        return []
    data = json.loads(r.stdout)
    hits: list[Finding] = []
    for dep in data.get("dependencies") or []:
        for v in dep.get("vulns") or []:
            ident = v.get("id") or ""
            f = Finding(ident, "pip-audit", f"{dep.get('name')} {dep.get('version')}")
            for a in v.get("aliases") or []:
                f.keys.add(norm(str(a)))
            hits.append(f)
    return hits


def npm_audit_findings() -> list[Finding]:
    web = ROOT / "clients" / "web"
    if not (web / "package-lock.json").is_file():
        return []
    r = run_cmd(["npm", "audit", "--json"], cwd=web)
    if not r.stdout.strip():
        return []
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        return []
    hits: list[Finding] = []
    vulns = data.get("vulnerabilities") or {}
    for name, body in vulns.items():
        via = body.get("via") or []
        if not isinstance(via, list):
            continue
        for item in via:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "")
            ident = str(item.get("source") or item.get("title") or url or "")
            if "GHSA-" in url:
                ident = "GHSA-" + url.rsplit("GHSA-", 1)[-1]
            title = str(item.get("title") or ident)
            hits.append(Finding(ident, "npm-audit", f"{name} {title}"))
    return hits


def govulncheck_findings() -> list[Finding]:
    """Text format only. `-json` streams every OSV row for imported modules, not version hits."""
    import re

    hits: list[Finding] = []
    seen: set[tuple[str, str]] = set()
    bin_path = shutil.which("govulncheck")
    if not bin_path:
        home_go = Path.home() / "go" / "bin" / "govulncheck"
        if home_go.is_file():
            bin_path = str(home_go)
    if not bin_path:
        hits.append(Finding("MISSING-GOVULNCHECK", "govulncheck", "govulncheck not on PATH"))
        return hits
    for mod in GO_MODULES:
        if not (mod / "go.mod").is_file():
            continue
        r = run_cmd([bin_path, "-format", "text", "./..."], cwd=mod)
        ids = re.findall(r"https://pkg.go.dev/vuln/(GO-\d{4}-\d+)", r.stdout)
        for ident in ids:
            key = (mod.name, ident)
            if key in seen:
                continue
            seen.add(key)
            hits.append(Finding(ident, f"govulncheck:{mod.name}", ""))
    return hits


def cargo_lock_packages(lock: Path) -> list[tuple[str, str]]:
    pkgs: list[tuple[str, str]] = []
    name = ver = None
    in_pkg = False
    for line in lock.read_text(encoding="utf-8").splitlines():
        if line == "[[package]]":
            if name and ver:
                pkgs.append((name, ver))
            name = ver = None
            in_pkg = True
            continue
        if not in_pkg:
            continue
        if line.startswith("name = "):
            name = line.split("=", 1)[1].strip().strip('"')
        elif line.startswith("version = ") and name:
            ver = line.split("=", 1)[1].strip().strip('"')
    if name and ver:
        pkgs.append((name, ver))
    return pkgs


def osv_crate_findings() -> list[Finding]:
    queries = []
    seen: set[tuple[str, str]] = set()
    for lock in ROOT.rglob("Cargo.lock"):
        if "target" in lock.parts:
            continue
        for name, ver in cargo_lock_packages(lock):
            key = (name, ver)
            if key in seen:
                continue
            seen.add(key)
            queries.append({"package": {"name": name, "ecosystem": "crates.io"}, "version": ver})
    hits: list[Finding] = []
    for i in range(0, len(queries), 40):
        chunk = queries[i : i + 40]
        body = json.dumps({"queries": chunk}).encode()
        req = urllib.request.Request(
            "https://api.osv.dev/v1/querybatch",
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "zte-consume/0.1"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode())
        for q, res in zip(chunk, data.get("results") or []):
            pkg = q["package"]["name"]
            ver = q["version"]
            for v in res.get("vulns") or []:
                ident = v.get("id") or ""
                f = Finding(ident, "osv-crates", f"{pkg} {ver}")
                for a in v.get("aliases") or []:
                    f.keys.add(norm(str(a)))
                hits.append(f)
    return hits


def join_ids(ids: list[str], *, mill: Path, index: Path) -> list[dict]:
    if not ids:
        return []
    env = os.environ.copy()
    env["PYTHONPATH"] = str(mill) + os.pathsep + env.get("PYTHONPATH", "")
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "cve_terminator",
            "join",
            "--json",
            "--osv",
            "--index",
            str(index),
            "--ids",
            ",".join(ids),
        ],
        cwd=mill,
        text=True,
        capture_output=True,
        check=False,
        env=env,
    )
    if not r.stdout.strip():
        print(r.stderr, file=sys.stderr)
        return []
    return json.loads(r.stdout)


def attach_join(findings: list[Finding], rows: list[dict]) -> None:
    by_q = {norm(row.get("query") or ""): row for row in rows}
    for f in findings:
        row = by_q.get(norm(f.ident))
        if not row:
            continue
        for a in row.get("aliases_tried") or []:
            f.keys.add(norm(str(a)))
        for hit in row.get("hits") or []:
            f.keys.add(norm(str(hit.get("cve") or "")))
            for a in hit.get("aliases") or []:
                f.keys.add(norm(str(a)))
            f.detail = (f.detail + " " + json.dumps(hit.get("prompts") or {})).strip()


def unexpected(findings: list[Finding], allow: set[str]) -> list[Finding]:
    bad: list[Finding] = []
    for f in findings:
        if f.keys & allow:
            continue
        bad.append(f)
    return bad


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Scan ZTE lockfiles and join cve-terminator prompts")
    p.add_argument("--mill", default="", help="cve-terminator checkout (package root)")
    p.add_argument("--index", default="", help="prompts/index.json")
    p.add_argument("--allow", default=str(ALLOW))
    p.add_argument("--skip-scan", action="store_true", help="unit tests: do not shell out")
    args = p.parse_args(argv)
    allow = load_allowlist(Path(args.allow))
    findings = (
        []
        if args.skip_scan
        else pip_audit_findings()
        + npm_audit_findings()
        + govulncheck_findings()
        + osv_crate_findings()
    )
    mill = Path(args.mill) if args.mill else None
    index = Path(args.index) if args.index else None
    if mill and index and findings:
        ids = []
        seen: set[str] = set()
        for f in findings:
            k = norm(f.ident)
            if k in seen or not f.ident:
                continue
            seen.add(k)
            ids.append(f.ident)
        attach_join(findings, join_ids(ids, mill=mill, index=index))
    bad = unexpected(findings, allow)
    print(f"findings {len(findings)} allow {len(allow)} unexpected {len(bad)}")
    for f in findings:
        tag = "ALLOW" if f.keys & allow else "NEW"
        print(f"{tag} {f.source} {f.ident} {f.detail}".strip())
    if bad:
        print("unexpected consume hits (add to consume-allow.txt only with a reason)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
