"""Build the static JSON the site reads, keeping the last good copy of a failed feed."""

from __future__ import annotations

import json
import sys
import traceback
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from rwh.companies import company_slug, sync_companies, sync_extra_employers
from rwh.countries import COUNTRIES, COUNTRY_BOARDS, EXTRA_EMPLOYERS
from rwh.public_sector import fetch_public_sector, government_section
from rwh.credibility import keep_job
from rwh.keyed_feeds import fetch_keyed
from rwh.sponsors import load_sponsor_names, mark_uk_sponsors
from rwh.content import discover_feeds
from rwh.http_client import PoliteClient, as_text
from rwh.jobs import directory_skips, fetch_all
from rwh.links import check_links
from rwh.merge import attach_companies, dedupe
from rwh.entry_pages import write_entry_pages
from rwh.pages import write_pages, write_sitemap
from rwh.parse_readme import all_entries, iter_entries, parse_readme

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "site"
CACHE = ROOT / "cache"
README_URLS = [
    "https://raw.githubusercontent.com/lukasz-madon/awesome-remote-job/master/README.md",
    "https://raw.githubusercontent.com/lukasz-madon/awesome-remote-job/main/README.md",
]
UPSTREAM = "https://github.com/lukasz-madon/awesome-remote-job"
PRIORITY = ["hr", "marketing", "education", "admin", "finance", "data"]


