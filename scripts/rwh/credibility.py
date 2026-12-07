"""Which sources are copied, and which are left as links.

A live job has to come from an official portal, an established employer's own
career site, or a short list of moderated boards. Everything else stays in the
directory.
"""

from __future__ import annotations

import re

TIERS = ("official", "employer", "trusted", "aggregator")
TIER_LABEL = {
    "official": "Official",
    "employer": "Employer direct",
    "trusted": "Trusted board",
    "aggregator": "Aggregator, verified advertiser",
}

# Professions the curated pages and the employer caps prefer.
AUDIENCE = ("hr", "marketing", "sales", "finance", "data", "education", "admin")

# A trusted board has to be well known in its country, run by a real company,
# and moderated. A qualifying entry-level role from a curated board can appear
# on the entry-level pages. Anything less certain stays a directory link.
BOARDS = [
    {
        "id": "wwr",
        "name": "We Work Remotely",
        "tier": "trusted",
        "curated": True,
        "places": ["remote"],
        "why": "The established remote board. A real company runs it, employers pay to post, and listings are reviewed by hand. The programming-only feed is not copied.",
    },
    {
        "id": "reed",
        "name": "Reed",
        "tier": "trusted",
        "curated": True,
        "places": ["gb"],
        "why": "One of the UK's established job boards, run by the Reed recruitment company. Employers post the ads. Copied only when the Reed jobseeker API key is set.",
    },
]

# Boards and aggregators that are not copied, even if a key is present.
DROPPED_FEEDS = [
    {
        "id": "remotive",
        "name": "Remotive",
        "why": "A real remote board with an API, but smaller and less established than We Work Remotely, and not a well-known board in the UK, the Gulf, or Nigeria. Left as a directory link.",
    },
    {
        "id": "remoteok",
        "name": "Remote OK",
        "why": "Weakly moderated, with a lot of crypto and low-quality ads.",
    },
    {
        "id": "workingnomads",
        "name": "Working Nomads",
        "why": "Republishes roles from other boards rather than posting them itself.",
    },
    {
        "id": "jobicy",
        "name": "Jobicy",
        "why": "A thin aggregator, and its seniority labels are not reliable.",
    },
    {
        "id": "himalayas",
        "name": "Himalayas",
        "why": "An aggregator-style feed that republishes roles and adds location noise.",
    },
    {
        "id": "arbeitnow",
        "name": "Arbeitnow",
        "why": "An aggregator, mostly developer roles, not reviewed for this audience.",
    },
    {
        "id": "wwr-programming",
        "name": "We Work Remotely programming",
        "why": "A developer-only feed. The other We Work Remotely categories are still copied.",
    },
]

