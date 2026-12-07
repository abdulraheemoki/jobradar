"""Find public ATS feeds for companies and read their open roles."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse

from rwh.countries import annotate_job, select_company_feed
from rwh.credibility import audience_key, employer_allowed, scam_reason
from rwh.classify import classify, classify_level, clean_location, regions_from_text, snippet, to_iso
from rwh.http_client import PoliteClient, as_text

BLOCKLIST = {
    "meta", "jobs", "data", "remote", "cloud", "team", "tech", "app", "digital",
    "global", "open", "work", "hire", "job", "the", "and", "for", "with", "careers",
    "career", "about", "company", "join", "home", "www",
}

PROVIDERS = ("greenhouse", "lever", "ashby", "workable", "breezy", "smartrecruiters", "recruitee")


def company_slug(name: str) -> str:
    slug = name.lower().replace("&", " and ")
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    return (slug or "company")[:80]


def slugs_for(name: str) -> list[str]:
    lowered = name.lower().replace("&", " and ")
    lowered = re.sub(r"\b(inc|llc|ltd|gmbh|corp|co|company|the)\b", " ", lowered)
    alnum = re.sub(r"[^a-z0-9]+", "", lowered)
    hyphen = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")
    found = []
    for candidate in (alnum, hyphen):
        if len(candidate) < 3 or candidate in BLOCKLIST or candidate in found:
            continue
        found.append(candidate)
    return found[:3]


def detect_from_url(url: str) -> tuple[str, str] | None:
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    parts = [part for part in parsed.path.strip("/").split("/") if part]
    query = parse_qs(parsed.query)
    if "greenhouse.io" in host:
        if "for" in query and query["for"]:
            return ("greenhouse", query["for"][0])
        if parts and parts[0] not in {"embed", "v1", "jobs", "job_board"}:
            return ("greenhouse", parts[0])
    if "lever.co" in host and parts and parts[0] not in {"jobs"}:
        return ("lever", parts[0])
    if "ashbyhq.com" in host and parts:
        return ("ashby", parts[0])
    if "workable.com" in host and parts:
        token = parts[0]
        if token not in {"api", "j"}:
            return ("workable", token)
    if host.endswith(".breezy.hr"):
        return ("breezy", host.split(".")[0])
    if host.endswith(".recruitee.com"):
        return ("recruitee", host.split(".")[0])
    if "smartrecruiters.com" in host and parts:
        token = parts[0]
        if token.lower() not in {"job", "jobs"}:
            return ("smartrecruiters", token)
    if "personio.de" in host or "personio.com" in host:
        return ("personio", f"{parsed.scheme}://{parsed.netloc}")
    return None


def detect_in_html(html: str, page_url: str) -> tuple[str, str] | None:
    found = detect_from_url(page_url)
    if found:
        return found
    patterns = [
        ("greenhouse", r"(?:boards|job-boards)\.greenhouse\.io/(?:embed/)?([a-z0-9_-]{2,})"),
        ("greenhouse", r"boards-api\.greenhouse\.io/v1/boards/([a-z0-9_-]{2,})"),
        ("greenhouse", r"[?&]for=([a-z0-9_-]{2,})"),
        ("lever", r"jobs\.lever\.co/([a-z0-9_-]{2,})"),
        ("ashby", r"jobs\.ashbyhq\.com/([A-Za-z0-9_-]{2,})"),
        ("workable", r"apply\.workable\.com/([a-z0-9_-]{2,})"),
        ("smartrecruiters", r"jobs\.smartrecruiters\.com/([A-Za-z0-9_-]{2,})"),
        ("breezy", r"https?://([a-z0-9-]+)\.breezy\.hr"),
        ("recruitee", r"https?://([a-z0-9-]+)\.recruitee\.com"),
        ("personio", r"https?://([a-z0-9.-]+\.jobs\.personio\.(?:de|com))"),
    ]
    for provider, pattern in patterns:
        match = re.search(pattern, html, re.I)
        if not match:
            continue
        token = match.group(1)
        if provider == "personio":
            return ("personio", "https://" + token)
        if token.lower() in BLOCKLIST or token.lower() in {"embed", "jobs", "job", "api"}:
            continue
        return (provider, token)
    return None


def fetch_provider_jobs(client: PoliteClient, provider: str, token: str) -> list[dict]:
    if provider == "greenhouse":
        return _greenhouse(client, token)
    if provider == "lever":
        return _lever(client, token)
    if provider == "ashby":
        return _ashby(client, token)
    if provider == "workable":
        return _workable(client, token)
    if provider == "breezy":
        return _breezy(client, token)
    if provider == "smartrecruiters":
        return _smartrecruiters(client, token)
    if provider == "recruitee":
        return _recruitee(client, token)
    if provider == "personio":
        return _personio(client, token)
    return []


def names_match(company: str, board: str) -> bool:
    def norm(value: str) -> str:
        text = (value or "").lower().replace("&", " and ")
        text = re.sub(r"[^a-z0-9]+", " ", text)
        text = re.sub(r"\b(inc|llc|ltd|gmbh|corp|co|company|the)\b", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    left, right = norm(company), norm(board)
    if not left or not right:
        return False
    if left == right or left in right or right in left:
        return True
    left_tokens, right_tokens = set(left.split()), set(right.split())
    if not left_tokens or not right_tokens:
        return False
    return len(left_tokens & right_tokens) / min(len(left_tokens), len(right_tokens)) >= 0.6


def _slug_worth_probing(slug: str) -> bool:
    compact = re.sub(r"[^a-z0-9]", "", slug.lower())
    if len(compact) >= 5:
        return True
    return bool(re.search(r"\d", compact))


def probe_slugs(client: PoliteClient, name: str) -> tuple[str, str, list[dict]] | None:
    best = None
    for slug in slugs_for(name):
        if not _slug_worth_probing(slug):
            continue
        for provider in ("greenhouse", "lever", "ashby", "workable"):
            try:
                board_name, jobs = fetch_named(client, provider, slug)
            except LookupError:
                continue
            except Exception:
                continue
            if board_name and not names_match(name, board_name):
                continue
            if not board_name and len(re.sub(r"[^a-z0-9]", "", slug)) < 6:
                continue
            if best is None or len(jobs) > len(best[2]):
                best = (provider, slug, jobs)
            if len(jobs) >= 5:
                return best
    return best


def fetch_named(client: PoliteClient, provider: str, token: str) -> tuple[str, list[dict]]:
    if provider == "greenhouse":
        status, _headers, body, _final = client.get(
            f"https://boards-api.greenhouse.io/v1/boards/{token}",
            timeout=25,
            limit=200_000,
            accept="application/json",
        )
        _raise_for_status(status, "greenhouse", token)
        board_name = (json.loads(body).get("name") or "").strip()
        return board_name, _greenhouse(client, token)
    if provider == "workable":
        status, _headers, body, _final = client.get(
            f"https://apply.workable.com/api/v1/widget/accounts/{token}",
            timeout=25,
            accept="application/json",
        )
        _raise_for_status(status, "workable", token)
        payload = json.loads(body)
        return (payload.get("name") or "").strip(), _workable_jobs(payload)
    jobs = fetch_provider_jobs(client, provider, token)
    return "", jobs


def sync_companies(
    client: PoliteClient,
    entries: list[dict],
    ats_map: dict,
    previous_jobs: dict | None = None,
) -> tuple[list[dict], dict, list[dict]]:
    """Refresh company feeds. Returns index rows, updated map, failures."""
    from concurrent.futures import ThreadPoolExecutor

    previous_jobs = previous_jobs or {}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    done = {"n": 0}
    lock = __import__("threading").Lock()

    def work(entry: dict) -> tuple[dict, dict, dict | None]:
        slug = entry["id"]
        if not employer_allowed(entry["name"]):
            cached = dict(ats_map.get(slug) or {})
            row = {
                "id": slug,
                "name": entry["name"],
                "description": entry.get("description") or "",
                "careersUrl": entry["url"],
                "linkStatus": entry.get("linkStatus") or "unknown",
                "provider": None,
                "feedStatus": "skipped",
                "openRoles": 0,
                "remoteRoles": 0,
            }
            record = {
                "provider": None,
                "status": "skipped",
                "openRoles": 0,
                "remoteRoles": 0,
                "shown": 0,
                "truncated": False,
                "error": None,
                "jobs": [],
                "allRemote": [],
                "feedJobs": [],
            }
            return row, cached, None, record
        cached = dict(ats_map.get(slug) or {})
        provider = cached.get("provider")
        token = cached.get("token")
        checked = cached.get("checkedAt")
        known = bool(provider and token)
        discover = (not known) and _stale(checked, 14)
        if not cached:
            discover = True
        jobs: list[dict] = []
        error = None
        if known:
            try:
                jobs = fetch_provider_jobs(client, provider, token)
                if _stale(checked, 14):
                    cached["checkedAt"] = now
            except LookupError:
                known = False
                provider = None
                token = None
                discover = True
            except Exception as err:
                error = str(err)[:240]
                jobs = (previous_jobs.get(slug) or {}).get("jobs") or []
        if discover and error is None:
            found = _discover(client, entry)
            cached = {
                "provider": found[0] if found else None,
                "token": found[1] if found else None,
                "via": found[3] if found else None,
                "checkedAt": now,
            }
            provider = cached["provider"]
            token = cached["token"]
            jobs = found[2] if found else []
        elif known:
            cached = {
                "provider": provider,
                "token": token,
                "via": cached.get("via"),
                "checkedAt": cached.get("checkedAt") or now,
            }
        else:
            cached = cached or {"provider": None, "token": None, "via": None, "checkedAt": now}
            if not cached.get("checkedAt"):
                cached["checkedAt"] = now

        restored = bool(jobs and isinstance(jobs[0], dict) and jobs[0].get("sourceId") == "company")
        if restored:
            normalised = jobs
            for job in normalised:
                if not job.get("workType"):
                    annotate_job(job)
        else:
            normalised = [_normalise_company_job(job, entry["name"]) for job in jobs]
            normalised = [job for job in normalised if job.get("title") and job.get("applyUrl") and not scam_reason(job)]
        normalised.sort(key=lambda job: job.get("postedAt") or "", reverse=True)
        normalised.sort(key=lambda job: job.get("workplace") != "remote")
        prior = previous_jobs.get(slug) or {}
        if error and prior:
            remote_count = prior.get("remoteRoles") or 0
            open_roles = prior.get("openRoles") or len(normalised)
        else:
            remote_count = sum(1 for job in normalised if job.get("workplace") == "remote")
            open_roles = len(normalised)
        shown = sorted(normalised, key=audience_key)[:40]
        feed_status = "none"
        if provider:
            feed_status = "stale" if error else "ok"
        failure = {"company": entry["name"], "provider": provider, "error": error} if error else None
        record = {
            "provider": provider,
            "status": feed_status,
            "openRoles": open_roles,
            "remoteRoles": remote_count,
            "shown": len(shown),
            "truncated": open_roles > len(shown),
            "error": error,
            "jobs": shown,
            "allRemote": [job for job in normalised if job.get("workType") == "remote"][:25],
            "feedJobs": select_company_feed(normalised),
        }
        row = {
            "id": slug,
            "name": entry["name"],
            "description": entry.get("description") or "",
            "careersUrl": entry["url"],
            "linkStatus": entry.get("linkStatus") or "unknown",
            "provider": provider,
            "feedStatus": feed_status,
            "openRoles": open_roles,
            "remoteRoles": remote_count,
        }
        return row, cached, failure, record

    index = []
    failures = []

    def safe(entry: dict):
        try:
            result = work(entry)
        except Exception as err:
            slug = entry["id"]
            prior = previous_jobs.get(slug) or {}
            record = {
                "provider": (ats_map.get(slug) or {}).get("provider"),
                "status": "stale" if prior else "none",
                "openRoles": prior.get("openRoles") or 0,
                "remoteRoles": prior.get("remoteRoles") or 0,
                "shown": len(prior.get("jobs") or []),
                "truncated": False,
                "error": str(err)[:240],
                "jobs": prior.get("jobs") or [],
                "allRemote": [job for job in (prior.get("jobs") or []) if job.get("workplace") == "remote"][:25],
            }
            row = {
                "id": slug,
                "name": entry["name"],
                "description": entry.get("description") or "",
                "careersUrl": entry["url"],
                "linkStatus": entry.get("linkStatus") or "unknown",
                "provider": record["provider"],
                "feedStatus": record["status"],
                "openRoles": record["openRoles"],
                "remoteRoles": record["remoteRoles"],
            }
            cached = ats_map.get(slug) or {"provider": None, "token": None, "via": None, "checkedAt": now}
            failure = {"company": entry["name"], "provider": record["provider"], "error": record["error"]}
            result = (row, cached, failure, record)
        with lock:
            done["n"] += 1
            if done["n"] % 40 == 0 or done["n"] == len(entries):
                print(f"  companies {done['n']}/{len(entries)}", flush=True)
        return result

    with ThreadPoolExecutor(max_workers=8) as pool:
        for entry, result in zip(entries, pool.map(safe, entries)):
            row, cached, failure, record = result
            ats_map[entry["id"]] = cached
            entry["feed"] = record
            index.append(row)
            if failure:
                failures.append(failure)
    return index, ats_map, failures


def _discover(client: PoliteClient, entry: dict):
    detected = detect_from_url(entry["url"])
    if detected and detected[0] in (*PROVIDERS, "personio"):
        try:
            jobs = fetch_provider_jobs(client, detected[0], detected[1])
            return (detected[0], detected[1], jobs, "url")
        except LookupError:
            pass
        except Exception:
            pass
    probed = probe_slugs(client, entry["name"])
    if probed and (probed[2] or probed[0]):
        # Prefer a board that actually lists roles when several respond.
        if probed[2]:
            return (probed[0], probed[1], probed[2], "slug")
    sniffed = _sniff_page(client, entry["url"])
    if sniffed:
        try:
            jobs = fetch_provider_jobs(client, sniffed[0], sniffed[1])
            return (sniffed[0], sniffed[1], jobs, "page")
        except Exception:
            return None
    if probed:
        return (probed[0], probed[1], probed[2], "slug")
    return None


def _sniff_page(client: PoliteClient, url: str):
    """Trust a redirect onto a public ATS. Ignore tokens buried in page HTML."""
    _status, _headers, _body, final = client.get(url, timeout=8, limit=40_000, accept="text/html")
    detected = detect_from_url(final or "")
    if detected and detected[0] in (*PROVIDERS, "personio") and detected[0] != "unsupported-workday":
        if (urlparse(final).hostname or "") != (urlparse(url).hostname or ""):
            return detected
    return None


def _stale(checked_at: str | None, days: int) -> bool:
    if not checked_at:
        return True
    try:
        then = datetime.strptime(checked_at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    return (datetime.now(timezone.utc) - then).days >= days


def _normalise_company_job(job: dict, company: str) -> dict:
    location = clean_location(job.get("location") or "")
    workplace = job.get("workplace") or "unspecified"
    text = f"{job.get('title') or ''} {job.get('department') or ''}"
    clean_title = " ".join((job.get("title") or "").split())
    level, level_from = classify_level(clean_title, job.get("summary") or "", job.get("sourceLevel") or "")
    from rwh.curated import asks_three_plus_years
    result = {
        "title": clean_title,
        "company": company,
        "applyUrl": job.get("applyUrl") or "",
        "postedAt": to_iso(job.get("postedAt")),
        "location": location or "Location not listed",
        "regions": regions_from_text(location),
        "category": classify(clean_title, f"{job.get('department') or ''} {job.get('summary') or ''}"),
        "level": level,
        "levelFrom": level_from,
        "yearsBlock": asks_three_plus_years(f"{clean_title}\n{job.get('summary') or ''}"),
        "snippet": snippet(job.get("summary") or ""),
        "salary": None,
        "workplace": workplace,
        "sourceId": "company",
        "sourceName": company,
        "tier": "employer",
        "provider": job.get("provider"),
        "summary": job.get("summary") or "",
    }
    annotate_job(result)
    result.pop("summary", None)
    return result


def sync_extra_employers(client: PoliteClient, specs: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Fetch a short verified list of extra employers. Failures are logged and skipped."""
    entries = []
    index = []
    failures = []
    for spec in specs:
        try:
            raw = fetch_provider_jobs(client, spec["provider"], spec["token"])
        except Exception as err:
            failures.append({"company": spec["name"], "provider": spec["provider"], "error": str(err)[:200]})
            continue
        normalised = [
            _normalise_company_job(job, spec["name"])
            for job in raw
            if job.get("title") and job.get("applyUrl")
        ]
        # The company name is added during normalisation. Check scams after that.
        normalised = [job for job in normalised if employer_allowed(spec["name"]) and not scam_reason(job)]
        normalised.sort(key=lambda job: job.get("postedAt") or "", reverse=True)
        remote_count = sum(1 for job in normalised if job.get("workType") == "remote")
        shown = sorted(normalised, key=audience_key)[:40]
        record = {
            "provider": spec["provider"],
            "status": "ok",
            "openRoles": len(normalised),
            "remoteRoles": remote_count,
            "shown": len(shown),
            "truncated": len(normalised) > len(shown),
            "error": None,
            "jobs": shown,
            "feedJobs": select_company_feed(normalised),
        }
        entry = {
            "id": spec["id"],
            "name": spec["name"],
            "description": spec.get("description") or "",
            "url": spec["url"],
            "linkStatus": "unknown",
            "feed": record,
        }
        row = {
            "id": spec["id"],
            "name": spec["name"],
            "description": spec.get("description") or "",
            "careersUrl": spec["url"],
            "linkStatus": "unknown",
            "provider": spec["provider"],
            "feedStatus": "ok",
            "openRoles": len(normalised),
            "remoteRoles": remote_count,
        }
        entries.append(entry)
        index.append(row)
    return entries, index, failures


