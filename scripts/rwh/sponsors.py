"""UK licensed-sponsor register. Open Government Licence, refreshed weekly."""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

from rwh.http_client import PoliteClient, as_text

PUBLICATION = "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers"
MAX_AGE = timedelta(days=7)


def load_sponsor_names(client: PoliteClient, cache_path: Path) -> tuple[set[str], str | None]:
    cached = _read_cache(cache_path)
    if cached and not _stale(cached.get("fetchedAt")):
        return set(cached.get("names") or []), None
    try:
        names = _download(client)
    except Exception as err:
        if cached:
            return set(cached.get("names") or []), f"Using the saved register: {err}"
        return set(), str(err)
    payload = {
        "fetchedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": PUBLICATION,
        "licence": "Open Government Licence",
        "names": sorted(names),
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return names, None


def _download(client: PoliteClient) -> set[str]:
    status, _headers, body, _final = client.get(PUBLICATION, timeout=40, limit=2_000_000, accept="text/html")
    if status != 200:
        raise RuntimeError(f"sponsor page HTTP {status}")
    html = as_text(body)
    match = re.search(r"https://assets\.publishing\.service\.gov\.uk/[^\"']+Worker[^\"']+\.csv", html)
    if not match:
        raise RuntimeError("could not find the Worker sponsor CSV on gov.uk")
    status, _headers, csv_body, _final = client.get(match.group(0), timeout=90, limit=20_000_000, accept="text/csv")
    if status != 200 or not csv_body:
        raise RuntimeError(f"sponsor CSV HTTP {status}")
    text = csv_body.decode("utf-8", "replace")
    names = set()
    for row in csv.DictReader(io.StringIO(text)):
        organisation = (row.get("Organisation Name") or row.get("Organisation name") or "").strip()
        key = _norm(organisation)
        if len(key) >= 6:
            names.add(key)
    if len(names) < 1000:
        raise RuntimeError(f"sponsor CSV looked too small ({len(names)} names)")
    return names


# A single-word brand may match "Brand Bank" / "Brand Payments" and nothing else.
_LEGAL_TAIL = ("bank", "payments", "technologies", "services", "airways", "university")


def mark_uk_sponsors(jobs: list[dict], names: set[str]) -> int:
    if not names:
        return 0
    matched = 0
    for job in jobs:
        key = _norm(job.get("company") or "")
        sponsor = _matches(key, names)
        job["ukSponsor"] = sponsor
        if sponsor:
            matched += 1
    return matched


def _matches(company: str, names: set[str]) -> bool:
    """Exact name, or a single-word brand plus one legal-tail word. No substring guesses."""
    if len(company) < 4:
        return False
    if company in names:
        return True
    # Four-letter names such as Wise stay exact-only. Five letters may take one legal tail.
    if " " in company or len(company) < 5:
        return False
    return any(f"{company} {tail}" in names for tail in _LEGAL_TAIL)


def _norm(value: str) -> str:
    text = (value or "").lower().replace("&", " and ")
    text = re.sub(r"\b(ltd|limited|plc|llc|inc|gmbh|uk|the|group|holdings|company|co)\b", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _read_cache(path: Path) -> dict | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _stale(stamp: str | None) -> bool:
    if not stamp:
        return True
    try:
        then = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    return datetime.now(timezone.utc) - then > MAX_AGE
