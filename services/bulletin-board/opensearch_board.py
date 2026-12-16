"""OpenSearch HTTP for BulletinBoardDriver. JSON only; not the CQRS wire."""

from __future__ import annotations

import json
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from board import DOC_IDS, bulletin_doc_id


class OpenSearchBulletinBoard:
    def __init__(
        self,
        base_url: str,
        *,
        index: str = "zte-bulletin",
        opener: Callable | None = None,
        timeout: float = 10.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.index = index
        self._open = opener or urlopen
        self.timeout = timeout
        self._ready = False

    def _url(self, path: str) -> str:
        if not path.startswith("/"):
            path = "/" + path
        return self.base_url + path

    def _request(self, method: str, path: str, body: dict | None = None) -> dict | None:
        data = None if body is None else json.dumps(body).encode()
        req = Request(
            self._url(path),
            data=data,
            method=method,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
        )
        try:
            with self._open(req, timeout=self.timeout) as resp:
                raw = resp.read()
        except HTTPError as e:
            raw = e.read()
            if e.code == 404:
                return None
            raise RuntimeError(f"OpenSearch {method} {path} failed: {e.code} {raw[:200]!r}") from e
        except URLError as e:
            raise RuntimeError(f"OpenSearch {method} {path} failed: {e}") from e
        if not raw:
            return {}
        return json.loads(raw.decode())

    def ensure_index(self) -> None:
        if self._ready:
            return
        existing = self._request("GET", f"/{self.index}")
        if existing is None:
            self._request(
                "PUT",
                f"/{self.index}",
                {
                    "mappings": {
                        "properties": {
                            "@type": {"type": "keyword"},
                            "as_of": {"type": "date"},
                            "active_count": {"type": "integer"},
                            "removed_count": {"type": "integer"},
                            "rows": {"type": "object", "enabled": True},
                        }
                    }
                },
            )
        self._ready = True

    def publish(self, doc: dict) -> None:
        t = doc.get("@type")
        keyed = bulletin_doc_id(doc)
        base = DOC_IDS.get(t or "")
        if not base:
            raise ValueError(f"not a public bulletin type: {t}")
        self.ensure_index()
        self._request("PUT", f"/{self.index}/_doc/{keyed}", doc)
        if keyed != base:
            self._request("PUT", f"/{self.index}/_doc/{base}", doc)

    def latest(self, type_name: str) -> dict | None:
        doc_id = DOC_IDS.get(type_name)
        if not doc_id:
            return None
        self.ensure_index()
        hit = self._request("GET", f"/{self.index}/_doc/{doc_id}")
        if not hit or not hit.get("found"):
            return None
        src = hit.get("_source")
        return dict(src) if isinstance(src, dict) else None
