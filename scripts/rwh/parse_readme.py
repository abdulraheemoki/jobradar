"""Parse the awesome-remote-job README into sections and entries."""

from __future__ import annotations

import re
from typing import Optional

LINK_RE = re.compile(r"\[([^\]]+)\]\(\s*([^)\s]+)(?:\s+\"[^\"]*\")?\s*\)")
FOOTNOTE_NAMES = {"here", "this", "link", "source", "more", "read more"}
ENTRY_START = re.compile(r"^\s*(?:\d+\.\s+|[-*]\s+)")
HEADING_SKIP = {"languages", "table of contents", "license"}

SECTION_IDS = {
    "articles & posts": "articles-posts",
    "videos": "videos",
    "books": "books",
    "humor": "humor",
    "humour": "humor",
    "job boards": "job-boards",
    "job boards aggregators": "job-boards-aggregators",
    "housing": "housing",
    "relocation incentives": "relocation-incentives",
    "interviewing": "interviewing",
    "events": "events",
    "newsletters": "newsletters",
    "podcasts": "podcasts",
    'companies with "remote dna"': "companies",
    "q&a": "qa",
    "communities": "communities",
    "conferences": "conferences",
    "tools": "tools",
    "law & finance": "law-finance",
    "others": "others",
}

DISPLAY_TITLES = {
    "humor": "Humour",
    "companies": "Companies",
    "qa": "Q&A",
    "articles-posts": "Articles & posts",
    "job-boards": "Job boards",
    "job-boards-aggregators": "Job board aggregators",
    "relocation-incentives": "Relocation incentives",
    "law-finance": "Law & finance",
}


def parse_readme(markdown: str) -> list[dict]:
    sections: list[dict] = []
    current: Optional[dict] = None
    group: Optional[dict] = None

    lines = markdown.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("## "):
            title = _clean_heading(line[3:])
            if title.lower() in HEADING_SKIP:
                current = None
                group = None
                index += 1
                continue
            current = _new_section(title)
            sections.append(current)
            group = None
            index += 1
            continue
        if line.startswith("#### ") and current is not None:
            group = {
                "id": _slug(line[5:]),
                "title": _clean_heading(line[5:]),
                "entries": [],
            }
            current["groups"].append(group)
            index += 1
            continue
        if current is not None and ENTRY_START.match(line):
            extras: list[str] = []
            while index + 1 < len(lines):
                nxt = lines[index + 1]
                if not nxt.startswith("     ") and not nxt.startswith("\t"):
                    break
                if ENTRY_START.match(nxt.strip()) or nxt.strip().startswith("- "):
                    break
                index += 1
                extras.append(nxt.strip())
            for entry in _parse_entry_line(line):
                if extras:
                    extra = clean_text(" ".join(extras))
                    if extra:
                        entry["description"] = clean_text(
                            f"{entry['description']} {extra}".strip()
                        )
                _add_entry(current, group, entry)
            index += 1
            continue
        index += 1

    for section in sections:
        section["entryCount"] = _count(section)
    return sections


def _new_section(title: str) -> dict:
    key = title.lower().replace("“", '"').replace("”", '"')
    sid = SECTION_IDS.get(key) or _slug(title)
    return {
        "id": sid,
        "title": DISPLAY_TITLES.get(sid, title),
        "sourceTitle": title,
        "groups": [],
        "entries": [],
        "entryCount": 0,
    }


def _add_entry(section: dict, group: Optional[dict], entry: dict) -> None:
    target = group["entries"] if group is not None else section["entries"]
    if any(existing["url"] == entry["url"] for existing in target):
        return
    target.append(entry)


def _parse_entry_line(line: str) -> list[dict]:
    body = ENTRY_START.sub("", line, count=1).strip()
    matches = list(LINK_RE.finditer(body))
    if not matches:
        return []
    prefix = clean_text(body[: matches[0].start()])
    peer = len(matches) > 1 and all(
        _peer_gap(body[matches[index].end() : matches[index + 1].start()])
        for index in range(len(matches) - 1)
    )
    if not peer:
        match = matches[0]
        url = clean_url(match.group(2))
        name = clean_text(match.group(1))
        if not url or not name:
            return []
        tail = LINK_RE.sub(lambda found: f"{found.group(1)} ({found.group(2)})", body[match.end() :])
        display = f"{prefix} {name}".strip() if prefix else name
        return [
            {
                "name": display,
                "url": url,
                "description": clean_text(tail),
                "linkStatus": "unknown",
            }
        ]
    entries = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        name = clean_text(match.group(1))
        url = clean_url(match.group(2))
        if not url or not name:
            continue
        tail = clean_text(body[match.end() : end])
        if entries and name.lower() in FOOTNOTE_NAMES:
            note = f"{name}: {url}"
            entries[-1]["description"] = clean_text(f"{entries[-1]['description']} {note} {tail}")
            continue
        display = f"{prefix} {name}".strip() if prefix else name
        entries.append(
            {
                "name": display,
                "url": url,
                "description": tail,
                "linkStatus": "unknown",
            }
        )
    return entries


def _peer_gap(text: str) -> bool:
    compact = text.strip()
    return bool(re.fullmatch(r"[/|·•,\s]+", compact))


def clean_url(url: str) -> str:
    url = url.strip().strip("<>")
    url = url.replace("\\", "")
    url = re.sub(r"^https//", "https://", url, flags=re.I)
    url = re.sub(r"^http//", "http://", url, flags=re.I)
    if url.startswith("www."):
        url = "https://" + url
    if not re.match(r"^https?://", url, flags=re.I):
        return ""
    return url


def clean_text(value: str) -> str:
    value = value.replace("`", "")
    value = re.sub(r"\*+", "", value)
    value = value.replace("\\", "")
    value = re.sub(r"\s+", " ", value)
    return value.strip(" \t-–—:|/")


def _clean_heading(value: str) -> str:
    value = value.replace("\\&", "&")
    value = re.sub(r"\s+#+\s*$", "", value)
    return clean_text(value)


def _slug(value: str) -> str:
    value = value.lower().replace("&", " and ")
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "section"


def _count(section: dict) -> int:
    total = len(section["entries"])
    for group in section["groups"]:
        total += len(group["entries"])
    return total


def iter_entries(section: dict):
    for entry in section["entries"]:
        yield entry
    for group in section["groups"]:
        for entry in group["entries"]:
            yield entry


def all_entries(sections: list[dict]):
    for section in sections:
        yield from iter_entries(section)