def _raise_for_status(status: int, provider: str, token: str) -> None:
    if status == 404:
        raise LookupError(f"{provider} {token} not found")
    if status != 200:
        raise RuntimeError(f"{provider} {token} HTTP {status}")


def _greenhouse(client: PoliteClient, token: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true",
        timeout=45,
        limit=16_000_000,
        accept="application/json",
    )
    _raise_for_status(status, "greenhouse", token)
    payload = json.loads(body)
    jobs = []
    for row in payload.get("jobs") or []:
        location = ((row.get("location") or {}).get("name") or "").strip()
        jobs.append(
            {
                "title": row.get("title") or "",
                "applyUrl": row.get("absolute_url") or "",
                "postedAt": row.get("updated_at"),
                "location": location,
                "workplace": _workplace_from_location(location),
                "department": "",
                "summary": _plain_excerpt(row.get("content"), 4000),
                "provider": "Greenhouse",
            }
        )
    return jobs


def _lever(client: PoliteClient, token: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        f"https://api.lever.co/v0/postings/{token}?mode=json",
        timeout=30,
        limit=8_000_000,
        accept="application/json",
    )
    _raise_for_status(status, "lever", token)
    payload = json.loads(body)
    if not isinstance(payload, list):
        raise LookupError(f"lever {token} unexpected payload")
    jobs = []
    for row in payload:
        categories = row.get("categories") or {}
        location = categories.get("location") or ""
        if isinstance(location, list):
            location = ", ".join(str(part) for part in location)
        workplace = (row.get("workplaceType") or "").lower()
        if workplace == "remote":
            place = "remote"
        elif workplace == "hybrid":
            place = "hybrid"
        elif workplace in {"on-site", "onsite"}:
            place = "onsite"
        else:
            place = _workplace_from_location(str(location))
        jobs.append(
            {
                "title": row.get("text") or "",
                "applyUrl": row.get("hostedUrl") or row.get("applyUrl") or "",
                "postedAt": row.get("createdAt"),
                "location": str(location),
                "workplace": place,
                "department": categories.get("team") or "",
                "summary": _plain_excerpt(row.get("descriptionPlain") or row.get("description")),
                "provider": "Lever",
            }
        )
    return jobs


