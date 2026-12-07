"""Job-board APIs that need a key. Each one is skipped when the secret is absent."""

from __future__ import annotations

import base64
import json
import os
from urllib.parse import urlencode

from rwh.classify import classify, classify_level, clean_location, clean_salary, regions_from_text, snippet, to_iso
from rwh.countries import COUNTRY_NAMES, annotate_job
from rwh.credibility import agency_repost, scam_reason
from rwh.http_client import PoliteClient

# Deliberate searches for the focus professions. A generic "jobs" query
# spends the free result cap on unrelated roles.
ROLE_QUERIES = (
    "accountant",
    "accounts assistant",
    "financial analyst",
    "payroll",
    "auditor",
    "data analyst",
    "business analyst",
    "power bi",
)
ENTRY_QUERIES = (
    "graduate trainee",
    "internship",
    "NYSC",
    "trainee",
    "apprentice",
    "entry level",
)
QUERIES = ROLE_QUERIES + ENTRY_QUERIES

JOOBLE_SITES = {
    "gb": ("https://uk.jooble.org/api/", "United Kingdom"),
    "ae": ("https://ae.jooble.org/api/", "United Arab Emirates"),
    "sa": ("https://sa.jooble.org/api/", "Saudi Arabia"),
    "qa": ("https://qa.jooble.org/api/", "Qatar"),
    "kw": ("https://kw.jooble.org/api/", "Kuwait"),
    "ng": ("https://ng.jooble.org/api/", "Nigeria"),
}


def fetch_keyed(client: PoliteClient) -> tuple[list[dict], list[dict]]:
    """Reed, Adzuna and Jooble when a key is set. Careerjet is not stored."""
    jobs: list[dict] = []
    report: list[dict] = []
    for fetcher in (fetch_reed, fetch_adzuna, fetch_jooble, fetch_careerjet):
        batch, item = fetcher(client)
        jobs.extend(batch)
        report.append(item)
    return jobs, report


def fetch_careerjet(client: PoliteClient) -> tuple[list[dict], dict]:
    """The publisher API forbids a stored job database and needs the visitor's IP.

    The secret is recognised so a missing key is obvious in the build log.
    Listings are never written into the site.
    """
    key = os.environ.get("CAREERJET_API_KEY", "").strip() or os.environ.get("CAREERJET_AFFID", "").strip()
    item = _report(
        "careerjet",
        "Careerjet",
        "https://www.careerjet.com/partners/api",
        "Careerjet's publisher API is not copied into this site.",
    )
    item["status"] = "skipped"
    item["jobCount"] = 0
    if not key:
        item["warning"] = "CAREERJET_API_KEY is not set. Listings would not be stored anyway: the publisher terms forbid an independent job database and each call needs the visitor's IP."
    else:
        item["warning"] = "CAREERJET_API_KEY is set, but listings are not stored. The publisher terms forbid an independent job database, and each call must use the visitor's own IP address."
    return [], item


def _keyed_ok(job: dict) -> bool:
    """Drop anonymous advertisers, scam wording and agency-for-a-client reposts."""
    if not job.get("applyUrl"):
        return False
    if scam_reason(job):
        return False
    job["agencyPost"] = agency_repost(job)
    if job["agencyPost"]:
        return False
    return True


def fetch_reed(client: PoliteClient) -> tuple[list[dict], dict]:
    key = os.environ.get("REED_API_KEY", "").strip()
    item = _report("reed", "Reed", "https://www.reed.co.uk/", "UK jobs from the Reed Jobseeker API. Apply links open the Reed listing.")
    if not key:
        item["status"] = "skipped"
        item["warning"] = "REED_API_KEY is not set."
        return [], item
    token = base64.b64encode(f"{key}:".encode()).decode()
    auth = {"Authorization": f"Basic {token}"}
    found = []
    seen = set()
    errors = []
    for keywords in QUERIES:
        url = "https://www.reed.co.uk/api/1.0/search?" + urlencode({
            "keywords": keywords,
            "locationName": "United Kingdom",
            "distanceFromLocation": "50",
            "resultsToTake": "100",
        })
        try:
            status, _headers, body, _final = client.get(url, timeout=30, accept="application/json", extra_headers=auth)
            if status != 200:
                errors.append(f"{keywords} HTTP {status}")
                continue
            payload = json.loads(body)
            for row in payload.get("results") or []:
                job = _reed_job(row)
                if not _keyed_ok(job) or job["applyUrl"] in seen:
                    continue
                seen.add(job["applyUrl"])
                found.append(job)
        except Exception as err:
            errors.append(f"{keywords} {err}")
    if not found and errors:
        item["status"] = "error"
        item["error"] = "; ".join(errors)[:240]
        return [], item
    item["jobCount"] = len(found)
    item["warning"] = "; ".join(errors)[:240] if errors else None
    return found, item