def main() -> None:
    log("JobRadar pipeline")
    write_pages(SITE)
    write_sitemap(SITE)
    client = PoliteClient(gap=0.45)
    readme, readme_error = load_readme(client)
    if readme is None:
        log(f"README unavailable: {readme_error}")
        sys.exit(1)
    sections = parse_readme(readme)
    if not sections:
        log("README parsed to zero sections")
        sys.exit(1)
    for section in sections:
        log(f"  section {section['id']}: {section['entryCount']}")
    companies = prepare_companies(sections)
    urls = [entry["url"] for entry in all_entries(sections)]
    ats_map = read_json(CACHE / "ats-map.json", {})
    rss_map = read_json(CACHE / "rss-map.json", {})
    link_cache = read_json(CACHE / "link-health.json", {})
    previous_company_jobs = load_previous_companies()

    log("Fetching feeds, company boards, RSS, and link status")
    with ThreadPoolExecutor(max_workers=4) as pool:
        job_future = pool.submit(fetch_all, client)
        company_future = pool.submit(sync_companies, client, companies, ats_map, previous_company_jobs)
        content_future = pool.submit(discover_feeds, client, sections, rss_map)
        link_future = pool.submit(check_links, client, urls, link_cache)
        fresh_jobs, source_report = job_future.result()
        company_index, ats_map, company_failures = company_future.result()
        content = content_future.result()
        link_cache = link_future.result()

    apply_link_status(sections, link_cache)
    for row in company_index:
        row["linkStatus"] = (link_cache.get(row["careersUrl"]) or {}).get("status", row.get("linkStatus") or "unknown")

    board_jobs = apply_source_cache(fresh_jobs, source_report)
    keyed_jobs, keyed_report = fetch_keyed(client)
    source_report.extend(keyed_report)
    board_jobs.extend(keyed_jobs)
    public_jobs, public_report = fetch_public_sector(client)
    board_jobs.extend(public_jobs)
    extra_entries, extra_index, extra_failures = sync_extra_employers(client, EXTRA_EMPLOYERS)
    companies.extend(extra_entries)
    company_index.extend(extra_index)
    company_failures.extend(extra_failures)
    company_feed_jobs = []
    for entry in companies:
        feed = entry.get("feed") or {}
        company_feed_jobs.extend(feed.get("feedJobs") or feed.get("allRemote") or [])
    copied = [job for job in [*board_jobs, *company_feed_jobs] if keep_job(job)]
    merged = dedupe(copied)
    attach_companies(merged, company_index)
    sponsor_names, sponsor_warning = load_sponsor_names(client, CACHE / "sponsors.json")
    uk_sponsor_jobs = mark_uk_sponsors(merged, sponsor_names)
    for entry in companies:
        mark_uk_sponsors((entry.get("feed") or {}).get("jobs") or [], sponsor_names)
    highlights = pick_highlights(merged)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    companies_with_feed = sum(1 for row in company_index if row.get("provider"))
    companies_with_roles = sum(1 for row in company_index if (row.get("openRoles") or 0) > 0)
    source_report.append(
        {
            "id": "company",
            "name": "Company career pages",
            "homepage": UPSTREAM,
            "kind": "company",
            "credit": "Open roles are read from each company's public Greenhouse, Lever, Ashby, Workable, Breezy, SmartRecruiters, Recruitee, or Personio job board. Apply links open the original posting.",
            "status": "stale" if company_failures else "ok",
            "jobCount": len(company_feed_jobs),
            "error": None,
            "warning": f"{len(company_failures)} company feeds failed and kept their last good copy." if company_failures else None,
            "companiesWithFeed": companies_with_feed,
            "companiesWithOpenRoles": companies_with_roles,
        }
    )
    meta = {
        "updatedAt": now,
        "upstream": UPSTREAM,
        "upstreamLicense": "CC0-1.0",
        "readmeError": readme_error,
        "jobCount": len(merged),
        "companyCount": len(company_index),
        "companiesWithFeed": companies_with_feed,
        "companiesWithOpenRoles": companies_with_roles,
        "directoryCount": sum(section["entryCount"] for section in sections) + len(COUNTRY_BOARDS),
        "sources": source_report,
        "skipped": directory_skips(sections),
        "failures": [
            {"source": item["name"], "error": item["error"]}
            for item in source_report
            if item.get("error")
        ] + company_failures[:40],
        "highlights": highlights,
        "countries": [{"code": item["code"], "name": item["name"]} for item in COUNTRIES],
        "ukSponsorJobs": uk_sponsor_jobs,
        "sponsorRegister": "https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers",
        "sponsorWarning": sponsor_warning,
        "schedule": "Every 6 hours, plus manual runs from GitHub Actions. The UK sponsor register refreshes weekly.",
        "publicPortals": public_report,
    }
    catalog = public_catalog(sections)
    catalog.append({
        "id": "country-boards",
        "title": "Country job boards",
        "sourceTitle": "Country job boards",
        "entryCount": len(COUNTRY_BOARDS),
        "entries": [
            {
                "name": board["name"],
                "url": board["url"],
                "description": f"{board['description']} ({board['place']})",
                "linkStatus": "unknown",
            }
            for board in COUNTRY_BOARDS
        ],
        "groups": [],
    })
    catalog.append(government_section())
    write_json(SITE / "data" / "catalog.json", {"updatedAt": now, "upstream": UPSTREAM, "license": "CC0-1.0", "sections": catalog})
    public_jobs = slim_jobs(merged)
    meta["countryStats"] = country_stats(public_jobs)
    write_json(SITE / "data" / "meta.json", meta)
    write_json(SITE / "data" / "jobs.json", {"updatedAt": now, "jobs": public_jobs})
    write_entry_pages(SITE, public_jobs, now)
    write_sitemap(SITE)
    write_json(SITE / "data" / "companies.json", {"updatedAt": now, "companies": company_index})
    write_json(SITE / "data" / "content.json", {"updatedAt": now, "sections": content})
    write_company_files(companies, company_index)
    write_json(CACHE / "ats-map.json", ats_map)
    write_json(CACHE / "rss-map.json", rss_map)
    write_json(CACHE / "link-health.json", link_cache)
    log(
        f"Done. {len(merged)} jobs, {companies_with_feed} company feeds, "
        f"{companies_with_roles} companies with open roles, updated {now}"
    )


def load_readme(client: PoliteClient) -> tuple[str | None, str | None]:
    errors = []
    for url in README_URLS:
        status, _headers, body, _final = client.get(url, timeout=30, accept="text/plain")
        if status == 200 and body:
            text = as_text(body)
            if text.startswith("# "):
                (CACHE / "awesome-readme.md").parent.mkdir(parents=True, exist_ok=True)
                (CACHE / "awesome-readme.md").write_text(text, encoding="utf-8")
                return text, None
        errors.append(f"{url} HTTP {status}")
    cached = CACHE / "awesome-readme.md"
    if cached.exists():
        return cached.read_text(encoding="utf-8"), "; ".join(errors)
    return None, "; ".join(errors)


def prepare_companies(sections: list[dict]) -> list[dict]:
    section = next((item for item in sections if item["id"] == "companies"), None)
    if section is None:
        return []
    seen = set()
    companies = []
    for entry in iter_entries(section):
        base = company_slug(entry["name"])
        slug = base
        number = 2
        while slug in seen:
            slug = f"{base}-{number}"
            number += 1
        seen.add(slug)
        companies.append({**entry, "id": slug})
    return companies