def _ashby(client: PoliteClient, token: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        f"https://api.ashbyhq.com/posting-api/job-board/{token}",
        timeout=30,
        limit=8_000_000,
        accept="application/json",
    )
    _raise_for_status(status, "ashby", token)
    payload = json.loads(body)
    if "jobs" not in payload:
        raise LookupError(f"ashby {token} unexpected payload")
    jobs = []
    for row in payload.get("jobs") or []:
        if row.get("isListed") is False:
            continue
        location = row.get("location") or ""
        workplace_type = (row.get("workplaceType") or "").lower()
        if row.get("isRemote") or workplace_type == "remote":
            place = "remote"
        elif workplace_type == "hybrid":
            place = "hybrid"
        else:
            place = _workplace_from_location(str(location))
        jobs.append(
            {
                "title": row.get("title") or "",
                "applyUrl": row.get("jobUrl") or row.get("applyUrl") or "",
                "postedAt": row.get("publishedAt"),
                "location": str(location),
                "workplace": place,
                "department": row.get("department") or "",
                "summary": _plain_excerpt(row.get("descriptionPlain") or row.get("descriptionHtml")),
                "provider": "Ashby",
            }
        )
    return jobs


def _workable(client: PoliteClient, token: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        f"https://apply.workable.com/api/v1/widget/accounts/{token}",
        timeout=30,
        accept="application/json",
    )
    _raise_for_status(status, "workable", token)
    payload = json.loads(body)
    if "jobs" not in payload and "name" not in payload:
        raise LookupError(f"workable {token} unexpected payload")
    return _workable_jobs(payload)


