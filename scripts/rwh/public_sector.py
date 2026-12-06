"""Official public-sector portals.

A portal is integrated only when a public vacancy feed exists and its terms
allow this site to republish the listings. Portals that fail either check stay
as directory links.
"""

from __future__ import annotations

PORTALS = [
    {
        "id": "nhs-jobs",
        "name": "NHS Jobs",
        "country": "United Kingdom",
        "url": "https://www.jobs.nhs.uk/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Search and apply on NHS Jobs. You do not need an account to browse. Create a candidate account on the site to send an application.",
        "note": "Employer terms allow an external site to take a vacancy feed, but the only documented XML feed needs that employer's own client id. There is no public feed of all vacancies. Candidate terms forbid republishing the pages.",
    },
    {
        "id": "civil-service-jobs",
        "name": "Civil Service Jobs",
        "country": "United Kingdom",
        "url": "https://www.civilservicejobs.service.gov.uk/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Search on Civil Service Jobs and apply on that site. Job alerts are email only, after you register.",
        "note": "The old data.gov.uk vacancy feed was discontinued in 2016 and the earlier API was withdrawn. No current public RSS or API was found. The site asks people not to scrape it.",
    },
    {
        "id": "find-a-job",
        "name": "Find a job (Work Hub)",
        "country": "United Kingdom",
        "url": "https://www.jobs.service.gov.uk/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Search on Find a job inside Work Hub. Reading vacancies does not need a sign-in. Applying and saving jobs uses a GOV.UK One Login account.",
        "note": "A search API exists for government departments and needs an api id and key. The documentation is not a public read feed. The older LMI For All copy of these vacancies closed in 2025.",
    },
    {
        "id": "myjobscotland",
        "name": "myjobscotland",
        "country": "United Kingdom",
        "url": "https://myjobscotland.gov.uk/",
        "feed": False,
        "terms_ok": True,
        "integrated": False,
        "how_to_apply": "This is the national portal for Scotland's 32 councils and many public bodies, including Work for Scotland vacancies. Search and apply on myjobscotland. You can set an email job alert there.",
        "note": "myjobscotland says it will provide data feeds under the Open Government Licence, and that an aggregator must not force people to register. No public vacancy RSS address was published. The site RSS at /rss.xml is not a list of jobs.",
    },
    {
        "id": "nhs-scotland",
        "name": "NHS Scotland Jobs",
        "country": "United Kingdom",
        "url": "https://jobs.scot.nhs.uk/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Search NHS Scotland Jobs and apply on that site. General practice vacancies are listed separately from the main NHS Scotland board.",
        "note": "robots.txt disallows /syndication, and that address does not publish a feed.",
    },
    {
        "id": "healthjobsuk",
        "name": "HealthJobsUK",
        "country": "United Kingdom",
        "url": "https://www.healthjobsuk.com/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Search and apply on HealthJobsUK. It is run by trac.jobs, not by NHS Jobs.",
        "note": "trac.jobs terms forbid storing the site's material in another website without written permission. The embeddable jobs board is for an employer's own vacancies, not a public feed of the whole board.",
    },
    {
        "id": "jobs-ac-uk",
        "name": "jobs.ac.uk",
        "country": "United Kingdom",
        "url": "https://www.jobs.ac.uk/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Search academic, research and professional university jobs on jobs.ac.uk and apply from each advert.",
        "note": "The old RSS feeds return 404. The terms say you must not reproduce the site unless jobs.ac.uk gives permission.",
    },
    {
        "id": "fahr",
        "name": "UAE federal jobs (FAHR / Bayanati)",
        "country": "United Arab Emirates",
        "url": "https://www.fahr.gov.ae/en/about-us/jobs/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "FAHR points jobseekers to the federal IRecruitment portal. Register there, then search and apply. The public Bayanati pages are not a vacancy feed.",
        "note": "No public vacancy RSS or API was found. u.ae mentions an RSS for FAHR news, not for open jobs.",
    },
    {
        "id": "dubai-careers",
        "name": "Dubai Careers",
        "country": "United Arab Emirates",
        "url": "https://dubaicareers.ae/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Browse Dubai government vacancies on Dubai Careers and apply on that site.",
        "note": "No official vacancy API or RSS was found, and the site does not offer a republishing feed.",
    },
    {
        "id": "abu-dhabi",
        "name": "Abu Dhabi government",
        "country": "United Arab Emirates",
        "url": "https://www.abudhabi.ae/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Use the Abu Dhabi government portal to find official vacancy services and apply on the page each entity names.",
        "note": "No public vacancy feed was found.",
    },
    {
        "id": "jadarat",
        "name": "Jadarat",
        "country": "Saudi Arabia",
        "url": "https://jadarat.sa/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Jadarat is Saudi Arabia's unified employment platform. Create an account, verify your qualifications, then browse and apply. Public-sector adverts are for Saudi nationals.",
        "note": "Job search needs a login. HRDF publishes open-data tables about the programme, not a live feed of vacancies this site may copy.",
    },
    {
        "id": "kawader",
        "name": "Qatar Kawader",
        "country": "Qatar",
        "url": "https://www.kawader.gov.qa/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Kawader is the Ministry of Labour portal for Qataris seeking work. Register and apply there. Private-sector and government adverts are posted on that site.",
        "note": "No public vacancy API or RSS was found.",
    },
    {
        "id": "kuwait-csc",
        "name": "Kuwait Civil Service Commission",
        "country": "Kuwait",
        "url": "https://www.csc.gov.kw/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Government vacancies and how to apply are published by the Civil Service Commission. Use the careers or jobs section on csc.gov.kw.",
        "note": "No public vacancy API or RSS was found.",
    },
    {
        "id": "nigeria-fcsc",
        "name": "Federal Civil Service Commission",
        "country": "Nigeria",
        "url": "https://www.fedcivilservice.gov.ng/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "Federal recruitment adverts are posted by the Federal Civil Service Commission. Read the current advert on the site and apply the way that advert describes.",
        "note": "No public vacancy API or RSS was found. State civil-service commissions recruit on their own sites the same way.",
    },
    {
        "id": "nnpc",
        "name": "NNPC careers",
        "country": "Nigeria",
        "url": "https://nnpcgroup.com/careers",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "NNPC posts careers on its own site. Open a current advert there and apply on the NNPC page.",
        "note": "The company sitemap is not a vacancy feed, and no jobs API or RSS was found.",
    },
    {
        "id": "cbn",
        "name": "Central Bank of Nigeria careers",
        "country": "Nigeria",
        "url": "https://www.cbn.gov.ng/",
        "feed": False,
        "terms_ok": False,
        "integrated": False,
        "how_to_apply": "CBN recruitment is announced on cbn.gov.ng. Follow the current advert. These campaigns usually need the CBN application portal and are not an open feed.",
        "note": "No public vacancy API or RSS was found.",
    },
]


