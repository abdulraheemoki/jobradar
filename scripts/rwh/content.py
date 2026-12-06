"""RSS/Atom discovery for articles, newsletters, podcasts, and videos."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

from rwh.classify import to_iso
from rwh.http_client import PoliteClient, as_text

CONTENT_SECTIONS = {"articles-posts", "newsletters", "podcasts", "videos"}
ATOM = "http://www.w3.org/2005/Atom"


def discover_feeds(client: PoliteClient, sections: list[dict], cache: dict) -> dict:
    """Fill cache and return {section_id: [feed, ...]}."""
    from concurrent.futures import ThreadPoolExecutor

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    grouped: dict[str, list] = {key: [] for key in CONTENT_SECTIONS}
    tasks = []
    for section in sections:
        if section["id"] not in CONTENT_SECTIONS:
            continue
        entries = list(section["entries"])
        for group in section["groups"]:
            entries.extend(group["entries"])
        for entry in entries:
            tasks.append((section["id"], entry))

    def work(task):
        section_id, entry = task
        url = entry["url"]
        try:
            cached = cache.get(url)
            if cached and not _older_than(cached.get("checkedAt"), 30):
                feed_url = cached.get("feed")
                fresh = False
            else:
                feed_url = _discover_one(client, url)
                fresh = True
            items = _load_feed(client, feed_url) if feed_url else []
            return section_id, entry, feed_url, items, fresh
        except Exception:
            return section_id, entry, None, [], True

    with ThreadPoolExecutor(max_workers=6) as pool:
        for section_id, entry, feed_url, items, fresh in pool.map(work, tasks):
            if fresh:
                cache[entry["url"]] = {"feed": feed_url, "checkedAt": now}
            if not feed_url or not items:
                continue
            grouped[section_id].append(
                {
                    "sourceName": entry["name"],
                    "sourceUrl": entry["url"],
                    "feedUrl": feed_url,
                    "items": items[:6],
                }
            )
    return grouped


def _discover_one(client: PoliteClient, url: str) -> str | None:
    status, headers, body, final = client.get(url, timeout=12, limit=160_000, accept="text/html, application/xhtml+xml, application/rss+xml, application/atom+xml, */*")
    if not body:
        return None
    ctype = (headers.get("content-type") or "").lower()
    if status == 200 and _is_feed(ctype, body):
        return final or url
    html = as_text(body)
    found = _alternate(html, final or url)
    if found and _feed_ok(client, found):
        return found
    if status != 200:
        return None
    parsed = urlparse(final or url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    for path in ("/feed", "/feed/", "/rss", "/rss/", "/podcast/feed/", "/blog/feed/"):
        candidate = origin + path
        if candidate.rstrip("/") == (final or url).rstrip("/"):
            continue
        if _feed_ok(client, candidate):
            return candidate
    return None


def _feed_ok(client: PoliteClient, url: str) -> bool:
    status, headers, body, _final = client.get(
        url,
        timeout=12,
        limit=16_000,
        accept="application/rss+xml, application/atom+xml, application/xml, text/xml",
    )
    if status != 200 or not body:
        return False
    return _is_feed(headers.get("content-type") or "", body)


def _load_feed(client: PoliteClient, url: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        url,
        timeout=20,
        limit=4_000_000,
        accept="application/rss+xml, application/atom+xml, application/xml, text/xml",
    )
    if status != 200 or not body:
        return []
    try:
        return parse_feed(body)[:6]
    except ET.ParseError:
        salvaged = _salvage_rss(body)
        if not salvaged:
            return []
        try:
            return parse_feed(salvaged)[:6]
        except ET.ParseError:
            return []


def _salvage_rss(body: bytes) -> bytes | None:
    lower = body.lower()
    end = lower.rfind(b"</item>")
    if end == -1:
        return None
    return body[: end + len(b"</item>")] + b"</channel></rss>"


def parse_feed(body: bytes) -> list[dict]:
    root = ET.fromstring(body)
    items = []
    tag = root.tag.lower()
    if tag.endswith("feed"):
        for entry in root.findall(f"{{{ATOM}}}entry"):
            title = _atom_text(entry, "title")
            link = ""
            for element in entry.findall(f"{{{ATOM}}}link"):
                rel = element.attrib.get("rel", "alternate")
                href = element.attrib.get("href") or ""
                if href and rel in {"alternate", ""}:
                    link = href
                    break
            if not link:
                link = _atom_text(entry, "id")
            posted = _atom_text(entry, "updated") or _atom_text(entry, "published")
            if title and link:
                items.append({"title": " ".join(title.split()), "url": link.strip(), "postedAt": to_iso(posted)})
        return items
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip() or (item.findtext("guid") or "").strip()
        posted = (item.findtext("pubDate") or "").strip()
        if title and link:
            items.append({"title": " ".join(title.split()), "url": link, "postedAt": to_iso(posted)})
    return items


def _atom_text(entry, name: str) -> str:
    element = entry.find(f"{{{ATOM}}}{name}")
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def _alternate(html: str, base: str) -> str | None:
    for match in re.finditer(r"<link\b[^>]*>", html, re.I):
        tag = match.group(0)
        if not re.search(r"rel\s*=\s*['\"][^'\"]*alternate", tag, re.I):
            continue
        if not re.search(r"rss|atom|xml", tag, re.I):
            continue
        href = re.search(r"href\s*=\s*['\"]([^'\"]+)['\"]", tag, re.I)
        if href:
            return urljoin(base, href.group(1).strip())
    return None


def _is_feed(content_type: str, body: bytes) -> bool:
    ctype = content_type.lower()
    if "rss" in ctype or "atom" in ctype or "xml" in ctype:
        return True
    sample = body.lstrip()[:80].lower()
    return sample.startswith(b"<?xml") or sample.startswith(b"<rss") or sample.startswith(b"<feed")


def _older_than(stamp: str | None, days: int) -> bool:
    if not stamp:
        return True
    try:
        then = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    return (datetime.now(timezone.utc) - then).total_seconds() > days * 86400