def _workable_jobs(payload: dict) -> list[dict]:
    jobs = []
    for row in payload.get("jobs") or []:
        location = _workable_location(row)
        tele = row.get("telecommuting")
        if tele is True:
            place = "remote"
        else:
            place = _workplace_from_location(location)
        jobs.append(
            {
                "title": row.get("title") or "",
                "applyUrl": row.get("url") or row.get("shortlink") or "",
                "postedAt": row.get("created_at") or row.get("published_on"),
                "location": location,
                "workplace": place,
                "department": row.get("department") or "",
                "summary": _plain_excerpt(row.get("description") or "", 4000),
                "provider": "Workable",
            }
        )
    return jobs


def _breezy(client: PoliteClient, token: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        f"https://{token}.breezy.hr/json",
        timeout=25,
        accept="application/json",
    )
    _raise_for_status(status, "breezy", token)
    payload = json.loads(body)
    if not isinstance(payload, list):
        raise LookupError(f"breezy {token} unexpected payload")
    jobs = []
    for row in payload:
        location = _location_text(row.get("location") or row.get("locations"))
        remote_flag = False
        loc = row.get("location")
        if isinstance(loc, dict) and (loc.get("is_remote") or loc.get("remote")):
            remote_flag = True
        place = "remote" if remote_flag else _workplace_from_location(location)
        jobs.append(
            {
                "title": row.get("name") or "",
                "applyUrl": row.get("url") or "",
                "postedAt": row.get("published_date"),
                "location": location,
                "workplace": place,
                "department": row.get("department") or "",
                "summary": _plain_excerpt(row.get("description") or "", 4000),
                "provider": "Breezy",
            }
        )
    return jobs


