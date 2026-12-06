"""Target countries, work type, and visa-sponsorship signals.

Add a country by appending one entry to COUNTRIES. Patterns are matched
against the job's location text only.
"""

from __future__ import annotations

import re

COUNTRIES = [
    {
        "code": "gb",
        "name": "United Kingdom",
        "patterns": [
            r"\b(uk|u\.k\.|united kingdom|great britain|scotland|northern ireland)\b",
            r"(?<!new )\bengland\b",
            r"(?<!south )\bwales\b",
            r"\blondon\b(?!\s*,\s*ontario\b)",
        ],
    },
    {
        "code": "kw",
        "name": "Kuwait",
        "patterns": [r"\bkuwait\b"],
    },
    {
        "code": "sa",
        "name": "Saudi Arabia",
        "patterns": [r"\b(saudi arabia|saudi|riyadh|jeddah|ksa)\b"],
    },
    {
        "code": "ae",
        "name": "United Arab Emirates",
        "patterns": [r"\b(united arab emirates|u\.a\.e\.|uae|dubai|abu dhabi)\b"],
    },
    {
        "code": "qa",
        "name": "Qatar",
        "patterns": [r"\b(qatar|doha)\b"],
    },
    {
        "code": "ng",
        "name": "Nigeria",
        "patterns": [r"\b(nigeria|lagos|abuja)\b"],
    },
]

COUNTRY_CODES = [item["code"] for item in COUNTRIES]
COUNTRY_NAMES = {item["code"]: item["name"] for item in COUNTRIES}
GULF = {"kw", "sa", "ae", "qa"}

# Employers with a verified public ATS board, added beside the curated list.
EXTRA_EMPLOYERS = [
    {"id": "monzo", "name": "Monzo", "provider": "greenhouse", "token": "monzo", "url": "https://monzo.com/careers", "description": "UK digital bank."},
    {"id": "deliveroo", "name": "Deliveroo", "provider": "greenhouse", "token": "deliveroo", "url": "https://careers.deliveroo.co.uk/", "description": "UK-founded delivery company."},
    {"id": "careem", "name": "Careem", "provider": "greenhouse", "token": "careem", "url": "https://www.careem.com/careers", "description": "Ride-hailing company based in Dubai."},
    {"id": "moniepoint", "name": "Moniepoint", "provider": "greenhouse", "token": "moniepoint", "url": "https://moniepoint.com/careers", "description": "Nigerian business-banking company."},
    {"id": "gocardless", "name": "GoCardless", "provider": "greenhouse", "token": "gocardless", "url": "https://gocardless.com/careers", "description": "UK payments company."},
    {"id": "andela", "name": "Andela", "provider": "ashby", "token": "andela", "url": "https://www.andela.com/careers", "description": "Engineering talent company with a UK presence."},
    {"id": "kuda", "name": "Kuda", "provider": "workable", "token": "kuda", "url": "https://www.kuda.com/careers", "description": "Nigerian digital bank."},
    {"id": "tide", "name": "Tide", "provider": "greenhouse", "token": "tide", "url": "https://www.tide.co/careers/", "description": "UK business bank, with audit, finance, and payroll roles."},
    {"id": "capital-on-tap", "name": "Capital on Tap", "provider": "greenhouse", "token": "capitalontap", "url": "https://www.capitalontap.com/en/careers/", "description": "UK business-credit company, including tax and finance roles."},
    {"id": "clearbank", "name": "ClearBank", "provider": "ashby", "token": "clearbank", "url": "https://www.clear.bank/careers", "description": "UK clearing bank, including financial control and accounting roles."},
    {"id": "form3", "name": "Form3", "provider": "greenhouse", "token": "form3", "url": "https://www.form3.tech/careers", "description": "UK payments company."},
    {"id": "fairmoney", "name": "FairMoney", "provider": "workable", "token": "fairmoney", "url": "https://fairmoney.io/careers", "description": "Nigerian digital lender, with analytics and operations roles in Lagos."},
]