def apply_link_status(sections: list[dict], cache: dict) -> None:
    for entry in all_entries(sections):
        record = cache.get(entry["url"]) or {}
        entry["linkStatus"] = record.get("status", "unknown")


def apply_source_cache(fresh_jobs: list[dict], report: list[dict]) -> list[dict]:
    by_source: dict[str, list] = {}
    for job in fresh_jobs:
        by_source.setdefault(job.get("sourceId"), []).append(job)
    kept = []
    source_dir = CACHE / "sources"
    source_dir.mkdir(parents=True, exist_ok=True)
    for item in report:
        path = source_dir / f"{item['id']}.json"
        if item["status"] == "ok" and item["jobCount"] > 0:
            write_json(path, by_source.get(item["id"], []))
            kept.extend(by_source.get(item["id"], []))
            continue
        if item["status"] == "ok" and item["jobCount"] == 0 and path.exists():
            # A successful empty response is real. Keep it only when the body parsed.
            write_json(path, [])
            item["warning"] = item.get("warning") or "The feed returned no jobs."
            continue
        if path.exists():
            cached = read_json(path, [])
            item["status"] = "stale"
            item["jobCount"] = len(cached)
            item["warning"] = item.get("error") or item.get("warning") or "Using the last good copy."
            item["error"] = None
            kept.extend(cached)
        else:
            item["jobCount"] = 0
    return kept


def public_catalog(sections: list[dict]) -> list[dict]:
    catalog = []
    for section in sections:
        catalog.append(
            {
                "id": section["id"],
                "title": section["title"],
                "sourceTitle": section["sourceTitle"],
                "entryCount": section["entryCount"],
                "entries": [_public_entry(entry) for entry in section["entries"]],
                "groups": [
                    {
                        "id": group["id"],
                        "title": group["title"],
                        "entries": [_public_entry(entry) for entry in group["entries"]],
                    }
                    for group in section["groups"]
                ],
            }
        )
    return catalog


def _public_entry(entry: dict) -> dict:
    return {
        "name": entry["name"],
        "url": entry["url"],
        "description": entry.get("description") or "",
        "linkStatus": entry.get("linkStatus") or "unknown",
    }


def write_company_files(companies: list[dict], index: list[dict]) -> None:
    folder = SITE / "data" / "company-jobs"
    folder.mkdir(parents=True, exist_ok=True)
    by_id = {row["id"]: row for row in index}
    keep = set()
    for entry in companies:
        feed = entry.get("feed") or {}
        if not feed.get("provider") and not feed.get("jobs"):
            continue
        payload = {
            "id": entry["id"],
            "name": entry["name"],
            "description": entry.get("description") or "",
            "careersUrl": entry["url"],
            "linkStatus": (by_id.get(entry["id"]) or {}).get("linkStatus", "unknown"),
            "provider": feed.get("provider"),
            "feedStatus": feed.get("status"),
            "openRoles": feed.get("openRoles") or 0,
            "remoteRoles": feed.get("remoteRoles") or 0,
            "shown": feed.get("shown") or 0,
            "truncated": bool(feed.get("truncated")),
            "error": feed.get("error"),
            "jobs": [slim_company_job(job) for job in feed.get("jobs") or []],
        }
        write_json(folder / f"{entry['id']}.json", payload)
        cache_payload = {
            "openRoles": payload["openRoles"],
            "remoteRoles": payload["remoteRoles"],
            "jobs": feed.get("jobs") or [],
        }
        write_json(CACHE / "companies" / f"{entry['id']}.json", cache_payload)
        keep.add(entry["id"])
    for path in folder.glob("*.json"):
        if path.stem not in keep:
            path.unlink()


def _named_countries(job: dict, location: str) -> list[str]:
    from rwh.countries import location_countries

    return location_countries(f"{location} {job.get('title') or ''}")


def country_stats(jobs: list[dict]) -> list[dict]:
    """Counts of roles that name the country, not worldwide remotes tagged with every code."""
    from rwh.countries import COUNTRIES

    rows = []
    for country in COUNTRIES:
        code = country["code"]
        named = [job for job in jobs if code in (job.get("namedCountries") or [])]
        rows.append({
            "code": code,
            "name": country["name"],
            "slug": {
                "gb": "uk",
                "ng": "nigeria",
                "ae": "uae",
                "sa": "saudi-arabia",
                "qa": "qatar",
                "kw": "kuwait",
            }[code],
            "total": len(named),
            "onsite": sum(1 for job in named if job.get("workType") in {"onsite", "hybrid"}),
            "entry": sum(1 for job in named if job.get("level") in {"internship", "entry"}),
        })
    return rows


