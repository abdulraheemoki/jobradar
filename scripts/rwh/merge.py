"""Dedupe the same role posted on more than one board."""

from __future__ import annotations

import hashlib
import re

from rwh.credibility import best_tier, tier_for


def norm_key(value: str) -> str:
    text = (value or "").lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\b(inc|llc|ltd|gmbh|limited|corp|company|co|the|remote)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def dedupe(jobs: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = {}
    order: list[str] = []
    for job in jobs:
        company = norm_key(job.get("company") or "")
        title = norm_key(job.get("title") or "")
        if company and title:
            from rwh.countries import location_countries
            places = location_countries(job.get("location") or "")
            # The same title in two countries is two jobs. Two boards with no
            # named country still collapse together.
            suffix = ",".join(places)
            key = f"{company}|{title}|{suffix}" if suffix else f"{company}|{title}"
        else:
            key = job.get("applyUrl") or f"row-{len(order)}-{len(grouped)}"
        if key not in grouped:
            grouped[key] = []
            order.append(key)
        grouped[key].append(job)
    merged = [_merge(grouped[key], key) for key in order]
    merged.sort(key=lambda job: job.get("postedAt") or "", reverse=True)
    return merged


def _merge(group: list[dict], key: str) -> dict:
    def stamp(job: dict) -> str:
        return job.get("postedAt") or ""

    def rank(job: dict) -> tuple:
        score = {"official": 4, "employer": 3, "trusted": 2, "aggregator": 1}.get(tier_for(job), 0)
        return (score, job.get("postedAt") or "")

    primary = sorted(group, key=rank, reverse=True)[0]
    sources = []
    seen = set()
    for job in sorted(group, key=stamp, reverse=True):
        marker = (job.get("sourceId"), job.get("applyUrl"))
        if not job.get("applyUrl") or marker in seen:
            continue
        seen.add(marker)
        sources.append(
            {
                "id": job.get("sourceId"),
                "name": job.get("sourceName") or "Source",
                "url": job.get("applyUrl"),
                "provider": job.get("provider"),
            }
        )
    category = primary.get("category") or "other"
    if category == "other":
        for job in group:
            other = job.get("category")
            if other and other != "other":
                category = other
                break
    location = primary.get("location") or "Location not listed"
    regions = primary.get("regions") or ["Unspecified"]
    if regions == ["Unspecified"]:
        for job in group:
            if job.get("regions") and job["regions"] != ["Unspecified"]:
                location = job.get("location") or location
                regions = job["regions"]
                break
    posted = max((job.get("postedAt") or "" for job in group), default="") or None
    snippet = next((job.get("snippet") for job in group if job.get("snippet")), "")
    from rwh.classify import clean_salary

    salary = clean_salary(next((job.get("salary") for job in group if job.get("salary")), None))
    level = _pick_level(group)
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    countries = list(primary.get("countries") or [])
    if not countries:
        for job in group:
            if job.get("countries"):
                countries = list(job["countries"])
                break
    return {
        "id": f"j{digest}",
        "title": primary.get("title") or "Untitled role",
        "company": primary.get("company") or "Company not listed",
        "applyUrl": primary.get("applyUrl"),
        "postedAt": posted,
        "location": location,
        "regions": regions,
        "category": category,
        "level": level,
        "workType": primary.get("workType") or "remote",
        "countries": countries,
        "sponsorship": _pick_sponsorship(group),
        "gulfNote": bool(primary.get("gulfNote")),
        "publicSector": any(bool(job.get("publicSector")) for job in group),
        "tier": best_tier(group),
        "yearsBlock": any(bool(job.get("yearsBlock")) for job in group),
        "snippet": snippet,
        "salary": salary,
        "sources": sources,
    }


def _pick_sponsorship(group: list[dict]) -> str:
    values = {job.get("sponsorship") or "unknown" for job in group}
    if "no" in values:
        return "no"
    if "yes" in values:
        return "yes"
    return "unknown"


def _pick_level(group: list[dict]) -> str:
    origin_rank = {"source": 3, "title": 2, "years": 1, "none": 0}
    level_rank = {
        "unspecified": 0,
        "internship": 1,
        "entry": 2,
        "junior": 3,
        "mid": 4,
        "senior": 5,
        "lead": 6,
    }
    best = ("unspecified", "none")
    for job in group:
        level = job.get("level") or "unspecified"
        origin = job.get("levelFrom") or "none"
        if (origin_rank.get(origin, 0), level_rank.get(level, 0)) > (
            origin_rank.get(best[1], 0),
            level_rank.get(best[0], 0),
        ):
            best = (level, origin)
    return best[0]


def attach_companies(jobs: list[dict], companies: list[dict]) -> None:
    lookup = {norm_key(row["name"]): row["id"] for row in companies}
    for job in jobs:
        job["companySlug"] = lookup.get(norm_key(job.get("company") or ""))
