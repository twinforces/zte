"""HTTP shim matching FabricLedgerDriver. peer CLI, not the Go SDK.

This is enrolled-writer plumbing (who/what/where). It is not the public jobs/paper story.
"""

from __future__ import annotations

import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FORBIDDEN = {
    "HardDelete",
    "hard_delete",
    "Purge",
    "purge",
    "Erase",
    "erase",
    "Delete",
    "delete",
}
PIN = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        sys_stderr = os.environ.get("ZTE_GATEWAY_QUIET")
        if sys_stderr:
            return
        super().log_message(fmt, *args)

    def _read(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode())

    def _send(self, code: int, body: dict) -> None:
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self) -> None:  # noqa: N802
        payload = self._read()
        if payload.get("fabric_version") != PIN:
            self._send(400, {"error": f"fabric_version must be {PIN}"})
            return
        fn = payload.get("function") or ""
        if fn in FORBIDDEN:
            self._send(400, {"error": "hard_delete_forbidden"})
            return
        args = payload.get("args") or []
        channel = payload.get("channel") or os.environ["ZTE_CHANNEL"]
        chaincode = payload.get("chaincode") or os.environ["ZTE_CHAINCODE"]
        ctor = json.dumps({"function": fn, "Args": args})
        if self.path.rstrip("/") == "/invoke":
            cmd = peer_cmd(
                "chaincode",
                "invoke",
                "-o",
                os.environ.get("ORDERER_ADDRESS", "127.0.0.1:7050"),
                "--tls",
                "--cafile",
                os.environ["ORDERER_CA"],
                "--peerAddresses",
                os.environ["CORE_PEER_ADDRESS"],
                "--tlsRootCertFiles",
                os.environ["CORE_PEER_TLS_ROOTCERT_FILE"],
                "-C",
                channel,
                "-n",
                chaincode,
                "-c",
                ctor,
                "--waitForEvent",
            )
            out = run(cmd)
            if out.returncode != 0:
                self._send(502, {"error": out.stderr.decode()[-2000:]})
                return
            self._send(200, {"tx_id": _tx_hint(out.stdout.decode(), args)})
            return
        if self.path.rstrip("/") == "/query":
            cmd = peer_cmd("chaincode", "query", "-C", channel, "-n", chaincode, "-c", ctor)
            out = run(cmd)
            if out.returncode != 0:
                self._send(502, {"error": out.stderr.decode()[-2000:]})
                return
            text = out.stdout.decode().strip()
            try:
                result = json.loads(text)
            except json.JSONDecodeError:
                result = text
            self._send(200, {"result": result})
            return
        self._send(404, {"error": "not_found"})


def peer_cmd(*rest: str) -> list[str]:
    peer = os.environ["ZTE_PEER_BIN"]
    return [peer, *rest]


def run(cmd: list[str]) -> subprocess.CompletedProcess[bytes]:
    env = os.environ.copy()
    return subprocess.run(cmd, env=env, capture_output=True)


def _tx_hint(stdout: str, args: list[str]) -> str:
    for line in stdout.splitlines():
        if "txid" in line.lower() or "tx_id" in line.lower():
            return line.strip()[-64:]
    if args:
        try:
            return json.loads(args[0]).get("id") or ""
        except json.JSONDecodeError:
            return ""
    return ""


def main() -> None:
    host = os.environ.get("ZTE_GATEWAY_HOST", "127.0.0.1")
    port = int(os.environ.get("ZTE_GATEWAY_PORT", "7474"))
    print(f"gateway {host}:{port}", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main()
