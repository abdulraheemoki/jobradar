"""Polite HTTP client: per-host gap, size cap, one retry on rate limits."""

from __future__ import annotations

import gzip
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from rwh import USER_AGENT


class PoliteClient:
    def __init__(self, gap: float = 0.35, user_agent: str = USER_AGENT):
        self.gap = gap
        self.user_agent = user_agent
        self._lock = threading.Lock()
        self._next: dict[str, float] = {}

    def _reserve(self, host: str) -> None:
        with self._lock:
            now = time.monotonic()
            nxt = self._next.get(host, now)
            wait = max(0.0, nxt - now)
            self._next[host] = max(now, nxt) + self.gap
        if wait:
            time.sleep(wait)

    def get(
        self,
        url: str,
        timeout: float = 20,
        limit: int = 2_000_000,
        accept: str = "*/*",
        method: str = "GET",
        extra_headers: dict | None = None,
    ) -> tuple[int, dict[str, str], bytes, str]:
        host = urllib.parse.urlparse(url).hostname or ""
        self._reserve(host)
        status, headers, body, final = self._once(url, timeout, limit, accept, method, extra_headers)
        if status in (429, 502, 503):
            retry = 2.0
            ra = headers.get("Retry-After") or headers.get("retry-after")
            if ra:
                try:
                    retry = min(20.0, float(ra))
                except ValueError:
                    retry = 2.0
            time.sleep(retry)
            status, headers, body, final = self._once(url, timeout, limit, accept, method, extra_headers)
        return status, headers, body, final

    def _once(
        self,
        url: str,
        timeout: float,
        limit: int,
        accept: str,
        method: str,
        extra_headers: dict | None = None,
    ) -> tuple[int, dict[str, str], bytes, str]:
        header_map = {
            "User-Agent": self.user_agent,
            "Accept": accept,
        }
        if extra_headers:
            header_map.update(extra_headers)
        req = urllib.request.Request(
            url,
            method=method,
            headers=header_map,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = _read_capped(resp, limit)
                headers = {k.lower(): v for k, v in resp.headers.items()}
                body = _maybe_gunzip(body, headers)
                return resp.status, headers, body, resp.geturl()
        except urllib.error.HTTPError as err:
            raw = b""
            if err.fp is not None:
                try:
                    raw = err.read(limit)
                except Exception:
                    raw = b""
            headers = {k.lower(): v for k, v in (err.headers.items() if err.headers else [])}
            raw = _maybe_gunzip(raw, headers)
            return err.code, headers, raw, url
        except Exception as err:
            return 0, {}, str(err).encode("utf-8", "replace"), url


def _read_capped(resp, limit: int) -> bytes:
    chunks = []
    total = 0
    while total < limit:
        chunk = resp.read(min(65536, limit - total))
        if not chunk:
            break
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks)


def _maybe_gunzip(data: bytes, headers: dict[str, str]) -> bytes:
    enc = (headers.get("content-encoding") or "").lower()
    if "gzip" in enc or data[:2] == b"\x1f\x8b":
        try:
            return gzip.decompress(data)
        except Exception:
            return data
    return data


def as_text(data: bytes) -> str:
    return data.decode("utf-8", "replace")