def fetch_adzuna(client: PoliteClient) -> tuple[list[dict], dict]:
    app_id = os.environ.get("ADZUNA_APP_ID", "").strip()
    app_key = os.environ.get("ADZUNA_APP_KEY", "").strip()
    item = _report("adzuna", "Adzuna", "https://www.adzuna.co.uk/", "UK jobs from the Adzuna API. Each apply link is the Adzuna listing.")
    if not app_id or not app_key:
        item["status"] = "skipped"
        item["warning"] = "ADZUNA_APP_ID or ADZUNA_APP_KEY is not set."
        return [], item
    found = []
    seen = set()
    errors = []
    for keywords in QUERIES:
        url = "https://api.adzuna.com/v1/api/jobs/gb/search/1?" + urlencode({
            "app_id": app_id,
            "app_key": app_key,
            "results_per_page": "50",
            "what": keywords,
            "content-type": "application/json",
        })
        try:
            status, _headers, body, _final = client.get(url, timeout=30, accept="application/json")
            if status != 200:
                errors.append(f"{keywords} HTTP {status}")
                continue
            payload = json.loads(body)
            for row in payload.get("results") or []:
                job = _adzuna_job(row)
                if not _keyed_ok(job) or job["applyUrl"] in seen:
                    continue
                seen.add(job["applyUrl"])
                found.append(job)
        except Exception as err:
            errors.append(f"{keywords} {err}")
    if not found and errors:
        item["status"] = "error"
        item["error"] = "; ".join(errors)[:240]
        return [], item
    item["jobCount"] = len(found)
    item["warning"] = "; ".join(errors)[:240] if errors else None
    return found, item


def fetch_jooble(client: PoliteClient) -> tuple[list[dict], dict]:
    keys = _jooble_keys()
    item = _report("jooble", "Jooble", "https://jooble.org/", "Jobs from Jooble's country APIs. Apply links open the Jooble listing.")
    if not keys:
        item["status"] = "skipped"
        item["warning"] = "No Jooble country keys are set."
        return [], item
    found = []
    seen = set()
    errors = []
    for code, key in keys.items():
        base, place = JOOBLE_SITES[code]
        url = base + key
        for keywords in QUERIES:
            status, _headers, body, _final = _post_json(
                client, url, {"keywords": keywords, "location": place, "page": "1", "ResultOnPage": "20"}
            )
            if status != 200:
                errors.append(f"{code} {keywords} HTTP {status}")
                continue
            try:
                payload = json.loads(body)
            except json.JSONDecodeError:
                errors.append(f"{code} {keywords} invalid JSON")
                continue
            for row in payload.get("jobs") or []:
                job = _jooble_job(row, code)
                if not _keyed_ok(job) or job["applyUrl"] in seen:
                    continue
                seen.add(job["applyUrl"])
                found.append(job)
    if not found and errors:
        item["status"] = "error"
        item["error"] = "; ".join(errors)[:240]
        return [], item
    item["jobCount"] = len(found)
    item["warning"] = "; ".join(errors)[:240] if errors else None
    return found, item


