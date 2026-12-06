"""Strict entry-level lists for one place. Unsure roles are left out."""

from __future__ import annotations

import re
from datetime import datetime, timezone

from rwh.classify import (
    _headquarters,
    _names_non_uk,
    _names_uk,
    classify_level,
    uk_eligibility,
)
from rwh.countries import COUNTRIES, GULF
from rwh.credibility import AUDIENCE, curated_tier_ok

FOCUS = AUDIENCE

PLACES = [
    {"slug": "uk", "code": "gb", "phrase": "the UK", "tab": "UK"},
    {"slug": "nigeria", "code": "ng", "phrase": "Nigeria", "tab": "Nigeria"},
    {"slug": "uae", "code": "ae", "phrase": "the UAE", "tab": "UAE"},
    {"slug": "saudi-arabia", "code": "sa", "phrase": "Saudi Arabia", "tab": "Saudi Arabia"},
    {"slug": "qatar", "code": "qa", "phrase": "Qatar", "tab": "Qatar"},
    {"slug": "kuwait", "code": "kw", "phrase": "Kuwait", "tab": "Kuwait"},
]

_BLOCK = re.compile(
    r"\b(senior|sr\.?|director|vice president|\bvp\b|\bsvp\b|\bevp\b|principal|staff|manager|management)\b|\blead\b|\bhead of\b",
    re.I,
)
_LEAD_GEN = re.compile(r"\blead (?:gen|generation|qualification|qualifying)\b", re.I)
_MGMT_ACCOUNT = re.compile(r"\bmanagement account(?:ant|s|ing)?\b", re.I)
_STAFF_ACCOUNTANT = re.compile(r"\bstaff accountant\b", re.I)
_WORLD = re.compile(
    r"\b(worldwide|world wide|anywhere in the world|work from anywhere|all countries|anywhere)\b",
    re.I,
)


def asks_three_plus_years(text: str) -> bool:
    """True when the wording asks for three or more years. History phrases are ignored."""
    cleaned = re.sub(
        r"\b(?:for|past|last|over the (?:past|last)?)\s+\d{1,2}\s*\+?\s*years?\b",
        " ",
        text or "",
        flags=re.I,
    )
    checks = [
        r"\b(\d{1,2})\s*\+\s*years?\b",
        r"\b(\d{1,2})\s*(?:-|–|—|to)\s*\d{1,2}\s*\+?\s*years?\b",
        r"\b(?:at least|minimum(?: of)?|min\.?)\s*(\d{1,2})\s*\+?\s*years?\b",
        r"\b(\d{1,2})\s*\+?\s*years?(?:'s|’s)?\s+(?:of\s+)?(?:relevant\s+|professional\s+|work\s+)?experience\b",
    ]
    for pattern in checks:
        for match in re.finditer(pattern, cleaned, re.I):
            if int(match.group(1)) >= 3:
                return True
    return False


def strict_title_blocked(title: str) -> bool:
    text = _LEAD_GEN.sub(" ", title or "")
    text = _MGMT_ACCOUNT.sub(" ", text)
    text = _STAFF_ACCOUNTANT.sub(" ", text)
    return bool(_BLOCK.search(text))


def strict_entry(title: str, snippet: str = "", years_block: bool = False) -> bool:
    """Internship or graduate/trainee wording, with senior titles and 3+ years removed."""
    level, _origin = classify_level(title or "", snippet or "")
    if level not in {"internship", "entry"}:
        return False
    if strict_title_blocked(title):
        return False
    if years_block or asks_three_plus_years(f"{title or ''}\n{snippet or ''}"):
        return False
    return True


def _names_country(code: str, text: str) -> bool:
    country = next((item for item in COUNTRIES if item["code"] == code), None)
    if not country or not text:
        return False
    return any(re.search(pattern, text, re.I) for pattern in country["patterns"])


def place_bucket(code: str, title: str, location: str, snippet: str = "") -> str:
    """confirmed, check, or exclude.

    Confirmed roles name the place. Check is Europe/EMEA or a truly worldwide
    remote role, shown only behind the toggle. Anything else is excluded.
    """
    if code == "gb":
        label, open_from_uk = uk_eligibility(title, location, snippet)
        if not open_from_uk:
            return "exclude"
        return "confirmed" if label == "confirmed" else "check"
    hq = _headquarters(snippet)
    if _names_country(code, location) or _names_country(code, title) or _names_country(code, hq):
        return "confirmed"
    restricted = f"{title or ''} {hq}"
    names_target = _names_country(code, restricted)
    other_place = (_names_non_uk(restricted) or _names_uk(restricted)) and not names_target
    loc = location or ""
    if other_place or _names_non_uk(loc) or _names_uk(loc):
        # A listed country that is not the target is not "anywhere".
        if not _WORLD.search(loc):
            return "exclude"
        if other_place or _names_non_uk(loc) or _names_uk(loc):
            return "exclude"
    worldwide = bool(_WORLD.search(loc)) and not _names_non_uk(loc) and not _names_uk(loc)
    if worldwide and not other_place:
        return "check"
    if code == "ng" and re.search(r"\bafrica\b", loc, re.I) and not other_place and not _names_non_uk(loc):
        return "check"
    if code in GULF and re.search(r"\b(middle east|gcc|\bgulf\b|mena)\b", loc, re.I) and not other_place:
        return "check"
    return "exclude"


def curated_bucket(code: str, job: dict) -> str:
    title = job.get("title") or ""
    snippet = job.get("snippet") or ""
    if not curated_tier_ok(job):
        return "exclude"
    if not strict_entry(title, snippet, bool(job.get("yearsBlock"))):
        return "exclude"
    if (job.get("category") or "other") not in FOCUS:
        return "exclude"
    return place_bucket(code, title, job.get("location") or "", snippet)


def split_curated(code: str, jobs: list[dict]) -> tuple[list[dict], list[dict]]:
    confirmed = []
    check = []
    for job in jobs:
        bucket = curated_bucket(code, job)
        if bucket == "confirmed":
            confirmed.append(job)
        elif bucket == "check":
            check.append(job)
    return confirmed, check


def headline(count: int, phrase: str, updated_at: str) -> str:
    role = "role" if count == 1 else "roles"
    when = _updated_phrase(updated_at)
    return f"{count} entry-level {role} you can do from {phrase}, {when}"


def _updated_phrase(updated_at: str) -> str:
    try:
        then = datetime.strptime(updated_at or "", "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return "updated recently"
    now = datetime.now(timezone.utc)
    if then.date() == now.date():
        return "updated today"
    return f"updated {then.day} {then.strftime('%b %Y')}"