def _smartrecruiters(client: PoliteClient, token: str) -> list[dict]:
    jobs = []
    offset = 0
    total = None
    while offset < 1000:
        status, _headers, body, _final = client.get(
            f"https://api.smartrecruiters.com/v1/companies/{token}/postings?limit=100&offset={offset}",
            timeout=25,
            accept="application/json",
        )
        _raise_for_status(status, "smartrecruiters", token)
        payload = json.loads(body)
        if "content" not in payload:
            raise LookupError(f"smartrecruiters {token} unexpected payload")
        total = payload.get("totalFound") or 0
        content = payload.get("content") or []
        if not content:
            break
        for row in content:
            location = _location_text(row.get("location"))
            remote_flag = False
            loc = row.get("location")
            if isinstance(loc, dict) and loc.get("remote") is True:
                remote_flag = True
            place = "remote" if remote_flag else _workplace_from_location(location)
            posting_id = row.get("id") or ""
            url = f"https://jobs.smartrecruiters.com/{token}/{posting_id}" if posting_id else ""
            jobs.append(
                {
                    "title": row.get("name") or "",
                    "applyUrl": url,
                    "postedAt": row.get("releasedDate"),
                    "location": location,
                    "workplace": place,
                    "department": ((row.get("department") or {}).get("label") if isinstance(row.get("department"), dict) else "") or "",
                    "summary": "",
                    "provider": "SmartRecruiters",
                }
            )
        offset += len(content)
        if total is not None and offset >= total:
            break
    return jobs