def _jooble_keys() -> dict[str, str]:
    raw = os.environ.get("JOOBLE_API_KEYS", "").strip()
    keys = {}
    if raw:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = {}
        if isinstance(parsed, dict):
            for code, value in parsed.items():
                if str(code).lower() in JOOBLE_SITES and str(value).strip():
                    keys[str(code).lower()] = str(value).strip()
    for code in JOOBLE_SITES:
        env_name = f"JOOBLE_API_KEY_{code.upper()}"
        value = os.environ.get(env_name, "").strip()
        if value:
            keys[code] = value
    # One shared key is only valid for the UK site. Other countries need their own key.
    shared = os.environ.get("JOOBLE_API_KEY", "").strip()
    if shared and "gb" not in keys:
        keys["gb"] = shared
    return keys


def _post_json(client: PoliteClient, url: str, payload: dict):
    import urllib.request

    data = json.dumps(payload).encode()
    request = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "User-Agent": client.user_agent,
            "Accept": "application/json",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, {}, response.read(), response.geturl()
    except Exception as err:
        code = getattr(err, "code", 0) or 0
        return code, {}, str(err).encode(), url


def _reed_job(row: dict) -> dict:
    job_id = row.get("jobId")
    url = row.get("jobUrl") or (f"https://www.reed.co.uk/jobs/{job_id}" if job_id else "")
    return _make(
        title=row.get("jobTitle") or "",
        company=row.get("employerName") or "Company not listed",
        url=url,
        posted=row.get("date"),
        location=row.get("locationName") or "United Kingdom",
        summary=row.get("jobDescription") or "",
        salary=None,
        source_id="reed",
        source_name="Reed",
    )


def _adzuna_job(row: dict) -> dict:
    company = ((row.get("company") or {}).get("display_name")) or "Company not listed"
    location = ((row.get("location") or {}).get("display_name")) or "United Kingdom"
    minimum = row.get("salary_min")
    maximum = row.get("salary_max")
    salary = None
    if minimum or maximum:
        from rwh.classify import salary_text
        salary = salary_text(minimum, maximum, "GBP", "year")
    return _make(
        title=row.get("title") or "",
        company=company,
        url=row.get("redirect_url") or "",
        posted=row.get("created"),
        location=location,
        summary=row.get("description") or "",
        salary=salary,
        source_id="adzuna",
        source_name="Adzuna",
    )


def _jooble_job(row: dict, code: str) -> dict:
    return _make(
        title=row.get("title") or "",
        company=row.get("company") or "Company not listed",
        url=row.get("link") or "",
        posted=row.get("updated"),
        location=row.get("location") or COUNTRY_NAMES.get(code, ""),
        summary=row.get("snippet") or "",
        salary=clean_salary(row.get("salary")),
        source_id="jooble",
        source_name="Jooble",
    )


def _make(title, company, url, posted, location, summary, salary, source_id, source_name) -> dict:
    location = clean_location(location) or "Location not listed"
    level, level_from = classify_level(title, summary or "")
    job = {
        "title": " ".join((title or "").split()),
        "company": " ".join((company or "Company not listed").split()),
        "applyUrl": url,
        "postedAt": to_iso(posted),
        "location": location,
        "regions": regions_from_text(location),
        "category": classify(title, summary or ""),
        "level": level,
        "levelFrom": level_from,
        "snippet": snippet(summary or ""),
        "summary": summary or "",
        "salary": clean_salary(salary),
        "workplace": "onsite",
        "sourceId": source_id,
        "sourceName": source_name,
        "sourceHome": "",
    }
    # Reed and Adzuna search results mix remote and local UK roles. Treat an
    # explicit remote word as remote; otherwise these keyed feeds are local.
    workplace = _workplace_hint(f"{title} {location}")
    job["workplace"] = workplace
    return annotate_job(job)


def _workplace_hint(text: str) -> str:
    import re
    lowered = (text or "").lower()
    if re.search(r"\bhybrid\b", lowered):
        return "hybrid"
    if re.search(r"\b(remote|work from home)\b", lowered):
        return "remote"
    return "onsite"


def _report(source_id, name, homepage, credit) -> dict:
    return {
        "id": source_id,
        "name": name,
        "homepage": homepage,
        "kind": "country",
        "credit": credit,
        "status": "ok",
        "jobCount": 0,
        "error": None,
        "warning": None,
    }