# Established employers with a public career-site feed. Names match the
# company on the posting, not a board that happens to carry the same word.
EMPLOYERS = [
    {"name": "Monzo", "places": ["gb"], "why": "UK bank. Roles come from Monzo's own Greenhouse board."},
    {"name": "Deliveroo", "places": ["gb"], "why": "UK company. Roles come from Deliveroo's own Greenhouse board, including London jobs."},
    {"name": "GoCardless", "places": ["gb"], "why": "UK payments company. Roles come from GoCardless's own Greenhouse board."},
    {"name": "Tide", "places": ["gb"], "why": "UK business bank, with finance and payroll roles on its own Greenhouse board."},
    {"name": "Capital on Tap", "places": ["gb"], "why": "UK business-credit company. Roles come from its own Greenhouse board."},
    {"name": "ClearBank", "places": ["gb"], "why": "UK clearing bank, including accounting roles on its own Ashby board."},
    {"name": "Form3", "places": ["gb"], "why": "UK payments company. Roles come from Form3's own Greenhouse board."},
    {"name": "Canonical", "places": ["gb", "remote"], "why": "UK company with a public Greenhouse board and graduate schemes."},
    {"name": "Pleo", "places": ["gb"], "why": "Spend-management company used in the UK, with finance roles on its own board."},
    {"name": "Patients Know Best", "places": ["gb"], "why": "UK health company. Roles come from its own career board."},
    {"name": "Careem", "places": ["ae"], "why": "Dubai-based company. Roles come from Careem's own Greenhouse board."},
    {"name": "Delivery Hero", "places": ["ae", "sa", "qa", "kw", "ng"], "why": "Parent of Talabat. Roles come from Delivery Hero's own SmartRecruiters board, including Kuwait City."},
    {"name": "Tamara", "places": ["ae", "sa"], "why": "Gulf consumer-finance company. Roles come from Tamara's own Greenhouse board in Riyadh and Dubai."},
    {"name": "Aldar", "places": ["ae"], "why": "Abu Dhabi developer. Roles come from Aldar's own Lever board."},
    {"name": "Moniepoint", "places": ["ng"], "why": "Nigerian business-banking company. Roles come from its own Greenhouse board."},
    {"name": "Kuda", "places": ["ng"], "why": "Nigerian digital bank. Roles come from Kuda's own Workable board."},
    {"name": "FairMoney", "places": ["ng"], "why": "Nigerian digital lender, with Lagos roles on its own Workable board."},
    {"name": "PalmPay", "places": ["ng"], "why": "Nigerian payments company. Roles come from PalmPay's own SmartRecruiters board."},
    {"name": "Legal & General", "places": ["gb"], "why": "UK insurer, including a graduate programme, on its own SmartRecruiters board."},
    {"name": "Auto Trader", "places": ["gb"], "why": "UK marketplace. Roles come from Auto Trader's own Greenhouse board."},
    {"name": "Wise", "places": ["gb", "remote"], "why": "UK payments company. Roles come from Wise's own SmartRecruiters board, not the unrelated greenhouse slug."},
    {"name": "Andela", "places": ["ng", "remote"], "why": "Founded in Nigeria, with a public Ashby board."},
    {"name": "GitLab", "places": ["remote"], "why": "Established remote company. Roles come from GitLab's own Greenhouse board."},
    {"name": "Automattic", "places": ["remote"], "why": "Established remote company behind WordPress.com. Roles come from its own board."},
    {"name": "Mozilla", "places": ["remote"], "why": "Established non-profit. Roles come from Mozilla's own Greenhouse board."},
    {"name": "Wikimedia", "places": ["remote"], "why": "Established non-profit. Roles come from Wikimedia's own Greenhouse board."},
    {"name": "Stripe", "places": ["remote"], "why": "Established payments company. Roles come from Stripe's own Greenhouse board."},
    {"name": "Square", "places": ["remote"], "why": "Established payments company. Roles come from Square's own board."},
    {"name": "Affirm", "places": ["remote"], "why": "Established consumer-finance company. Roles come from Affirm's own Greenhouse board."},
    {"name": "You Need a Budget", "places": ["remote"], "why": "Established finance product. Roles come from its own board."},
    {"name": "Zapier", "places": ["remote"], "why": "Established remote company. Roles come from Zapier's own board."},
    {"name": "Buffer", "places": ["remote"], "why": "Established remote company. Roles come from Buffer's own board."},
    {"name": "Doist", "places": ["remote"], "why": "Established remote company behind Todoist. Roles come from its own board."},
    {"name": "1Password", "places": ["remote"], "why": "Established company. Roles come from 1Password's own Ashby board."},
    {"name": "Help Scout", "places": ["remote"], "why": "Established support company. Roles come from Help Scout's own board."},
    {"name": "Hotjar", "places": ["remote"], "why": "Established product company. Roles come from Hotjar's own board."},
    {"name": "Toggl", "places": ["remote"], "why": "Established product company. Roles come from Toggl's own board."},
    {"name": "Basecamp", "places": ["remote"], "why": "Established remote company. Roles come from Basecamp's own board."},
    {"name": "DuckDuckGo", "places": ["remote"], "why": "Established company. Roles come from DuckDuckGo's own board."},
    {"name": "GitHub", "places": ["remote"], "why": "Established company. Roles come from GitHub's own board."},
    {"name": "Etsy", "places": ["remote"], "why": "Established marketplace. Roles come from Etsy's own board."},
    {"name": "Red Hat", "places": ["remote"], "why": "Established company. Roles come from Red Hat's own board."},
    {"name": "TED", "places": ["remote"], "why": "Established non-profit. Roles come from TED's own board."},
    {"name": "Coursera", "places": ["remote"], "why": "Established education company. Roles come from Coursera's own Greenhouse board."},
    {"name": "Khan Academy", "places": ["remote"], "why": "Established education non-profit. Roles come from its own Greenhouse board."},
    {"name": "General Assembly", "places": ["remote"], "why": "Established education company. Roles come from its own Greenhouse board."},
    {"name": "Instructure", "places": ["remote"], "why": "Makes Canvas. Roles come from Instructure's own board."},
    {"name": "Articulate", "places": ["remote"], "why": "Established learning-software company. Roles come from its own board."},
    {"name": "Factorial", "places": ["remote"], "why": "Established HR software company. Roles come from Factorial's own board."},
    {"name": "15Five", "places": ["remote"], "why": "Established HR software company. Roles come from 15Five's own board."},
]

# Named so the report can say why these well-known names are not copied.
DROPPED_EMPLOYERS = [
    {"name": "ConsenSys", "why": "Crypto and web3 company."},
    {"name": "Brave", "why": "Crypto and web3 company."},
    {"name": "TRM labs", "why": "Crypto and web3 company."},
]

_TRUSTED_IDS = {board["id"] for board in BOARDS}
_CURATED_IDS = {board["id"] for board in BOARDS if board["curated"]}
AGGREGATOR_IDS = {"adzuna", "jooble"}
_EMPLOYER_KEYS = {}