def _recruitee(client: PoliteClient, token: str) -> list[dict]:
    status, _headers, body, _final = client.get(
        f"https://{token}.recruitee.com/api/offers/",
        timeout=25,
        accept="application/json",
    )
    _raise_for_status(status, "recruitee", token)
    payload = json.loads(body)
    offers = payload.get("offers")
    if offers is None:
        raise LookupError(f"recruitee {token} unexpected payload")
    jobs = []
    for row in offers:
        location = _location_text(row.get("location") or row.get("city") or row.get("country"))
        place = "remote" if row.get("remote") else _workplace_from_location(location)
        jobs.append(
            {
                "title": row.get("title") or "",
                "applyUrl": row.get("careers_url") or "",
                "postedAt": row.get("published_at") or row.get("created_at"),
                "location": location,
                "workplace": place,
                "department": row.get("department") or "",
                "summary": _plain_excerpt(row.get("description") or row.get("requirements") or "", 4000),
                "provider": "Recruitee",
            }
        )
    return jobs


def _personio(client: PoliteClient, base: str) -> list[dict]:
    xml_url = base.rstrip("/") + "/xml"
    status, _headers, body, _final = client.get(xml_url, timeout=25, accept="application/xml, text/xml")
    _raise_for_status(status, "personio", base)
    try:
        root = ET.fromstring(body)
    except ET.ParseError as err:
        raise RuntimeError(f"personio XML {err}") from err
    jobs = []
    for position in root.findall(".//position"):
        title = (position.findtext("name") or "").strip()
        office = (position.findtext("office") or "").strip()
        link = ""
        for tag in ("url", "jobDescriptions"):
            if position.findtext(tag):
                link = position.findtext(tag) or ""
                break
        # Personio XML uses <id> and a constructed URL is unreliable. Prefer an absolute link in the document.
        for element in position.iter():
            if element.text and element.text.startswith("http") and "personio" in element.text:
                link = element.text.strip()
                break
        place = _workplace_from_location(office)
        jobs.append(
            {
                "title": title,
                "applyUrl": link or base,
                "postedAt": position.findtext("createdAt"),
                "location": office,
                "workplace": place,
                "department": (position.findtext("department") or "").strip(),
                "summary": "",
                "provider": "Personio",
            }
        )
    return jobs


