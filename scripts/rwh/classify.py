"""Role categories and region labels for job listings."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

CATEGORIES = [
    ("hr", "HR / People"),
    ("marketing", "Marketing / Digital marketing / Social"),
    ("education", "Education / Teaching"),
    ("admin", "Admin / Customer support"),
    ("finance", "Accounting & Finance"),
    ("data", "Data & Analytics"),
    ("sales", "Sales"),
    ("design", "Design"),
    ("software", "Software"),
    ("other", "Other"),
]

CATEGORY_LABELS = dict(CATEGORIES)
CATEGORY_ORDER = [key for key, _label in CATEGORIES]

# (category, weight, regex). Higher weight wins. Ties follow CATEGORY_ORDER.
RULES: list[tuple[str, int, re.Pattern[str]]] = []


def _rule(category: str, weight: int, pattern: str) -> None:
    RULES.append((category, weight, re.compile(pattern, re.I)))


_rule("hr", 4, r"\b(human resources|people operations|people partner|talent acquisition|talent partner|chief people|people and culture)\b")
_rule("hr", 4, r"\b(recruiter|recruitment|recruiting|sourcer|talent sourcer)\b")
_rule("hr", 3, r"\bhrbp\b|\bhr\b")
_rule("hr", 2, r"\b(people ops|employee experience|workforce)\b")

_rule("marketing", 4, r"\b(digital marketing|content marketing|product marketing|performance marketing|growth marketing|demand gen|social media)\b")
_rule("marketing", 4, r"\b(advertising|\bads\b|promos|promotions)\b")
_rule("marketing", 3, r"\b(marketing|seo|sem|copywriter|copywriting|brand manager|communications|public relations|community manager)\b")
_rule("marketing", 2, r"\b(content writer|content strategist|crm|growth)\b")

_rule("education", 5, r"\bstudent (support|success|services|admin|administration|recruitment|advisor|adviser|experience)\b")
_rule("education", 4, r"\b(teacher|teaching|tutor|lecturer|faculty|curriculum|instructional designer|admissions|academic advisor|learning designer|educator)\b")
_rule("education", 3, r"\b(education|edtech|course designer|school admin|university)\b")

_rule("admin", 4, r"\b(customer support|customer success|customer service|virtual assistant|executive assistant|office manager)\b")
_rule("admin", 3, r"\b(administrative|administrator|client support|support specialist|operations coordinator|receptionist)\b")
_rule("admin", 2, r"\badmin\b")

_rule("finance", 5, r"\b(chartered accountant|management accountant|financial accountant|trainee accountant|graduate accountant|accounts? assistant)\b")
_rule("finance", 5, r"\b(accountant|accountancy|bookkeeper|book-keeper|book keeper)\b")
_rule("finance", 5, r"\b(acca|cima|ican)\b|\baca\b")
_rule("finance", 5, r"\b(accounts? payable|accounts? receivable|credit control|credit controller)\b")
_rule("finance", 5, r"\b(payroll|financial controller|finance controller|finance officer|finance manager|finance assistant|finance business partner|head of finance)\b")
_rule("finance", 5, r"\b(financial analyst|finance analyst|fp\s*&\s*a|fp&a|fp and a|financial planning and analysis)\b")
_rule("finance", 5, r"\b(auditor|internal audit|external audit|statutory audit|audit associate|audit senior|audit manager|tax manager|tax advisor|tax adviser|tax accountant|treasury|treasurer)\b")
_rule("finance", 4, r"\b(audit|tax|asset finance|invoice finance)\b")

_rule("data", 5, r"\b(data scientist|data analyst|data engineer|analytics engineer|business analyst|reporting analyst|insights analyst|bi analyst|bi developer)\b")
_rule("data", 5, r"\b(business intelligence|power bi|powerbi|data analytics)\b")
_rule("data", 4, r"\b(tableau|looker|data insights|business insights)\b")
_rule("data", 3, r"\b(analytics|machine learning|ml engineer|research scientist)\b")

_rule("sales", 5, r"\b(account executive|sales development|business development|\bsdr\b|\bbdr\b|sales manager|sales executive|sales representative|sales associate|account manager)\b")
_rule("sales", 4, r"\b(sales|seller)\b")

_rule("design", 4, r"\b(product designer|ux designer|ui designer|graphic designer|visual designer|brand designer|creative director)\b")
_rule("design", 3, r"\b(designer|ux|ui/ux|user experience|user interface)\b")

_rule("software", 4, r"\b(software engineer|solutions architect|developer|frontend|front-end|backend|back-end|full[- ]stack|devops|site reliability|\bsre\b|ios|android|programmer|web developer|mobile developer|engineering manager|qa engineer|security engineer|platform engineer)\b")
_rule("software", 2, r"\b(engineer|engineering)\b")

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL",
    "IN", "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT",
    "NE", "NV", "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI",
    "SC", "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC",
}

EUROPE_WORDS = [
    "ireland", "germany", "deutschland", "france", "spain", "italy", "netherlands",
    "holland", "belgium", "portugal", "poland", "sweden", "norway", "denmark",
    "finland", "austria", "switzerland", "czech", "romania", "hungary", "greece",
    "croatia", "bulgaria", "slovakia", "slovenia", "estonia", "latvia", "lithuania",
    "luxembourg", "malta", "cyprus", "iceland", "ukraine", "serbia", "dublin",
    "berlin", "paris", "amsterdam", "madrid", "lisbon", "barcelona", "munich",
    "vienna", "warsaw", "stockholm", "copenhagen", "helsinki", "oslo", "brussels",
    "milan", "rome", "zurich", "prague", "bucharest", "budapest", "europe", "european",
    "eea",
]

APAC_WORDS = [
    "asia", "apac", "australia", "new zealand", "india", "singapore", "japan",
    "korea", "philippines", "vietnam", "indonesia", "thailand", "malaysia",
    "taiwan", "hong kong", "sydney", "melbourne", "bangalore", "bengaluru",
    "tokyo", "oceania", "pacific",
]

LATAM_WORDS = [
    "latin america", "latam", "south america", "central america", "mexico",
    "brazil", "brasil", "argentina", "colombia", "chile", "peru", "uruguay",
    "costa rica", "mexico city", "sao paulo", "são paulo", "buenos aires",
]

AFRICA_WORDS = ["africa", "south africa", "nigeria", "kenya", "egypt", "morocco", "ghana"]
ME_WORDS = [
    "middle east", "uae", "united arab emirates", "dubai", "israel", "saudi",
    "qatar", "bahrain", "kuwait", "oman", "mena",
]
UK_CITIES = ["manchester", "birmingham", "edinburgh", "glasgow", "cardiff", "belfast", "leeds", "bristol"]
US_CITIES = [
    "new york", "nyc", "san francisco", "seattle", "austin", "boston", "chicago",
    "los angeles", "denver", "atlanta", "miami", "portland",
]
CA_CITIES = ["toronto", "vancouver", "montreal", "ottawa", "calgary"]


_SALES_TITLE = re.compile(
    r"\b(account executive|account manager|account director|business development|"
    r"sales(?:\s+analyst)?|sales (?:manager|director|executive|development|representative)|\bae\b)\b",
    re.I,
)
# A vague title can take its category from the description. A "Product Manager" cannot.
_OPENABLE_TITLE = re.compile(
    r"\b(analyst|specialist|officer|assistant|coordinator|consultant|advisor|adviser|graduate|trainee|intern)\b",
    re.I,
)
_NON_FINANCE_AUDIT = re.compile(
    r"\b(inpatient|clinical|medical|quality|security|code)\s+audit",
    re.I,
)


def _score(text: str) -> dict[str, int]:
    blob = f" {strip_html(text or '')} "
    scores = {key: 0 for key in CATEGORY_ORDER}
    for category, weight, pattern in RULES:
        if pattern.search(blob):
            scores[category] += weight
    if _NON_FINANCE_AUDIT.search(blob) and not re.search(
        r"\b(accountant|accounts|payroll|treasury|tax|fp&a|fp\s*&\s*a)\b", blob, re.I
    ):
        scores["finance"] = 0
    # "engineer" alone should not steal a clearer non-software role.
    others = [scores[key] for key in CATEGORY_ORDER if key != "software"]
    if scores["software"] and others and max(others) > scores["software"]:
        scores["software"] = 0
    return scores


def _pick(scores: dict[str, int]) -> str:
    best = max(scores.values()) if scores else 0
    if best <= 0:
        return "other"
    for key in CATEGORY_ORDER:
        if scores[key] == best:
            return key
    return "other"


def classify(title: str, body: str = "") -> str:
    """Category from the title, with the description used when the title is vague.

    A clear title (score of 3 or more) is kept. A title such as "Analyst" can
    still be classified from a strong phrase in the description.
    """
    if _SALES_TITLE.search(title or ""):
        scores = _score(title)
        scores["finance"] = 0
        scores["data"] = 0
        return _pick(scores)
    title_scores = _score(title)
    if max(title_scores.values()) >= 3:
        return _pick(title_scores)
    if not (body or "").strip() or not _OPENABLE_TITLE.search(title or ""):
        return _pick(title_scores)
    body_scores = _score(body)
    combined = {
        key: title_scores[key] * 3 + (body_scores[key] if body_scores[key] >= 5 else 0)
        for key in CATEGORY_ORDER
    }
    return _pick(combined)


def regions_from_text(text: str) -> list[str]:
    raw = (text or "").strip()
    if not raw:
        return ["Unspecified"]
    lowered = raw.lower()
    if re.fullmatch(r"(fully\s+)?remote(ly)?|hybrid|on-?site|onsite|wfh|distributed", lowered):
        return ["Unspecified"]

    found: list[str] = []

    def add(label: str) -> None:
        if label not in found:
            found.append(label)

    uk = bool(re.search(r"\b(uk|u\.k\.|united kingdom|great britain|britain|england|scotland|wales|northern ireland)\b", lowered))
    if re.search(r"\blondon\b", lowered) and not re.search(r"\b(ontario|canada)\b", lowered):
        uk = True
    if any(re.search(rf"\b{city}\b", lowered) for city in UK_CITIES):
        uk = True
    if uk:
        add("United Kingdom")

    if re.search(r"\b(united states|u\.s\.a\.?|usa|us only|u\.s\. only)\b", lowered) or re.search(r"(^|[^a-z])us([^a-z]|$)", lowered):
        if not re.search(r"\b(australia)\b", lowered):
            add("United States")
    if re.search(r",\s*([A-Z]{2})\b", raw):
        for abbr in re.findall(r",\s*([A-Z]{2})\b", raw):
            if abbr in US_STATES and abbr != "CA":
                add("United States")
            if abbr == "CA" and "canada" not in lowered:
                add("United States")
    if any(re.search(rf"\b{city}\b", lowered) for city in US_CITIES):
        add("United States")

    if re.search(r"\b(canada|canadian)\b", lowered) or any(re.search(rf"\b{city}\b", lowered) for city in CA_CITIES):
        add("Canada")

    if re.search(r"\b(eu|eea|emea|europe|european)\b", lowered) or any(re.search(rf"\b{word}\b", lowered) for word in EUROPE_WORDS):
        add("Europe")
    if re.search(r"\b(emea|mena|africa)\b", lowered) or any(word in lowered for word in AFRICA_WORDS):
        if re.search(r"\b(emea|mena)\b", lowered) or any(re.search(rf"\b{word}\b", lowered) for word in AFRICA_WORDS):
            add("Africa")
    if re.search(r"\b(emea|mena|middle east)\b", lowered) or any(re.search(rf"\b{word}\b", lowered) for word in ME_WORDS):
        add("Middle East")
    if re.search(r"\b(apac|asia|oceania|pacific)\b", lowered) or any(re.search(rf"\b{word}\b", lowered) for word in APAC_WORDS):
        add("Asia-Pacific")
    if re.search(r"\b(latam|latin america|south america|central america)\b", lowered) or any(
        re.search(rf"\b{word}\b", lowered) for word in LATAM_WORDS
    ):
        add("Latin America")
    if re.search(r"\bnorth america\b", lowered):
        add("United States")
        add("Canada")

    explicit_world = bool(re.search(
        r"\b(worldwide|world wide|anywhere in the world|work from anywhere|all countries|location independent)\b",
        lowered,
    ))
    bare_anywhere = bool(re.search(r"\b(anywhere|global)\b", lowered))
    if explicit_world or (bare_anywhere and not found):
        add("Worldwide")

    if not found:
        return ["Unspecified"]
    return found


def parse_date(value) -> datetime | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        seconds = float(value)
        if seconds > 10_000_000_000:
            seconds /= 1000.0
        try:
            return datetime.fromtimestamp(seconds, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return None
    text = str(value).strip()
    if re.fullmatch(r"\d+", text):
        return parse_date(int(text))
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except ValueError:
        pass
    try:
        parsed = parsedate_to_datetime(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, IndexError, OverflowError):
        return None


def to_iso(value) -> str | None:
    parsed = parse_date(value)
    if not parsed:
        return None
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def strip_html(value: str) -> str:
    text = value or ""
    text = re.sub(r"(?is)<script\b.*?>.*?</script>", " ", text)
    text = re.sub(r"(?is)<style\b.*?>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = (
        text.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#39;", "'")
        .replace("&apos;", "'")
    )
    text = re.sub(r"\s+", " ", text).strip()
    return text


def snippet(value: str, limit: int = 160) -> str:
    text = strip_html(value)
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(" .,;:") + "…"


def salary_text(minimum, maximum, currency: str | None, period: str | None = None) -> str | None:
    def num(value):
        try:
            if value is None or value == "":
                return None
            return float(value)
        except (TypeError, ValueError):
            return None

    low = num(minimum)
    high = num(maximum)
    if (low is None or low <= 0) and (high is None or high <= 0):
        return None
    symbol = {"USD": "$", "GBP": "£", "EUR": "€", "CAD": "CA$", "AUD": "A$"}.get((currency or "").upper(), "")
    prefix = symbol or ((currency or "").upper() + " " if currency else "")

    def fmt(value: float) -> str:
        if value >= 1000:
            return f"{prefix}{value / 1000:.0f}k"
        return f"{prefix}{value:.0f}"

    if low and high and low > 0 and high > 0 and abs(low - high) > 1:
        text = f"{fmt(low)}–{fmt(high)}"
    elif low and low > 0:
        text = fmt(low)
    elif high and high > 0:
        text = fmt(high)
    else:
        return None
    if period:
        short = str(period).lower()
        if "year" in short or short in {"annual", "annually", "yearly"}:
            text += " / year"
        elif "hour" in short:
            text += " / hour"
        elif "month" in short:
            text += " / month"
    return text


_NUMERIC_PART = re.compile(r"^[+-]?\d+(?:\.\d+)?$")
_EMPTY_PARTS = {"", "null", "none", "n/a", "na", "undefined", "-"}
_TZ_PART = re.compile(
    r"^(?:gmt|utc|cet|eet|pst|est|cst|mst|bst|wet|aest|ist|pdt|edt|cdt|mdt)"
    r"(?:\s*\(?\s*[+-]?\d+(?:\.\d+)?\s*\)?)?$"
    r"|^(?:time\s*zone\b.*)$"
    r"|^\(?\s*\+/?-\s*\d+.*\)?$",
    re.I,
)
_TZ_TAIL = re.compile(
    r"\s*(?:\((?:\s*\+/?-?\s*\d+[^)]*)\)|(?:gmt|utc)\s*[+-]\d+(?:\.\d+)?)\s*$",
    re.I,
)


def clean_location(value: str) -> str:
    """Drop timezone offsets and empty fragments such as 'United Kingdom, 0'."""
    text = (value or "").strip()
    if not text:
        return ""
    kept = []
    for part in re.split(r"\s*[|;]\s*|\s*,\s*", text):
        part = _TZ_TAIL.sub("", part.strip(" .")).strip(" .")
        if not part or part.lower() in _EMPTY_PARTS or _NUMERIC_PART.match(part) or _TZ_PART.match(part):
            continue
        if part not in kept:
            kept.append(part)
    return ", ".join(kept)


def shorten_location(value: str, limit: int = 6) -> str:
    """Collapse a long country list to a few names plus a count."""
    parts = [part.strip() for part in (value or "").split(",") if part.strip()]
    if len(parts) <= limit:
        return ", ".join(parts)
    preferred = ["united kingdom", "uk", "united states", "usa", "us", "canada"]
    head = []
    used = set()

    def add(part: str) -> None:
        key = part.lower()
        if key in used:
            return
        used.add(key)
        head.append(part)

    for key in preferred:
        if len(head) >= 3:
            break
        for part in parts:
            if part.lower() == key:
                add(part)
                break
    for part in parts:
        if len(head) >= 3:
            break
        add(part)
    extra = len(parts) - len(head)
    return ", ".join(head) + f" + {extra} more"


_UK_TEXT = re.compile(
    r"\b(uk|u\.k\.|united kingdom|great britain|britain|scotland|northern ireland)\b|(?<!new )\bengland\b|(?<!south )\bwales\b",
    re.I,
)
_REGION_WIDE = re.compile(
    r"\b(worldwide|world wide|anywhere in the world|work from anywhere|all countries|"
    r"location independent|anywhere|global|emea|europe|european|eea|\beu\b)\b",
    re.I,
)
_ENTRY_BLOCK = re.compile(
    r"\b(senior|sr\.?|director|vice president|\bvp\b|\bsvp\b|\bevp\b|head of)\b|\blead\b",
    re.I,
)
_LEAD_GEN = re.compile(r"\blead (?:gen|generation|qualification|qualifying)\b", re.I)


def _place_words() -> list[str]:
    groups = (EUROPE_WORDS, APAC_WORDS, LATAM_WORDS, AFRICA_WORDS, ME_WORDS, US_CITIES, CA_CITIES)
    region_words = {
        "europe", "european", "eea", "asia", "apac", "africa", "middle east", "mena",
        "latam", "latin america", "north america", "oceania", "pacific",
        "south america", "central america", "emea",
    }
    uk_words = {"uk", "united kingdom", "england", "scotland", "wales", "london", "britain", "great britain"}
    words = set()
    for group in groups:
        words.update(group)
    words.update({"united states", "usa", "u.s.", "u.s.a", "canada", "mexico"})
    return sorted((word for word in words if word not in region_words and word not in uk_words), key=len, reverse=True)


_NON_UK_PLACE = re.compile(r"\b(" + "|".join(re.escape(word) for word in _place_words()) + r")\b", re.I)


def _names_uk(text: str) -> bool:
    if not text:
        return False
    if _UK_TEXT.search(text):
        return True
    if re.search(r"\blondon\b", text, re.I) and not re.search(r"\b(ontario|canada)\b", text, re.I):
        return True
    return any(re.search(rf"\b{re.escape(city)}\b", text, re.I) for city in UK_CITIES)


def _names_non_uk(text: str) -> bool:
    return bool(text and _NON_UK_PLACE.search(text))


def _headquarters(snippet: str) -> str:
    match = re.search(r"headquarters:\s*(.{0,160})", snippet or "", re.I)
    if not match:
        return ""
    clause = re.split(r"\b(summary|about the|the role|what you)\b", match.group(1), maxsplit=1, flags=re.I)[0]
    return clause.strip()


def uk_eligibility(title: str, location: str, snippet: str = "") -> tuple[str, bool]:
    """Return (label, open_from_uk).

    label is 'confirmed' when the listing names the UK, otherwise 'check'.
    Open-from-the-UK jobs name the UK, name Europe or EMEA as a whole, or are
    truly worldwide. A non-UK place in the title or in 'Headquarters: Remote, X'
    stops a worldwide claim.
    """
    hq = _headquarters(snippet)
    restricted = f"{title or ''} {hq}"
    cancelled = _names_non_uk(restricted)
    loc = location or ""
    if _names_uk(loc) or _names_uk(title or "") or _names_uk(hq):
        return "confirmed", True
    wide = bool(_REGION_WIDE.search(loc))
    europe = bool(re.search(r"\b(emea|europe|european|eea|\beu\b)\b", loc, re.I))
    if wide and not cancelled and not _names_non_uk(loc):
        return "check", True
    if europe and not _names_non_uk(loc):
        return "check", True
    if europe and re.search(r"\b(emea|europe|european|eea|\beu\b)\b", loc, re.I) and not cancelled:
        # "Europe, Germany" still says the whole region. A title/HQ country does not.
        return "check", True
    return "check", False


def entry_level_allowed(title: str) -> bool:
    """Entry-level filters hide senior, lead, director, and VP titles."""
    text = _LEAD_GEN.sub(" ", title or "")
    return not bool(_ENTRY_BLOCK.search(text))


def clean_salary(value) -> str | None:
    """Hide missing salaries and explicit zeroes such as '$0 / year'."""
    if value is None:
        return None
    text = str(value).strip()
    if not text or not re.search(r"[1-9]", text):
        return None
    return text


LEVELS = [
    ("internship", "Internship"),
    ("entry", "Entry level / Graduate"),
    ("junior", "Junior"),
    ("mid", "Mid-level"),
    ("senior", "Senior"),
    ("lead", "Lead / Manager & above"),
    ("unspecified", "Not specified"),
]

LEVEL_LABELS = dict(LEVELS)

# Strong entry-level wording. "intern" does not match "internal".
_ENTRY_PHRASE = re.compile(
    r"\b(nysc|post[-\s]?nysc|corps members?|national youth service)\b|"
    r"\bgraduate trainees?\b|"
    r"\binterns?\b|\binternships?\b|"
    r"\b(no experience required|no experience needed|no experience necessary|"
    r"experience not required|no prior experience|no work experience|without experience|zero experience)\b|"
    r"\b0\s*(?:-|–|—|to)\s*2\s*\+?\s*years?\b|"
    r"\b(?:up to|under|less than|fewer than)\s*2\s*years?\b",
    re.I,
)


def _entry_phrase(text: str) -> tuple[str, str] | None:
    if not _ENTRY_PHRASE.search(text or ""):
        return None
    if re.search(r"\binterns?\b|\binternships?\b", text or "", re.I):
        return "internship", "years"
    return "entry", "years"

# Feed values such as "Any" are not a seniority signal.
_FEED_EMPTY = {
    "any",
    "all",
    "all levels",
    "not specified",
    "unspecified",
    "none",
    "n/a",
    "na",
    "unknown",
}


def classify_level(title: str, body: str = "", source: str = "") -> tuple[str, str]:
    """Return (level id, where it came from).

    A clear level word in the title wins, because that is the wording on the
    card. A feed seniority field is used when the title is silent. Years of
    experience are used only when neither of those is present.
    """
    titled = _level_from_title(title or "")
    if titled:
        return titled, "title"
    sourced = _level_from_feed(source)
    # NYSC, "no experience required", and "0-2 years" in the description are
    # entry-level signals unless the feed already says mid, senior, or lead.
    phrase = _entry_phrase(body or "")
    if phrase and sourced not in {"senior", "lead", "mid"}:
        return phrase
    if sourced:
        return sourced, "source"
    years = _level_from_years(f"{title or ''}\n{body or ''}")
    if years:
        return years, "years"
    return "unspecified", "none"


def _level_from_feed(value: str) -> str | None:
    text = re.sub(r"\s+", " ", str(value or "").strip().lower())
    if not text or text in _FEED_EMPTY:
        return None
    if re.search(r"\bintern", text):
        return "internship"
    if re.search(r"\b(director|vice president|\bvp\b|\bsvp\b|\bevp\b|executive|principal|chief|c-level|cxo|head)\b", text):
        return "lead"
    if re.search(r"\b(manager|management|lead)\b", text):
        return "lead"
    if re.search(r"\b(senior|sr\.?)\b", text):
        return "senior"
    if re.search(r"\b(mid[- ]?level|mid|intermediate)\b", text):
        return "mid"
    if re.search(r"\b(junior|jr\.?)\b", text):
        return "junior"
    if re.search(r"\b(entry|graduate|trainee|apprentice|associate)\b", text):
        return "entry"
    return None


def _level_from_title(title: str) -> str | None:
    text = f" {(title or '').lower()} "
    if re.search(r"\binterns?\b|\binternships?\b", text):
        return "internship"
    if re.search(r"\b(nysc|post[-\s]?nysc|corps members?|national youth service)\b", text):
        return "entry"
    if re.search(
        r"\b(director|vice president|\bvp\b|\bsvp\b|\bevp\b|chief|cto|ceo|cmo|cfo|chro|cpo|coo|principal|distinguished|fellow)\b",
        text,
    ):
        return "lead"
    if re.search(r"\bhead of\b|\bdepartment head\b|\bteam head\b|\bgeneral counsel\b|\b(senior|general|sr\.?)\s+manager\b", text):
        return "lead"
    if re.search(r"\bassistant\s+(controller|director|vice president|\bvp\b|general counsel|general manager)\b", text):
        return "lead"
    if re.search(r"\b(tech|team|engineering|product|design|people|marketing|sales|data) lead\b", text):
        return "lead"
    if re.search(r"\bleader\b", text) and not re.search(r"\bthought leader\b", text):
        return "lead"
    if re.search(r"\blead\b", text) and not re.search(r"\blead (gen|generation|qualification|qualifying)\b", text):
        if re.search(r"^\s*lead\b", title or "", re.I) or re.search(r"\blead\s*$", title or "", re.I):
            return "lead"
    if not re.search(r"\bstaffing\b", text) and (
        re.search(r"\bstaff (engineer|designer|scientist|researcher|product|software|data)\b", text)
        or re.match(r"\s*staff\b", text)
    ):
        return "lead"
    if re.search(r"\b(senior|sr\.?)\b|\biii\b|\blevel\s*(iii|3|4)\b|\bic\s*[45]\b", text):
        return "senior"
    if re.search(r"\b(mid[- ]level|intermediate)\b|\bii\b|\blevel\s*(ii|2)\b|\bic\s*3\b", text):
        return "mid"
    if re.search(r"\b(junior|jr\.?)\b|\bic\s*2\b", text):
        return "junior"
    if re.search(
        r"\b(entry[- ]level|new grad|recent graduate|graduate scheme|graduate programme|graduate program|trainee|apprentice|early career)\b",
        text,
    ):
        return "entry"
    if re.search(r"^\s*graduate\b", title or "", re.I) or re.search(r"\bgraduate\s*$", title or "", re.I):
        return "entry"
    if re.search(r"\bassociate\b", text) and not re.search(r"\bgeneral counsel\b", text):
        return "entry"
    if re.search(r"(?:^|\s)assistant(?:\s|$)", title or "", re.I) and not re.search(
        r"\b(executive|virtual|personal|ai) assistant\b", text
    ):
        return "entry"
    if re.search(r"\b(level\s*1|\bic\s*1)\b", text) or re.search(r"(?<=[\s,])I\b", title or ""):
        return "entry"
    return None


def _level_from_years(text: str) -> str | None:
    cleaned = re.sub(
        r"\b(?:for|past|last|over the (?:past|last)?)\s+\d{1,2}\s*\+?\s*years?\b",
        " ",
        text or "",
        flags=re.I,
    )
    if _ENTRY_PHRASE.search(cleaned):
        return "entry"
    under = re.search(r"\b(?:under|less than|fewer than)\s*(\d{1,2})\s*years?\b", cleaned, re.I)
    if under and int(under.group(1)) <= 2:
        return "entry"
    numbers: list[int] = []
    for match in re.finditer(r"\b(\d{1,2})\s*(?:-|–|—|to)\s*(\d{1,2})\s*\+?\s*years?\b", cleaned, re.I):
        numbers.append(int(match.group(1)))
    for match in re.finditer(r"\b(\d{1,2})\s*\+\s*years?\b", cleaned, re.I):
        numbers.append(int(match.group(1)))
    for match in re.finditer(
        r"\b(?:at least|minimum(?: of)?|min\.?)\s*(\d{1,2})\s*\+?\s*years?\b|\b(\d{1,2})\s*\+?\s*years?(?:'s|’s)?\s+(?:of\s+)?(?:relevant\s+|professional\s+|work\s+)?experience\b",
        cleaned,
        re.I,
    ):
        raw = match.group(1) or match.group(2)
        if raw:
            numbers.append(int(raw))
    if not numbers:
        return None
    return _years_to_level(min(numbers))


def _years_to_level(years: int) -> str:
    if years <= 1:
        return "entry"
    if years == 2:
        return "junior"
    if years <= 4:
        return "mid"
    return "senior"