def _uk_fields(job: dict, location: str) -> dict:
    from rwh.classify import entry_level_allowed, uk_eligibility

    label, open_from_uk = uk_eligibility(job.get("title") or "", location, job.get("snippet") or "")
    return {
        "ukLabel": label,
        "ukOpen": open_from_uk,
        "entryBlocked": not entry_level_allowed(job.get("title") or ""),
    }


def slim_company_job(job: dict) -> dict:
    from rwh.classify import clean_location, shorten_location

    full = clean_location(job.get("location") or "")
    location = shorten_location(full) or "Location not listed"
    return {
        "title": job.get("title"),
        "applyUrl": job.get("applyUrl"),
        "postedAt": job.get("postedAt"),
        "location": location,
        "regions": job.get("regions") or [],
        "category": job.get("category") or "other",
        "level": job.get("level") or "unspecified",
        "workType": job.get("workType") or "onsite",
        "countries": job.get("countries") or [],
        "sponsorship": job.get("sponsorship") or "unknown",
        "ukSponsor": bool(job.get("ukSponsor")),
        "gulfNote": bool(job.get("gulfNote")),
        "tier": job.get("tier") or "employer",
        "workplace": job.get("workplace") or "unspecified",
        "provider": job.get("provider"),
        **_uk_fields(job, full or location),
    }


def slim_jobs(jobs: list[dict]) -> list[dict]:
    from rwh.classify import clean_location, clean_salary, shorten_location

    slim = []
    for job in jobs:
        full = clean_location(job.get("location") or "")
        location = shorten_location(full) or "Location not listed"
        slim.append(
            {
                "id": job["id"],
                "title": job["title"],
                "company": job["company"],
                "companySlug": job.get("companySlug"),
                "applyUrl": job["applyUrl"],
                "postedAt": job.get("postedAt"),
                "location": location,
                "regions": job.get("regions") or [],
                "category": job.get("category") or "other",
                "level": job.get("level") or "unspecified",
                "workType": job.get("workType") or "remote",
                "countries": job.get("countries") or [],
                "sponsorship": job.get("sponsorship") or "unknown",
                "ukSponsor": bool(job.get("ukSponsor")),
                "gulfNote": bool(job.get("gulfNote")),
                "publicSector": bool(job.get("publicSector")),
                "tier": job.get("tier") or "",
                "namedCountries": _named_countries(job, full or location),
                "snippet": job.get("snippet") or "",
                "salary": clean_salary(job.get("salary")),
                "sources": _public_sources(job),
                **_uk_fields(job, full or location),
            }
        )
    return slim


def _public_sources(job: dict) -> list[dict]:
    apply_url = job.get("applyUrl")
    sources = []
    for source in job.get("sources") or []:
        item = {"id": source.get("id"), "name": source.get("name") or "Source"}
        url = source.get("url")
        if url and url != apply_url:
            item["url"] = url
        if source.get("provider"):
            item["provider"] = source.get("provider")
        sources.append(item)
    return sources


def pick_highlights(jobs: list[dict]) -> list[dict]:
    from rwh.classify import clean_location, uk_eligibility

    chosen = []
    seen = set()
    for category in PRIORITY:
        count = 0
        for job in jobs:
            if job.get("category") != category or job["id"] in seen:
                continue
            _label, open_from_uk = uk_eligibility(
                job.get("title") or "",
                clean_location(job.get("location") or ""),
                job.get("snippet") or "",
            )
            if not open_from_uk:
                continue
            chosen.append(slim_jobs([job])[0])
            seen.add(job["id"])
            count += 1
            if count == 3:
                break
    return chosen


def load_previous_companies() -> dict:
    folder = CACHE / "companies"
    previous = {}
    if not folder.exists():
        return previous
    for path in folder.glob("*.json"):
        previous[path.stem] = read_json(path, {})
    return previous


def read_json(path: Path, fallback):
    if not path.exists():
        return fallback
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return fallback


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporary.replace(path)


def log(message: str) -> None:
    print(message, flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