_FEE = re.compile(
    r"\b(application fee|pay to apply|fee to apply|registration fee|training fee|processing fee|"
    r"pay a fee|deposit required|starter kit)\b",
    re.I,
)
_EARN = re.compile(
    r"\bearn\s+\$?\s?\d[\d,]*\s*(?:a|per|every)\s*(?:day|daily|week)\b|"
    r"\bmake\s+\$?\s?\d[\d,]*\s*(?:a|per)\s*(?:day|week)\b|"
    r"\b\$\s?\d[\d,]*\s*(?:a|per|every)\s*day\b|"
    r"\b(?:daily income|guaranteed income|passive income)\b|\bmlm\b",
    re.I,
)
_WHATSAPP = re.compile(
    r"\bapply (?:only )?via whatsapp\b|\bwhatsapp only\b|\bcontact (?:us )?(?:only )?on whatsapp\b|"
    r"\bsend (?:your )?(?:cv|resume) (?:to|on|via) whatsapp\b|\bwa\.me/",
    re.I,
)
_NO_INTERVIEW = re.compile(
    r"\bno interview(?:s)? (?:required|needed|necessary)\b",
    re.I,
)
_AGENCY_POST = re.compile(
    r"\b(on behalf of (?:our |a |the )?client|our client is hiring|recruitment consultant is seeking)\b",
    re.I,
)
_NO_COMPANY = re.compile(
    r"^(company not listed|confidential|undisclosed|unnamed|n/?a|not disclosed|a company|"
    r"stealth(?: startup)?|private company|anonymous|hiring company|unknown|none|"
    r"a client|our client|private advertiser|unknown employer|undisclosed employer)$",
    re.I,
)


def _norm(name: str) -> str:
    text = (name or "").lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\b(inc|llc|ltd|gmbh|limited|corp|corporation|company|co|the)\b", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _employer_index() -> dict[str, dict]:
    global _EMPLOYER_KEYS
    if not _EMPLOYER_KEYS:
        _EMPLOYER_KEYS = {_norm(item["name"]): item for item in EMPLOYERS}
    return _EMPLOYER_KEYS


def employer_allowed(name: str) -> bool:
    return _norm(name) in _employer_index()


def employer_record(name: str) -> dict | None:
    return _employer_index().get(_norm(name))


def scam_reason(job: dict) -> str | None:
    """Return a short reason when the posting looks like a scam, else None."""
    company = (job.get("company") or "").strip()
    if not company or _NO_COMPANY.match(company):
        return "no company name"
    blob = " ".join(
        [
            job.get("title") or "",
            job.get("snippet") or "",
            job.get("summary") or "",
            job.get("applyUrl") or "",
        ]
    )
    if _FEE.search(blob):
        return "fee to apply"
    if _EARN.search(blob):
        return "earn-daily claim"
    if _WHATSAPP.search(blob):
        return "WhatsApp-only contact"
    if _NO_INTERVIEW.search(blob):
        return "no interview required"
    return None


def agency_repost(job: dict) -> bool:
    """True when the advert says it is posted for an unnamed client."""
    blob = " ".join([job.get("title") or "", job.get("snippet") or "", job.get("summary") or ""])
    return bool(_AGENCY_POST.search(blob))


def tier_for(job: dict) -> str:
    """official, employer, trusted, or empty when the source is not copied."""
    explicit = job.get("tier") or ""
    if explicit in TIERS:
        return explicit
    if job.get("publicSector"):
        return "official"
    source = job.get("sourceId") or ""
    if source == "company" or job.get("provider"):
        return "employer" if employer_allowed(job.get("company") or "") else ""
    if source in _TRUSTED_IDS:
        return "trusted"
    if source in AGGREGATOR_IDS:
        return "aggregator"
    return ""


def keep_job(job: dict) -> bool:
    """Stamp a tier and return False when the job should not be copied."""
    if scam_reason(job):
        return False
    if job.get("sourceId") in AGGREGATOR_IDS and (job.get("agencyPost") or agency_repost(job)):
        return False
    tier = tier_for(job)
    if not tier:
        return False
    job["tier"] = tier
    return True


def curated_tier_ok(job: dict) -> bool:
    """Entry-level pages take official and employer roles, plus reputable boards."""
    tier = tier_for(job)
    if job.get("publicSector") and not tier:
        tier = "official"
    if tier in {"official", "employer"}:
        return True
    if tier != "trusted":
        return False
    ids = {job.get("sourceId")}
    for source in job.get("sources") or []:
        ids.add(source.get("id"))
    return bool(ids & _CURATED_IDS)


def best_tier(jobs: list[dict]) -> str:
    rank = {"official": 4, "employer": 3, "trusted": 2, "aggregator": 1}
    found = [tier_for(job) for job in jobs]
    found = [tier for tier in found if tier]
    if not found:
        return ""
    return max(found, key=lambda tier: rank[tier])


def audience_key(job: dict) -> tuple:
    """Audience roles, then internships and graduate roles, come first."""
    audience = 0 if (job.get("category") or "") in AUDIENCE else 1
    entry = 0 if job.get("level") in {"internship", "entry"} else 1
    return (audience, entry)


def sources_for(place: str) -> list[dict]:
    """Kept live sources for one place: remote, gb, ae, sa, qa, kw, or ng."""
    rows = []
    for board in BOARDS:
        if place in board["places"]:
            rows.append({**board, "kind": "board"})
    seen = set()
    for employer in EMPLOYERS:
        if place not in employer["places"]:
            continue
        key = _norm(employer["name"])
        if key in seen:
            continue
        seen.add(key)
        rows.append({**employer, "tier": "employer", "kind": "employer"})
    return rows
