"""Fetch sanctioned public job feeds and normalise them."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from typing import Callable
from urllib.parse import quote

from rwh.countries import annotate_job
from rwh.classify import (
    classify,
    classify_level,
    clean_location,
    clean_salary,
    regions_from_text,
    salary_text,
    snippet,
    to_iso,
)
from rwh.http_client import PoliteClient, as_text

SourceFetcher = Callable[[PoliteClient], tuple[list[dict], str | None]]

WWR_FEEDS = [
    "https://weworkremotely.com/remote-jobs.rss",
    "https://weworkremotely.com/categories/remote-sales-and-marketing-jobs.rss",
    "https://weworkremotely.com/categories/remote-customer-support-jobs.rss",
    "https://weworkremotely.com/categories/remote-management-and-finance-jobs.rss",
    "https://weworkremotely.com/categories/remote-design-jobs.rss",
    "https://weworkremotely.com/categories/remote-all-other-jobs.rss",
    "https://weworkremotely.com/categories/remote-programming-jobs.rss",
]

SPECIAL_SKIP_REASONS = {
    "upwork.com": "Upwork's terms forbid scraping and automated collection, and it does not offer a public job API for other sites.",
    "wellfound.com": "Wellfound's terms forbid scraping, and no sanctioned public job feed was found.",
    "angel.co": "Wellfound (formerly AngelList) does not publish a public job feed, and scraping is not allowed.",
    "google.com": "Google Jobs has no public API that permits republishing listings.",
    "dailyremote.com": "The curated list says a premium membership is required to view and apply, and there is no open feed.",
    "4dayweek.io": "4dayweek.io publishes an RSS feed, but it is a 4-day-week board and almost none of the latest items are marked remote, so they are not mixed into this remote feed.",
    "authenticjobs.com": "Authentic Jobs' public RSS feed is a blog, not a feed of job listings.",
    "linkedin.com": "LinkedIn forbids scraping. It is not in the curated list and was not queried.",
}

DEFAULT_SKIP = (
    "No official public jobs API or RSS feed was verified for this listing. "
    "It stays in the directory with a link to the original site, and the hub does not scrape it."
)

CONNECTED_HOSTS = {
    "remotive.com",
    "remoteok.com",
    "remoteok.io",
    "weworkremotely.com",
    "workingnomads.com",
}


def fetch_all(client: PoliteClient) -> tuple[list[dict], list[dict]]:
    """Return normalised jobs and a per-source report. Failures return no jobs here.

    The pipeline keeps the previous file when a fetcher raises.
    """
    specs = [
        ("remotive", "Remotive", "https://remotive.com/", "board", "Jobs from the Remotive public API. Apply links open the Remotive listing.", fetch_remotive),
        ("remoteok", "Remote OK", "https://remoteok.com/", "aggregator", "Jobs from the Remote OK public API. Apply links open the Remote OK listing.", fetch_remoteok),
        ("wwr", "We Work Remotely", "https://weworkremotely.com/", "board", "Jobs from the We Work Remotely public RSS feeds. Apply links open the original listing.", fetch_wwr),
        ("workingnomads", "Working Nomads", "https://www.workingnomads.com/jobs", "board", "Jobs from the Working Nomads public API. Apply links open the Working Nomads listing.", fetch_workingnomads),
        ("jobicy", "Jobicy", "https://jobicy.com/", "extra", "Jobs from the Jobicy public API. Apply links open the Jobicy listing.", fetch_jobicy),
        ("himalayas", "Himalayas", "https://himalayas.app/", "extra", "Jobs from the Himalayas public API. Apply links use the Himalayas application link unchanged.", fetch_himalayas),
        ("arbeitnow", "Arbeitnow", "https://www.arbeitnow.com/", "extra", "Remote jobs from the Arbeitnow public API, including the UK board. Apply links open the Arbeitnow listing.", fetch_arbeitnow),
    ]
    jobs: list[dict] = []
    report: list[dict] = []
    for source_id, name, homepage, kind, credit, fetcher in specs:
        warning = None
        error = None
        batch: list[dict] = []
        try:
            batch, warning = fetcher(client)
        except Exception as err:
            error = str(err)[:300]
        for job in batch:
            job["sourceId"] = source_id
            job["sourceName"] = name
            job["sourceHome"] = homepage
        jobs.extend(batch)
        report.append(
            {
                "id": source_id,
                "name": name,
                "homepage": homepage,
                "kind": kind,
                "credit": credit,
                "status": "error" if error else "ok",
                "jobCount": len(batch),
                "error": error,
                "warning": warning,
            }
        )
    return jobs, report


def fetch_remotive(client: PoliteClient) -> tuple[list[dict], str | None]:
    status, _headers, body, _final = client.get("https://remotive.com/api/remote-jobs", timeout=40)
    if status != 200:
        raise RuntimeError(f"Remotive HTTP {status}")
    payload = json.loads(body)
    rows = payload.get("jobs") or []
    jobs = []
    for row in rows:
        title = (row.get("title") or "").strip()
        url = (row.get("url") or "").strip()
        if not title or not url:
            continue
        location = (row.get("candidate_required_location") or "").strip()
        tags = _tag_list(row.get("tags"))
        category_name = row.get("category") or ""
        jobs.append(
            _job(
                title=title,
                company=(row.get("company_name") or "").strip() or "Company not listed",
                url=url,
                posted=row.get("publication_date"),
                location=location or "Worldwide",
                text=" ".join([title, category_name, " ".join(tags)]),
                summary=row.get("description") or "",
                salary=row.get("salary") if isinstance(row.get("salary"), str) else None,
            )
        )
    return jobs, None


def fetch_remoteok(client: PoliteClient) -> tuple[list[dict], str | None]:
    status, _headers, body, _final = client.get("https://remoteok.com/api", timeout=40, accept="application/json")
    if status != 200:
        raise RuntimeError(f"Remote OK HTTP {status}")
    payload = json.loads(body)
    jobs = []
    for row in payload:
        if not isinstance(row, dict) or not row.get("position"):
            continue
        url = (row.get("url") or row.get("apply_url") or "").strip()
        if not url:
            continue
        tags = _tag_list(row.get("tags"))
        location = (row.get("location") or "").strip()
        jobs.append(
            _job(
                title=row.get("position") or "",
                company=(row.get("company") or "").strip() or "Company not listed",
                url=url,
                posted=row.get("date") or row.get("epoch"),
                location=location,
                text=" ".join([row.get("position") or "", " ".join(tags)]),
                summary=row.get("description") or "",
                salary=salary_text(row.get("salary_min"), row.get("salary_max"), "USD", "year"),
            )
        )
    return jobs, None


def fetch_wwr(client: PoliteClient) -> tuple[list[dict], str | None]:
    jobs = []
    seen = set()
    errors = []
    for feed in WWR_FEEDS:
        status, _headers, body, _final = client.get(
            feed,
            timeout=40,
            limit=12_000_000,
            accept="application/rss+xml, application/xml, text/xml",
        )
        if status != 200:
            errors.append(f"{feed} HTTP {status}")
            continue
        try:
            root = ET.fromstring(body)
        except ET.ParseError as err:
            errors.append(f"{feed} XML {err}")
            continue
        for item in root.findall(".//item"):
            link = _child(item, "link") or _child(item, "guid")
            title = _child(item, "title")
            if not link or not title or link in seen:
                continue
            seen.add(link)
            region = _child(item, "region")
            category = _child(item, "category")
            company, role = _split_company_title(title)
            jobs.append(
                _job(
                    title=role,
                    company=company,
                    url=link,
                    posted=_child(item, "pubDate"),
                    location=region,
                    text=f"{role} {category}",
                    summary=_child(item, "description"),
                    salary=None,
                )
            )
    if not jobs and errors:
        raise RuntimeError("; ".join(errors[:3]))
    warning = "; ".join(errors[:3]) if errors else None
    return jobs, warning


def fetch_workingnomads(client: PoliteClient) -> tuple[list[dict], str | None]:
    status, _headers, body, _final = client.get(
        "https://www.workingnomads.com/api/exposed_jobs/",
        timeout=40,
        accept="application/json",
    )
    if status != 200:
        raise RuntimeError(f"Working Nomads HTTP {status}")
    payload = json.loads(body)
    jobs = []
    for row in payload:
        title = (row.get("title") or "").strip()
        url = (row.get("url") or "").strip()
        if not title or not url:
            continue
        tags = _tag_list(row.get("tags"))
        category = row.get("category_name") or ""
        jobs.append(
            _job(
                title=title,
                company=(row.get("company_name") or "").strip() or "Company not listed",
                url=url,
                posted=row.get("pub_date"),
                location=(row.get("location") or "").strip(),
                text=" ".join([title, category, " ".join(tags)]),
                summary=row.get("description") or "",
                salary=None,
            )
        )
    return jobs, None


def fetch_jobicy(client: PoliteClient) -> tuple[list[dict], str | None]:
    jobs = []
    seen = set()
    cursor = None
    warning = None
    for _page in range(5):
        url = "https://jobicy.com/api/jobs?count=100"
        if cursor:
            url += "&cursor=" + quote(cursor, safe="")
        status, _headers, body, _final = client.get(url, timeout=45, limit=8_000_000, accept="application/json")
        if status != 200:
            warning = f"stopped early: HTTP {status}"
            break
        payload = json.loads(body)
        for row in payload.get("jobs") or []:
            title = (row.get("jobTitle") or "").strip()
            link = (row.get("url") or "").strip()
            if not title or not link or link in seen:
                continue
            seen.add(link)
            industries = row.get("jobIndustry") or []
            if isinstance(industries, str):
                industries = [industries]
            jobs.append(
                _job(
                    title=title,
                    company=(row.get("companyName") or "").strip() or "Company not listed",
                    url=link,
                    posted=row.get("pubDate"),
                    location=(row.get("jobGeo") or "").strip(),
                    text=" ".join([title, " ".join(industries)]),
                    summary=row.get("jobExcerpt") or row.get("jobDescription") or "",
                    source_level=_jobicy_level(row.get("jobLevel"), row.get("jobLevelSlugs")),
                    salary=salary_text(
                        row.get("salaryMin"),
                        row.get("salaryMax"),
                        row.get("salaryCurrency"),
                        row.get("salaryPeriod"),
                    ),
                )
            )
        if not payload.get("hasMore") or not payload.get("nextCursor"):
            break
        cursor = payload.get("nextCursor")
    if not jobs and warning:
        raise RuntimeError(warning)
    return jobs, warning


def fetch_himalayas(client: PoliteClient) -> tuple[list[dict], str | None]:
    jobs = []
    seen = set()
    warning = None
    url = "https://himalayas.app/jobs/api?limit=100"
    for _page in range(6):
        status, _headers, body, _final = client.get(url, timeout=45, limit=8_000_000, accept="application/json")
        if status != 200:
            warning = f"stopped early: HTTP {status}"
            break
        payload = json.loads(body)
        batch = payload.get("jobs") or []
        if not batch:
            break
        for row in batch:
            title = (row.get("title") or "").strip()
            link = (row.get("applicationLink") or row.get("guid") or "").strip()
            if not title or not link or link in seen:
                continue
            seen.add(link)
            restrictions = _text_list(row.get("locationRestrictions"))
            # timezoneRestrictions are numeric offsets such as 0 and -5, not places.
            location = ", ".join(restrictions)
            categories = _text_list(row.get("parentCategories") or row.get("categories"))
            jobs.append(
                _job(
                    title=title,
                    company=(row.get("companyName") or "").strip() or "Company not listed",
                    url=link,
                    posted=row.get("pubDate"),
                    location=location,
                    text=" ".join([title, " ".join(str(item) for item in categories)]),
                    summary=row.get("excerpt") or "",
                    source_level=_feed_level(row.get("seniority")),
                    salary=salary_text(
                        row.get("minSalary"),
                        row.get("maxSalary"),
                        row.get("currency"),
                        row.get("salaryPeriod"),
                    ),
                )
            )
        cursor = payload.get("nextCursor")
        if not cursor:
            break
        url = "https://himalayas.app/jobs/api?limit=100&cursor=" + quote(str(cursor), safe="")
    if not jobs and warning:
        raise RuntimeError(warning)
    return jobs, warning


def fetch_arbeitnow(client: PoliteClient) -> tuple[list[dict], str | None]:
    endpoints = [
        "https://www.arbeitnow.com/api/job-board-api?page=1",
        "https://www.arbeitnow.com/api/job-board-api?page=2",
        "https://www.arbeitnow.co.uk/api/job-board-api?page=1",
    ]
    jobs = []
    seen = set()
    errors = []
    for endpoint in endpoints:
        status, _headers, body, _final = client.get(
            endpoint,
            timeout=50,
            limit=20_000_000,
            accept="application/json",
        )
        if status != 200:
            errors.append(f"{endpoint} HTTP {status}")
            continue
        payload = json.loads(body)
        for row in payload.get("data") or []:
            if not row.get("remote"):
                continue
            title = (row.get("title") or "").strip()
            url = (row.get("url") or "").strip()
            if not title or not url or url in seen:
                continue
            seen.add(url)
            tags = _tag_list(row.get("tags"))
            location = (row.get("location") or "").strip()
            jobs.append(
                _job(
                    title=title,
                    company=(row.get("company_name") or "").strip() or "Company not listed",
                    url=url,
                    posted=row.get("created_at"),
                    location=location or "Remote",
                    text=" ".join([title, " ".join(tags)]),
                    summary=row.get("description") or "",
                    salary=None,
                )
            )
    if not jobs and errors:
        raise RuntimeError("; ".join(errors[:3]))
    warning = "; ".join(errors[:3]) if errors else None
    return jobs, warning


def directory_skips(sections: list[dict]) -> list[dict]:
    skips = []
    for section in sections:
        if section["id"] not in {"job-boards", "job-boards-aggregators"}:
            continue
        for entry in section["entries"]:
            host = _host(entry["url"])
            if host in CONNECTED_HOSTS or host.startswith("www.") and host[4:] in CONNECTED_HOSTS:
                continue
            bare = host[4:] if host.startswith("www.") else host
            if bare in CONNECTED_HOSTS:
                continue
            reason = SPECIAL_SKIP_REASONS.get(bare) or SPECIAL_SKIP_REASONS.get(host) or DEFAULT_SKIP
            skips.append(
                {
                    "name": entry["name"],
                    "url": entry["url"],
                    "section": section["title"],
                    "reason": reason,
                }
            )
    skips.append(
        {
            "name": "LinkedIn",
            "url": "https://www.linkedin.com/jobs/",
            "section": "Not in the curated list",
            "reason": SPECIAL_SKIP_REASONS["linkedin.com"],
        }
    )
    return skips


def _job(title, company, url, posted, location, text, summary, salary, source_level="") -> dict:
    from rwh.classify import shorten_location

    raw_location = location or ""
    cleaned = clean_location(raw_location)
    clean_title = " ".join((title or "").split())
    level, level_from = classify_level(clean_title, summary or "", source_level or "")
    from rwh.curated import asks_three_plus_years
    job = {
        "title": clean_title,
        "company": " ".join((company or "Company not listed").split()),
        "applyUrl": url,
        "postedAt": to_iso(posted),
        "location": shorten_location(cleaned) or "Location not listed",
        "regions": regions_from_text(raw_location or cleaned),
        "category": classify(clean_title, summary or ""),
        "level": level,
        "levelFrom": level_from,
        "yearsBlock": asks_three_plus_years(f"{clean_title}\n{summary or ''}"),
        "snippet": snippet(summary or ""),
        "salary": clean_salary(salary),
        "workplace": "remote",
        "summary": summary or "",
    }
    annotate_job(job)
    job.pop("summary", None)
    return job


def _jobicy_level(*values) -> str:
    """Jobicy's Director bucket is applied to ordinary titles, so it is not used."""
    text = _feed_level(*values)
    # Director, Executive, and Manager are stamped on ordinary titles in this feed.
    if text.strip().lower() in {"director", "executive", "manager"}:
        return ""
    return text


