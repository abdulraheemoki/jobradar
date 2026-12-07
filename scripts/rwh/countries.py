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
    {"id": "delivery-hero", "name": "Delivery Hero", "provider": "smartrecruiters", "token": "deliveryhero", "url": "https://careers.deliveryhero.com/", "description": "Parent of Talabat. Public SmartRecruiters board, including Kuwait, Qatar, the UAE and Saudi Arabia."},
    {"id": "tamara", "name": "Tamara", "provider": "greenhouse", "token": "tamara", "url": "https://www.tamara.co/", "description": "Gulf consumer-finance company, with roles in Riyadh and Dubai."},
    {"id": "aldar", "name": "Aldar", "provider": "lever", "token": "aldar", "url": "https://www.aldar.com/careers", "description": "Abu Dhabi developer. Roles come from its Lever board."},
    {"id": "legal-and-general", "name": "Legal & General", "provider": "smartrecruiters", "token": "legalandgeneral", "url": "https://www.legalandgeneral.com/careers/", "description": "UK insurer, including a graduate programme."},
    {"id": "auto-trader", "name": "Auto Trader", "provider": "greenhouse", "token": "autotrader", "url": "https://www.autotrader.co.uk/jobs", "description": "UK marketplace. Roles come from its Greenhouse board."},
    {"id": "palmpay", "name": "PalmPay", "provider": "smartrecruiters", "token": "palmpay", "url": "https://www.palmpay.com/", "description": "Nigerian payments company."},
    {"id": "wise", "name": "Wise", "provider": "smartrecruiters", "token": "wise", "url": "https://wise.com/careers", "description": "UK payments company. The SmartRecruiters board, not the unrelated greenhouse slug."},
]

# Boards without a feed we are allowed to copy. Shown as links only.
COUNTRY_BOARDS = [
    {"name": "Reed", "url": "https://www.reed.co.uk/", "description": "Major UK job board. Live listings are copied when a Reed API key is set. Employers post the ads.", "place": "United Kingdom"},
    {"name": "Adzuna", "url": "https://www.adzuna.co.uk/", "description": "UK job search. Copied only with an Adzuna key, and only when the advertiser is named. Badged as an aggregator.", "place": "United Kingdom"},
    {"name": "Find a job", "url": "https://findajob.dwp.gov.uk/", "description": "UK government job search. No public feed for republishing listings was found.", "place": "United Kingdom"},
    {"name": "Jooble UK", "url": "https://uk.jooble.org/", "description": "Copied only with that country's Jooble key, and only when the advertiser is named. Badged as an aggregator.", "place": "United Kingdom"},
    {"name": "Bayt", "url": "https://www.bayt.com/", "description": "Large Gulf job board. No sanctioned public jobs feed was found, so it stays a link.", "place": "Gulf"},
    {"name": "GulfTalent", "url": "https://www.gulftalent.com/", "description": "Gulf job board. No sanctioned public jobs feed was found.", "place": "Gulf"},
    {"name": "Naukrigulf", "url": "https://www.naukrigulf.com/", "description": "Gulf job board. No sanctioned public jobs feed was found.", "place": "Gulf"},
    {"name": "Jooble UAE", "url": "https://ae.jooble.org/", "description": "Copied only with the UAE Jooble key, and only when the advertiser is named.", "place": "United Arab Emirates"},
    {"name": "Jooble Saudi Arabia", "url": "https://sa.jooble.org/", "description": "Copied only with the Saudi Arabia Jooble key, and only when the advertiser is named.", "place": "Saudi Arabia"},
    {"name": "Jooble Qatar", "url": "https://qa.jooble.org/", "description": "Copied only with the Qatar Jooble key, and only when the advertiser is named.", "place": "Qatar"},
    {"name": "Jooble Kuwait", "url": "https://kw.jooble.org/", "description": "Copied only with the Kuwait Jooble key, and only when the advertiser is named.", "place": "Kuwait"},
    {"name": "Jobberman", "url": "https://www.jobberman.com/", "description": "Nigerian job board. No sanctioned public jobs feed was found.", "place": "Nigeria"},
    {"name": "MyJobMag", "url": "https://www.myjobmag.com/", "description": "Nigerian job board. No sanctioned public jobs feed was found.", "place": "Nigeria"},
    {"name": "Jooble Nigeria", "url": "https://ng.jooble.org/", "description": "Copied only with the Nigeria Jooble key, and only when the advertiser is named.", "place": "Nigeria"},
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
    """Keep a capped set of roles in each target country, then a short sample of the rest."""
    target = set(COUNTRY_CODES)

    def local_here(job: dict) -> bool:
        return job.get("workType") in {"hybrid", "onsite"} and bool(set(job.get("countries") or []) & target)

    here = [job for job in jobs if local_here(job)]
    buckets = {code: [] for code in COUNTRY_CODES}
    for job in here:
        for code in job.get("countries") or []:
            if code in buckets:
                buckets[code].append(job)
    chosen = []
    seen = set()
    for code in COUNTRY_CODES:
        for job in _take(buckets[code], 25):
            url = job.get("applyUrl")
            if url and url not in seen:
                seen.add(url)
                chosen.append(job)
    remote = [job for job in jobs if job.get("workType") == "remote" and job.get("applyUrl") not in seen]
    return chosen + _take(remote, 12)