# Boards without a feed we are allowed to copy. Shown as links only.
COUNTRY_BOARDS = [
    {"name": "Reed", "url": "https://www.reed.co.uk/", "description": "Major UK job board. Live listings are copied when a Reed API key is set. Employers post the ads.", "place": "United Kingdom"},
    {"name": "Adzuna", "url": "https://www.adzuna.co.uk/", "description": "UK job search. Not copied: it republishes ads from other sites.", "place": "United Kingdom"},
    {"name": "Find a job", "url": "https://findajob.dwp.gov.uk/", "description": "UK government job search. No public feed for republishing listings was found.", "place": "United Kingdom"},
    {"name": "Jooble UK", "url": "https://uk.jooble.org/", "description": "Job search that covers the UK. Not copied: it republishes ads from other sites.", "place": "United Kingdom"},
    {"name": "Bayt", "url": "https://www.bayt.com/", "description": "Large Gulf job board. No sanctioned public jobs feed was found, so it stays a link.", "place": "Gulf"},
    {"name": "GulfTalent", "url": "https://www.gulftalent.com/", "description": "Gulf job board. No sanctioned public jobs feed was found.", "place": "Gulf"},
    {"name": "Naukrigulf", "url": "https://www.naukrigulf.com/", "description": "Gulf job board. No sanctioned public jobs feed was found.", "place": "Gulf"},
    {"name": "Jooble UAE", "url": "https://ae.jooble.org/", "description": "Job search for the UAE. Not copied: it republishes ads from other sites.", "place": "United Arab Emirates"},
    {"name": "Jooble Saudi Arabia", "url": "https://sa.jooble.org/", "description": "Job search for Saudi Arabia. Not copied: it republishes ads from other sites.", "place": "Saudi Arabia"},
    {"name": "Jooble Qatar", "url": "https://qa.jooble.org/", "description": "Job search for Qatar. Not copied: it republishes ads from other sites.", "place": "Qatar"},
    {"name": "Jooble Kuwait", "url": "https://kw.jooble.org/", "description": "Job search for Kuwait. Not copied: it republishes ads from other sites.", "place": "Kuwait"},
    {"name": "Jobberman", "url": "https://www.jobberman.com/", "description": "Nigerian job board. No sanctioned public jobs feed was found.", "place": "Nigeria"},
    {"name": "MyJobMag", "url": "https://www.myjobmag.com/", "description": "Nigerian job board. No sanctioned public jobs feed was found.", "place": "Nigeria"},
    {"name": "Jooble Nigeria", "url": "https://ng.jooble.org/", "description": "Job search for Nigeria. Not copied: it republishes ads from other sites.", "place": "Nigeria"},
]

_YES = re.compile(
    r"visa sponsorship|sponsor(?:s|ing|ed)? (?:a |the |your )?visa|we sponsor|sponsorship (?:is )?available|"
    r"will sponsor|can sponsor|skilled worker visa|certificate of sponsorship|"
    r"relocation and visa|visa support|sponsorship offered",
    re.I,
)
_NO = re.compile(
    r"no (?:visa )?sponsorship|"
    r"(?:cannot|can(?:not|'t)|unable to|do not|does not|will not|won't|don't) (?:offer |provide |give )?(?:a |the |visa )?sponsor|"
    r"not offer(?:ing)? (?:visa )?sponsorship|"
    r"sponsorship (?:is |will )?not (?:be )?(?:available|offered|provided)|"
    r"without (?:the need for )?sponsorship|"
    r"uk nationals only|british citizens only|citizens only|local nationals only|"
    r"must already have the right to work|existing right to work",
    re.I,
)


def location_countries(location: str) -> list[str]:
    text = (location or "").lower()
    found = []
    for country in COUNTRIES:
        if any(re.search(pattern, text) for pattern in country["patterns"]):
            found.append(country["code"])
    return found


def countries_for(location: str, regions: list[str] | None, work_type: str) -> list[str]:
    found = location_countries(location)
    region_list = regions or []
    text = (location or "").lower()
    worldwide = "Worldwide" in region_list or bool(re.search(r"\b(worldwide|anywhere|work from anywhere)\b", text))
    if work_type == "remote" and worldwide:
        return list(COUNTRY_CODES)
    if work_type == "remote" and "United Kingdom" in region_list and "gb" not in found:
        found.append("gb")
    return found


def work_type_for(workplace: str) -> str:
    if workplace == "hybrid":
        return "hybrid"
    if workplace == "remote":
        return "remote"
    return "onsite"


def sponsorship_from_text(text: str) -> str:
    """yes, no, or unknown. Explicit refusal wins over a positive phrase."""
    blob = text or ""
    if _NO.search(blob):
        return "no"
    if _YES.search(blob):
        return "yes"
    return "unknown"


def annotate_job(job: dict) -> dict:
    work_type = work_type_for(job.get("workplace") or job.get("workType") or "")
    location = job.get("location") or ""
    summary = job.get("summary") or job.get("snippet") or ""
    countries = countries_for(location, job.get("regions"), work_type)
    # A Gulf note means the posting is in the Gulf, not a world list that happens to name Dubai.
    located = set(location_countries(location))
    sponsorship = sponsorship_from_text(f"{job.get('title') or ''}\n{summary}")
    job["workType"] = work_type
    job["countries"] = countries
    job["sponsorship"] = sponsorship
    job["ukSponsor"] = bool(job.get("ukSponsor"))
    job["gulfNote"] = bool(located & GULF) and not (located - GULF)
    return job


def prefer_entry(jobs: list[dict]) -> list[dict]:
    """Keep internships and graduate roles ahead of later postings."""
    entry = []
    rest = []
    for job in jobs:
        if job.get("level") in {"internship", "entry"}:
            entry.append(job)
        else:
            rest.append(job)
    return entry + rest


def _take(jobs: list[dict], limit: int) -> list[dict]:
    from rwh.credibility import audience_key

    chosen = []
    seen = set()
    for job in sorted(jobs, key=audience_key):
        url = job.get("applyUrl")
        if not url or url in seen:
            continue
        seen.add(url)
        chosen.append(job)
        if len(chosen) >= limit:
            break
    return chosen


def select_company_feed(jobs: list[dict]) -> list[dict]:
    """Audience roles come first. A short sample of other roles stays with them."""
    remote = [job for job in jobs if job.get("workType") == "remote"]
    local = [
        job for job in jobs
        if job.get("workType") in {"hybrid", "onsite"} and job.get("countries")
    ]
    return _take(remote, 20) + _take(local, 24)