def _plain_excerpt(value, limit: int = 4000) -> str:
    text = snippet(value or "", limit)
    if text.endswith("…") and len(text) > limit - 5:
        return text[:-1].rstrip()
    return text


def _workplace_from_location(location: str) -> str:
    text = (location or "").lower()
    if re.search(r"\bhybrid\b", text):
        return "hybrid"
    has_remote = re.search(r"\b(remote|anywhere|worldwide|work from home|distributed)\b", text)
    if has_remote:
        # "London or Remote" is a choice of office or home, not a worldwide remote role.
        office = re.sub(r"\b(remote|anywhere|worldwide|work from home|distributed)\b", " ", text)
        office = re.sub(r"\b(uk|u\.k\.|united kingdom)\b", " ", office)
        if re.search(r"\b(or|/)\s*remote\b|\bremote\s*(or|/)\b", text) and re.search(r"[a-z]", office):
            return "hybrid"
        return "remote"
    if text.strip():
        return "onsite"
    return "unspecified"


def _workable_location(row: dict) -> str:
    parts = []
    for key in ("city", "state", "country"):
        item = row.get(key)
        if isinstance(item, str) and item.strip():
            parts.append(item.strip())
    extra = _location_text(row.get("locations") or row.get("location"))
    if extra:
        parts.append(extra)
    return ", ".join(dict.fromkeys(parts))


def _location_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        parts = [_location_text(item) for item in value]
        return "; ".join(part for part in parts if part)
    if isinstance(value, dict):
        parts = []
        codes = {
            "kw": "Kuwait",
            "ae": "United Arab Emirates",
            "sa": "Saudi Arabia",
            "qa": "Qatar",
            "ng": "Nigeria",
            "gb": "United Kingdom",
            "uk": "United Kingdom",
        }
        for key in ("name", "city", "region", "state", "country", "countryCode", "location"):
            item = value.get(key)
            if isinstance(item, str) and item.strip():
                text = item.strip()
                parts.append(codes.get(text.lower(), text))
        return ", ".join(dict.fromkeys(parts))
    return str(value)
