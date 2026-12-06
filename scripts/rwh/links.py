"""Link health checks. 404 and 410 are down. Bot blocks stay unknown."""

from __future__ import annotations

from datetime import datetime, timezone

from rwh.http_client import PoliteClient


def check_links(client: PoliteClient, urls: list[str], cache: dict) -> dict:
    from concurrent.futures import ThreadPoolExecutor

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    pending = []
    for url in urls:
        cached = cache.get(url)
        if cached and not _stale(cached.get("checkedAt"), 10):
            continue
        pending.append(url)

    def work(url: str) -> tuple[str, str]:
        return url, _check_one(client, url)

    with ThreadPoolExecutor(max_workers=12) as pool:
        for url, status in pool.map(work, pending):
            cache[url] = {"status": status, "checkedAt": now}
    return cache


def _check_one(client: PoliteClient, url: str) -> str:
    status, _headers, _body, _final = client.get(url, timeout=12, limit=2048, method="HEAD", accept="*/*")
    if status in {405, 400, 403, 401, 429, 501} or status == 0:
        status, _headers, _body, _final = client.get(url, timeout=12, limit=4096, accept="text/html,*/*")
    return _label(status)


def _label(status: int) -> str:
    if 200 <= status < 400:
        return "ok"
    if status in {404, 410}:
        return "down"
    return "unknown"


def _stale(stamp: str | None, days: int) -> bool:
    if not stamp:
        return True
    try:
        then = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    return (datetime.now(timezone.utc) - then).total_seconds() > days * 86400