def can_integrate(portal: dict) -> bool:
    """A portal is copied only when a feed URL exists and the terms allow reuse."""
    return bool(portal.get("terms_ok") and portal.get("feed_url") and portal.get("integrated"))


def integrated_portals() -> list[dict]:
    return [portal for portal in PORTALS if can_integrate(portal)]


def fetch_public_sector(client) -> tuple[list[dict], list[dict]]:
    """Return jobs and a per-portal report. Nothing is fetched when no feed is allowed."""
    jobs: list[dict] = []
    report = []
    for portal in PORTALS:
        if can_integrate(portal):
            batch, item = _fetch_allowed(client, portal)
            jobs.extend(batch)
            report.append(item)
            continue
        report.append(
            {
                "id": portal["id"],
                "name": portal["name"],
                "country": portal["country"],
                "feed": bool(portal.get("feed")),
                "termsOk": bool(portal.get("terms_ok")),
                "integrated": False,
                "jobCount": 0,
                "note": portal["note"],
            }
        )
    return jobs, report


def _fetch_allowed(client, portal: dict) -> tuple[list[dict], dict]:
    """Placeholder for a future feed that has already passed the terms check."""
    return [], {
        "id": portal["id"],
        "name": portal["name"],
        "country": portal["country"],
        "feed": True,
        "termsOk": True,
        "integrated": True,
        "jobCount": 0,
        "note": portal["note"],
    }


def government_section() -> dict:
    order = ["United Kingdom", "United Arab Emirates", "Saudi Arabia", "Qatar", "Kuwait", "Nigeria"]
    groups = []
    for country in order:
        entries = []
        for portal in PORTALS:
            if portal["country"] != country:
                continue
            entries.append(
                {
                    "name": portal["name"],
                    "url": portal["url"],
                    "description": f"{portal['how_to_apply']} {portal['note']}",
                    "linkStatus": "unknown",
                }
            )
        groups.append({"id": country.lower().replace(" ", "-"), "title": country, "entries": entries})
    return {
        "id": "government-portals",
        "title": "Government & official portals",
        "sourceTitle": "Government & official portals",
        "entryCount": len(PORTALS),
        "entries": [],
        "groups": groups,
    }