def _feed_level(*values) -> str:
    parts = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, list):
            parts.extend(str(item) for item in value if item)
        else:
            parts.append(str(value))
    return " ".join(part for part in parts if part.strip())


def _text_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        label = value.get("name") or value.get("country") or value.get("label") or ""
        return [str(label)] if label else []
    if isinstance(value, list):
        found = []
        for item in value:
            found.extend(_text_list(item))
        return found
    return [str(value)]


def _tag_list(value) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split(",") if part.strip()]
    if isinstance(value, list):
        tags = []
        for item in value:
            if isinstance(item, str):
                tags.append(item)
            elif isinstance(item, dict):
                label = item.get("name") or item.get("tag") or ""
                if label:
                    tags.append(str(label))
        return tags
    return []


def _child(item, name: str) -> str:
    for child in list(item):
        tag = child.tag
        if tag == name or tag.endswith("}" + name):
            return (child.text or "").strip()
    return ""


def _split_company_title(title: str) -> tuple[str, str]:
    if ":" in title:
        company, role = title.split(":", 1)
        company = company.strip()
        role = role.strip()
        if company and role and len(company) < 60:
            return company, role
    return "Company not listed", title.strip()


def _host(url: str) -> str:
    try:
        from urllib.parse import urlparse

        return (urlparse(url).hostname or "").lower()
    except Exception:
        return ""
