#!/usr/bin/env python3
"""Unit tests for parsing, categories, regions, and dedupe. No network."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rwh.classify import (
    classify,
    classify_level,
    clean_location,
    clean_salary,
    entry_level_allowed,
    regions_from_text,
    salary_text,
    shorten_location,
    uk_eligibility,
)
from rwh.countries import annotate_job, sponsorship_from_text
from rwh.merge import dedupe
from rwh.sponsors import mark_uk_sponsors
from rwh.companies import _workplace_from_location
from rwh.jobs import _job
from rwh.merge import dedupe
from rwh.parse_readme import parse_readme
from rwh.curated import curated_bucket
from rwh.public_sector import PORTALS, can_integrate
from rwh.credibility import (
    DROPPED_FEEDS,
    EMPLOYERS,
    employer_allowed,
    keep_job,
    scam_reason,
    sources_for,
)
from rwh.keyed_feeds import _keyed_ok, fetch_careerjet
from rwh.jobs import WWR_FEEDS
from rwh.pages import pages_origin


SAMPLE = """
## Languages
- [English](README.md)

## Table of Contents
- [Job boards](#job-boards)

## Job boards
  1. [Remotive Jobs](https://remotive.com/)
  1. [devtooljobs](https//devtooljobs.com/) - GTM jobs.
  1. [Daily Remote](https://dailyremote.com) Filter and find remote jobs.

## Humor
  1. [A comic](https://theoatmeal.com/comics/working_home)

## Q&A
  1. Quora: [Working Remotely](https://www.quora.com/topic/Working-at-Home) / [Virtual Workplace](https://www.quora.com/topic/Virtual-Workplace)
  1. StackExchange
    - Workplace: [telecommute](https://workplace.stackexchange.com/questions/tagged/telecommute)

## Tools

#### HR
  1. [Brighten](https://hellobrighten.com) – Peer recognition.

#### Others
  1. [Noisli](https://www.noisli.com/) - Ambient sounds.

## Others
  1. [Nomad List](https://nomads.com/) - Compare cities.

## Books
  1. [Remote: Office Not Required](https://basecamp.com/books/remote).
     by Jason Fried, 2013.

## Companies with "remote DNA"
  1. [GitLab](https://about.gitlab.com/jobs/) - Competitor to GitHub.
  1. [AT&T](https://www.att.jobs) - Nearly [20% of the eligible workforce](https://www.att.com/example.pdf) works remotely.
  1. [AvantStay](https://apply.workable.com/avantstay/) - Short-term rentals.
"""


class ParseTests(unittest.TestCase):
    def test_sections_and_repairs(self):
        sections = {section["id"]: section for section in parse_readme(SAMPLE)}
        self.assertIn("job-boards", sections)
        self.assertEqual(sections["job-boards"]["entryCount"], 3)
        urls = [entry["url"] for entry in sections["job-boards"]["entries"]]
        self.assertIn("https://devtooljobs.com/", urls)
        daily = sections["job-boards"]["entries"][2]
        self.assertIn("Filter and find", daily["description"])
        self.assertEqual(sections["humor"]["title"], "Humour")
        self.assertEqual(sections["qa"]["entryCount"], 3)
        self.assertEqual(sections["tools"]["entryCount"], 2)
        self.assertEqual(len(sections["tools"]["groups"]), 2)
        self.assertEqual(sections["others"]["entryCount"], 1)
        self.assertEqual(sections["companies"]["entryCount"], 3)
        names = [entry["name"] for entry in sections["companies"]["entries"]]
        self.assertIn("AT&T", names)
        self.assertNotIn("20% of the eligible workforce", names)
        att = sections["companies"]["entries"][1]
        self.assertIn("works remotely", att["description"])
        book = sections["books"]["entries"][0]
        self.assertIn("Jason Fried", book["description"])
        self.assertEqual(book["name"], "Remote: Office Not Required")


class ClassifyTests(unittest.TestCase):
    def test_roles(self):
        self.assertEqual(classify("HR Business Partner"), "hr")
        self.assertEqual(classify("Digital Marketing Manager"), "marketing")
        self.assertEqual(classify("Social Media Manager"), "marketing")
        self.assertEqual(classify("Student Support Officer"), "education")
        self.assertEqual(classify("Customer Support Specialist"), "admin")
        self.assertEqual(classify("Data Analyst"), "data")
        self.assertEqual(classify("Business Analyst"), "data")
        self.assertEqual(classify("Power BI Developer"), "data")
        self.assertEqual(classify("Reporting Analyst"), "data")
        self.assertEqual(classify("Graduate Accountant"), "finance")
        self.assertEqual(classify("ACCA finalist"), "finance")
        self.assertEqual(classify("Accounts Payable Assistant"), "finance")
        self.assertEqual(classify("Payroll Administrator"), "finance")
        self.assertEqual(classify("Management Accountant"), "finance")
        self.assertEqual(classify("FP&A Analyst"), "finance")
        self.assertEqual(classify("Tax Manager"), "finance")
        self.assertEqual(classify("Internal Auditor"), "finance")
        self.assertEqual(classify("Treasury Analyst"), "finance")
        self.assertEqual(classify("Credit Controller"), "finance")
        self.assertEqual(classify("Bookkeeper"), "finance")
        self.assertEqual(classify("Finance Officer"), "finance")
        self.assertEqual(classify("ICAN trainee"), "finance")
        self.assertEqual(classify("Account Executive"), "sales")
        self.assertEqual(classify("Analyst", "This FP&A role owns the management accounts."), "finance")
        self.assertEqual(classify("Software Engineer", "You will support the payroll platform and the data warehouse."), "software")
        self.assertEqual(classify("Enterprise Account Executive"), "sales")
        self.assertEqual(classify("Analytics & AI Account Executive, Sales"), "sales")
        self.assertEqual(classify("Sales Manager, Tax"), "sales")
        self.assertEqual(classify("Commercial Account Executive", "You will own analytics and the finance forecast."), "sales")
        self.assertEqual(classify("Inpatient Audit Specialist"), "other")
        self.assertEqual(classify("Technical Sourcer - Data Science/Machine Learning"), "hr")
        self.assertEqual(classify("Solutions Architect"), "software")
        self.assertEqual(classify("Regional Lead, UKI Ads & Promos"), "marketing")
        self.assertEqual(classify("Creative Director"), "design")
        self.assertEqual(classify("Product Manager, Foreign Exchange", "This treasury role owns FP&A."), "other")
        self.assertEqual(classify("Sales Analyst", "You are a data analyst working in Power BI."), "sales")
        self.assertEqual(classify("Senior Associate, Logistics", "The data analyst team uses Power BI."), "other")
        self.assertEqual(classify("Associate Accountant"), "finance")
        self.assertEqual(classify("Product Designer"), "design")
        self.assertEqual(classify("Backend Engineer"), "software")
        self.assertEqual(classify("Office Coordinator"), "other")
        self.assertEqual(classify("Sales Development Representative"), "sales")
        self.assertEqual(classify("Marketing Manager"), "marketing")

    def test_regions(self):
        self.assertEqual(regions_from_text("Worldwide"), ["Worldwide"])
        self.assertEqual(regions_from_text("US Only"), ["United States"])
        self.assertEqual(regions_from_text("Remote"), ["Unspecified"])
        self.assertIn("United Kingdom", regions_from_text("London, United Kingdom"))
        self.assertIn("Europe", regions_from_text("Europe Only"))
        self.assertIn("Canada", regions_from_text("Remote, Canada; Remote, United States"))
        self.assertIn("United States", regions_from_text("Remote, Canada; Remote, United States"))
        self.assertNotIn("Worldwide", regions_from_text("Remote, Canada; Remote, United States"))
        self.assertEqual(regions_from_text(""), ["Unspecified"])
        self.assertIn("Europe", regions_from_text("Berlin, Germany"))
        self.assertIn("United States", regions_from_text("San Francisco, CA"))


class CountryTests(unittest.TestCase):
    def test_countries_and_sponsorship(self):
        remote = annotate_job({"title": "Engineer", "location": "Worldwide", "workplace": "remote", "regions": ["Worldwide"], "summary": ""})
        self.assertEqual(remote["workType"], "remote")
        self.assertIn("ae", remote["countries"])
        self.assertFalse(remote["gulfNote"])
        uk = annotate_job({"title": "Nurse", "location": "London, United Kingdom", "workplace": "onsite", "regions": ["United Kingdom"], "summary": "Visa sponsorship available."})
        self.assertEqual(uk["workType"], "onsite")
        self.assertEqual(uk["countries"], ["gb"])
        self.assertEqual(uk["sponsorship"], "yes")
        self.assertEqual(sponsorship_from_text("UK nationals only"), "no")
        self.assertEqual(sponsorship_from_text("We will sponsor a Skilled Worker visa."), "yes")
        self.assertEqual(sponsorship_from_text("Visa sponsorship available but must already have the right to work."), "no")
        self.assertEqual(sponsorship_from_text("We cannot provide visa sponsorship for this role."), "no")
        self.assertEqual(sponsorship_from_text("This role does not offer visa sponsorship."), "no")
        self.assertTrue(annotate_job({"title": "Banker", "location": "Dubai", "workplace": "onsite", "regions": [], "summary": ""})["gulfNote"])
        self.assertFalse(annotate_job({"title": "Analyst", "location": "United Kingdom, United States, United Arab Emirates", "workplace": "remote", "regions": ["Worldwide"], "summary": ""})["gulfNote"])
        self.assertEqual(annotate_job({"title": "Nurse", "location": "New England", "workplace": "onsite", "regions": ["United States"], "summary": ""})["countries"], [])
        self.assertEqual(annotate_job({"title": "Nurse", "location": "London, Ontario", "workplace": "onsite", "regions": [], "summary": ""})["countries"], [])
        self.assertEqual(annotate_job({"title": "Nurse", "location": "New South Wales", "workplace": "onsite", "regions": [], "summary": ""})["countries"], [])
        self.assertEqual(_workplace_from_location("Cardiff, London or Remote (UK)"), "hybrid")
        self.assertEqual(_workplace_from_location("Remote (UK)"), "remote")
        self.assertEqual(_workplace_from_location("London"), "onsite")
        listed = _job("Engineer", "Acme", "https://example.com/j", None, "Anywhere in the World", "Engineer", "Visa sponsorship available.", None)
        self.assertEqual(listed["workType"], "remote")
        self.assertIn("qa", listed["countries"])
        self.assertEqual(listed["sponsorship"], "yes")
        self.assertNotIn("summary", listed)
        merged = dedupe([{
            "title": "Nurse",
            "company": "Acme Hospital",
            "applyUrl": "https://example.com/nurse",
            "sourceId": "company",
            "sourceName": "Acme Hospital",
            "workType": "onsite",
            "countries": ["gb"],
            "sponsorship": "yes",
            "gulfNote": False,
            "postedAt": "2026-01-02T00:00:00Z",
            "location": "London",
            "regions": ["United Kingdom"],
            "category": "other",
            "level": "mid",
        }, {
            "title": "Nurse",
            "company": "Acme Hospital",
            "applyUrl": "https://example.com/other",
            "sourceId": "wwr",
            "sourceName": "We Work Remotely",
            "workType": "remote",
            "countries": ["gb"],
            "sponsorship": "no",
            "gulfNote": False,
            "postedAt": "2026-01-01T00:00:00Z",
            "location": "London",
            "regions": ["United Kingdom"],
            "category": "other",
            "level": "mid",
        }])
        self.assertEqual(merged[0]["workType"], "remote")
        self.assertEqual(merged[0]["sponsorship"], "no")
        self.assertEqual(merged[0]["countries"], ["gb"])
        named = [
            {"company": "Monzo"},
            {"company": "Wise"},
            {"company": "GoCardless"},
            {"company": "Stripe"},
            {"company": "Acme Widgets"},
        ]
        mark_uk_sponsors(named, {
            "monzo bank",
            "wise children",
            "wise financial services",
            "gocardless",
            "stripe payments",
            "stripe consulting",
            "acme widgets",
        })
        self.assertTrue(named[0]["ukSponsor"])
        self.assertFalse(named[1]["ukSponsor"])
        self.assertTrue(named[2]["ukSponsor"])
        self.assertTrue(named[3]["ukSponsor"])
        self.assertTrue(named[4]["ukSponsor"])


class CleanupTests(unittest.TestCase):
    def test_location_and_salary(self):
        self.assertEqual(clean_location("United Kingdom, 0"), "United Kingdom")
        self.assertEqual(clean_location("Spain, 0, 1"), "Spain")
        self.assertEqual(clean_location("Canada, United States, -10, -9, 5.5"), "Canada, United States")
        self.assertEqual(clean_location("Anywhere in the World"), "Anywhere in the World")
        self.assertEqual(clean_location("United Kingdom, GMT+0, -5"), "United Kingdom")
        self.assertEqual(clean_location("Spain, UTC-5, 1"), "Spain")
        self.assertEqual(clean_location("Europe (+/- 3 hours)"), "Europe")
        long_list = ", ".join(["Albania", "Algeria", "Andorra", "Angola", "Argentina", "Australia", "United Kingdom", "Canada"])
        short = shorten_location(long_list)
        self.assertIn("United Kingdom", short)
        self.assertIn("+ 5 more", short)
        self.assertLess(len(short), 80)
        self.assertIsNone(clean_salary("$0 / year"))
        self.assertIsNone(clean_salary("£0"))
        self.assertIsNone(salary_text(0, 0, "USD", "year"))
        self.assertEqual(clean_salary("$70 / hour"), "$70 / hour")
        self.assertEqual(salary_text(70000, 90000, "USD", "year"), "$70k–$90k / year")


class LevelTests(unittest.TestCase):
    def level(self, title, body="", source=""):
        return classify_level(title, body, source)[0]

    def test_title_signals(self):
        self.assertEqual(self.level("Marketing Intern"), "internship")
        self.assertEqual(self.level("Graduate Marketing Executive"), "entry")
        self.assertEqual(self.level("Junior Designer"), "junior")
        self.assertEqual(self.level("Software Engineer II"), "mid")
        self.assertEqual(self.level("Sr. Data Analyst"), "senior")
        self.assertEqual(self.level("Head of People"), "lead")
        self.assertEqual(self.level("Marketing Manager"), "unspecified")
        self.assertEqual(self.level("Engineering Manager"), "unspecified")
        self.assertEqual(self.level("Lead Generation Specialist"), "unspecified")
        self.assertEqual(self.level("Marketing Lead"), "lead")
        self.assertEqual(self.level("Materials Leader"), "lead")
        self.assertEqual(self.level("Executive Assistant"), "unspecified")
        self.assertEqual(self.level("Sales Assistant"), "entry")
        self.assertEqual(self.level("Associate Director"), "lead")
        self.assertEqual(self.level("Associate General Counsel"), "lead")
        self.assertEqual(self.level("Assistant Controller"), "lead")
        self.assertEqual(self.level("Sr. Manager, Revenue Operations"), "lead")
        self.assertEqual(self.level("Senior Product Manager"), "senior")
        self.assertEqual(self.level("Channel Account Manager I, Service Providers"), "entry")
        self.assertEqual(self.level("Mid-Market Account Executive UK&I"), "unspecified")
        self.assertEqual(self.level("QA Testers Wanted to Jump on an AI Assistant project"), "unspecified")
        self.assertEqual(self.level("Internal Communications Specialist"), "unspecified")

    def test_years_and_source_field(self):
        self.assertEqual(self.level("Software Engineer", "We need 5+ years of experience"), "senior")
        self.assertEqual(self.level("Software Engineer", "0-2 years of experience"), "entry")
        self.assertEqual(self.level("Software Engineer", "3-5 years experience"), "mid")
        self.assertEqual(self.level("People Partner", "We've been remote for 10 years"), "unspecified")
        self.assertEqual(self.level("Software Engineer", "", "Senior"), "senior")
        self.assertEqual(self.level("Software Engineer", "", "Any"), "unspecified")
        self.assertEqual(self.level("Junior Full Stack Developer", "", "Entry"), "junior")
        self.assertEqual(self.level("Lead Cloud Infrastructure Engineer", "", "Senior"), "lead")
        self.assertEqual(self.level("Staff Software Engineer", "", "Senior"), "lead")
        self.assertEqual(self.level("Account Executive", "", "Director"), "lead")
        self.assertEqual(self.level("VP, Brand, Content and Community", "", "Executive"), "lead")
        self.assertEqual(self.level("Engineer", "", "Mid-level"), "mid")
        self.assertEqual(self.level("Engineer", "", "Internship"), "internship")
        self.assertEqual(self.level("Senior Engineer", "0-2 years"), "senior")
        self.assertEqual(self.level("NYSC Graduate Trainee"), "entry")
        self.assertEqual(self.level("Apprentice Electrician"), "entry")
        self.assertEqual(self.level("Marketing Officer", "NYSC corps members are welcome."), "entry")
        self.assertEqual(self.level("Software Engineer", "No experience required."), "entry")
        self.assertEqual(self.level("Software Engineer", "This is a summer internship."), "internship")
        self.assertEqual(self.level("Engineer", "NYSC welcome.", "Senior"), "senior")


class DedupeTests(unittest.TestCase):
    def test_merges_sources_and_prefers_the_employer_apply_link(self):
        jobs = [
            {
                "title": "Marketing Manager",
                "company": "Monzo",
                "applyUrl": "https://monzo.example/jobs/1",
                "postedAt": "2026-12-06T00:00:00Z",
                "location": "Remote",
                "regions": ["Unspecified"],
                "category": "marketing",
                "snippet": "",
                "sourceId": "company",
                "sourceName": "Monzo",
            },
            {
                "title": "Marketing Manager",
                "company": "Monzo",
                "applyUrl": "https://weworkremotely.com/remote-jobs/marketing-manager",
                "postedAt": "2026-12-05T00:00:00Z",
                "location": "Worldwide",
                "regions": ["Worldwide"],
                "category": "marketing",
                "snippet": "Write campaigns.",
                "sourceId": "wwr",
                "sourceName": "We Work Remotely",
            },
        ]
        merged = dedupe(jobs)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["applyUrl"], "https://monzo.example/jobs/1")
        self.assertEqual(merged[0]["tier"], "employer")
        self.assertEqual({source["id"] for source in merged[0]["sources"]}, {"company", "wwr"})
        self.assertEqual(merged[0]["regions"], ["Worldwide"])
        self.assertEqual(merged[0]["postedAt"], "2026-12-06T00:00:00Z")

    def test_same_title_in_two_countries_stays_two_jobs(self):
        jobs = [
            {"title": "Account Manager", "company": "Delivery Hero", "applyUrl": "https://example.com/kw", "location": "Kuwait City, Kuwait", "postedAt": "2026-12-01T00:00:00Z", "sourceId": "company"},
            {"title": "Account Manager", "company": "Delivery Hero", "applyUrl": "https://example.com/qa", "location": "Doha, Qatar", "postedAt": "2026-12-02T00:00:00Z", "sourceId": "company"},
        ]
        merged = dedupe(jobs)
        self.assertEqual(len(merged), 2)


class UkEligibilityTests(unittest.TestCase):
    def test_open_from_the_uk(self):
        self.assertEqual(uk_eligibility("Nurse", "London, United Kingdom", ""), ("confirmed", True))
        self.assertEqual(uk_eligibility("Engineer", "Berlin, Germany", ""), ("check", False))
        self.assertEqual(uk_eligibility("Engineer", "Europe", ""), ("check", True))
        self.assertEqual(uk_eligibility("Engineer", "EMEA", ""), ("check", True))
        self.assertEqual(uk_eligibility("Engineer", "Anywhere in the World", ""), ("check", True))
        self.assertEqual(
            uk_eligibility("Engineer", "Anywhere in the World", "Headquarters: Remote, Spain. Summary: a role."),
            ("check", False),
        )
        self.assertEqual(uk_eligibility("Designer | Spain | Remote", "Worldwide", ""), ("check", False))
        self.assertEqual(uk_eligibility("Engineer", "New England", ""), ("check", False))
        label, open_from_uk = uk_eligibility("Analyst", "United Kingdom, Germany, France", "")
        self.assertEqual(label, "confirmed")
        self.assertTrue(open_from_uk)


class EntryFilterTests(unittest.TestCase):
    def test_entry_filter_excludes_senior_titles(self):
        self.assertFalse(entry_level_allowed("Senior Data Analyst"))
        self.assertFalse(entry_level_allowed("VP of Sales"))
        self.assertFalse(entry_level_allowed("Director of Marketing"))
        self.assertFalse(entry_level_allowed("Engineering Lead"))
        self.assertTrue(entry_level_allowed("Lead Generation Specialist"))
        self.assertTrue(entry_level_allowed("Graduate Trainee"))
        self.assertTrue(entry_level_allowed("NYSC Intern"))
        self.assertEqual(classify("Business Development Representative"), "sales")


class CuratedListTests(unittest.TestCase):
    def job(self, **extra):
        base = {
            "title": "Graduate Marketing Assistant",
            "location": "London, United Kingdom",
            "snippet": "",
            "category": "marketing",
            "level": "entry",
            "tier": "employer",
            "company": "Monzo",
        }
        base.update(extra)
        return base

    def test_entry_level_and_place(self):
        self.assertEqual(curated_bucket("gb", self.job()), "confirmed")
        self.assertEqual(curated_bucket("gb", self.job(title="Senior Marketing Manager")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(title="Marketing Manager")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(title="Director of Marketing")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(title="VP of Marketing")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(title="Principal Marketing Lead")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(snippet="We need 3+ years of experience")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(snippet="0-2 years of experience")), "confirmed")
        self.assertEqual(
            curated_bucket("gb", self.job(title="Graduate Management Accountant", category="finance")),
            "confirmed",
        )
        self.assertEqual(
            curated_bucket("gb", self.job(title="Graduate Analyst", location="Anywhere in the World")),
            "check",
        )
        self.assertEqual(
            curated_bucket("gb", self.job(title="Graduate Analyst", location="Anywhere in the World", snippet="Headquarters: Remote, Spain")),
            "exclude",
        )
        self.assertEqual(curated_bucket("gb", self.job(title="Graduate Analyst", location="Berlin, Germany")), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(title="Graduate Analyst", location="Europe")), "check")
        nigeria = self.job(title="NYSC Graduate Trainee", location="Lagos, Nigeria", category="hr")
        self.assertEqual(curated_bucket("ng", nigeria), "confirmed")
        self.assertEqual(curated_bucket("gb", nigeria), "exclude")
        self.assertEqual(curated_bucket("gb", self.job(category="software")), "exclude")
        self.assertEqual(
            curated_bucket("ae", self.job(title="Graduate Admin Assistant", location="Dubai", category="admin")),
            "confirmed",
        )


class PublicSectorTests(unittest.TestCase):
    def test_nothing_is_copied_without_a_permitted_feed(self):
        self.assertGreater(len(PORTALS), 10)
        for portal in PORTALS:
            self.assertFalse(can_integrate(portal))
            self.assertFalse(portal["integrated"])
            self.assertTrue(portal["how_to_apply"])
            self.assertTrue(portal["url"].startswith("https://"))

    def test_a_public_graduate_role_would_join_the_uk_list(self):
        job = {
            "title": "Graduate HR Assistant",
            "location": "Leeds, United Kingdom",
            "snippet": "No experience required.",
            "category": "hr",
            "publicSector": True,
        }
        self.assertEqual(curated_bucket("gb", job), "confirmed")
        blocked = dict(job, title="Senior HR Manager", snippet="5+ years of experience")
        self.assertEqual(curated_bucket("gb", blocked), "exclude")


class CredibilityTests(unittest.TestCase):
    def test_low_trust_feeds_are_not_copied(self):
        dropped = {item["id"] for item in DROPPED_FEEDS}
        for source_id in ("remotive", "remoteok", "workingnomads", "jobicy", "himalayas", "arbeitnow"):
            self.assertIn(source_id, dropped)
        self.assertTrue(any(item["name"] == "We Work Remotely" for item in sources_for("remote")))
        self.assertFalse(any(item["name"] == "Remotive" for item in sources_for("remote")))
        self.assertTrue(any(item["name"] == "Reed" for item in sources_for("gb")))
        self.assertFalse(any("programming" in url for url in WWR_FEEDS))
        self.assertFalse(employer_allowed("ConsenSys"))
        self.assertFalse(employer_allowed("TRM labs"))
        self.assertFalse(employer_allowed("Brave"))
        self.assertTrue(employer_allowed("Monzo"))
        self.assertTrue(employer_allowed("Careem"))
        self.assertTrue(employer_allowed("Kuda"))
        self.assertGreater(len(EMPLOYERS), 20)

    def test_each_place_has_a_short_source_list(self):
        self.assertTrue(any(item["name"] == "We Work Remotely" for item in sources_for("remote")))
        self.assertTrue(any(item["name"] == "Monzo" for item in sources_for("gb")))
        self.assertTrue(any(item["name"] == "Careem" for item in sources_for("ae")))
        self.assertTrue(any(item["name"] == "FairMoney" for item in sources_for("ng")))
        self.assertTrue(any(item["name"] == "Tamara" for item in sources_for("sa")))
        self.assertTrue(any(item["name"] == "Delivery Hero" for item in sources_for("qa")))
        self.assertTrue(any(item["name"] == "Delivery Hero" for item in sources_for("kw")))

    def test_scam_patterns_are_dropped_and_ordinary_roles_stay(self):
        base = {
            "title": "Graduate HR Assistant",
            "company": "Monzo",
            "snippet": "No experience required.",
            "sourceId": "company",
            "category": "hr",
        }
        self.assertIsNone(scam_reason(base))
        self.assertTrue(keep_job(dict(base)))
        self.assertEqual(scam_reason(dict(base, snippet="There is an application fee.")), "fee to apply")
        self.assertEqual(scam_reason(dict(base, title="Earn $200 a day from home")), "earn-daily claim")
        self.assertEqual(scam_reason(dict(base, snippet="Apply via WhatsApp only.")), "WhatsApp-only contact")
        self.assertEqual(scam_reason(dict(base, company="Confidential")), "no company name")
        self.assertEqual(scam_reason(dict(base, snippet="No interview required. Start immediately.")), "no interview required")
        anonymous = dict(base, company="Confidential", sourceId="adzuna")
        self.assertFalse(_keyed_ok(anonymous))
        agency = dict(base, company="Hays", snippet="On behalf of our client.", sourceId="jooble", applyUrl="https://example.com/j")
        self.assertFalse(_keyed_ok(agency))
        direct = dict(base, company="Monzo", sourceId="reed", applyUrl="https://example.com/reed")
        self.assertTrue(_keyed_ok(direct))
        self.assertEqual(fetch_careerjet(None)[1]["status"], "skipped")
        self.assertEqual(fetch_careerjet(None)[0], [])
        self.assertTrue(employer_allowed("Delivery Hero"))
        self.assertIsNone(scam_reason(dict(base, title="WhatsApp marketing assistant", snippet="Earn £28,000 a year.")))
        self.assertFalse(keep_job({"title": "Engineer", "company": "ConsenSys", "sourceId": "company", "snippet": ""}))
        remoteok = dict(base, company="Acme", sourceId="remoteok")
        self.assertFalse(keep_job(remoteok))

    def test_a_board_role_is_on_the_curated_list_only_when_the_board_is_reputable(self):
        good = {
            "title": "Graduate Marketing Assistant",
            "company": "Monzo",
            "location": "London, United Kingdom",
            "snippet": "",
            "category": "marketing",
            "sourceId": "wwr",
        }
        self.assertEqual(curated_bucket("gb", good), "confirmed")
        shady = dict(good, sourceId="remoteok", tier="")
        self.assertEqual(curated_bucket("gb", shady), "exclude")


class PagesOriginTests(unittest.TestCase):
    def test_origin_follows_the_repository_name(self):
        self.assertEqual(pages_origin("abdulraheemoki/jobradar"), "https://abdulraheemoki.github.io/jobradar")
        self.assertEqual(
            pages_origin("abdulraheemoki/remote-work-hub"),
            "https://abdulraheemoki.github.io/remote-work-hub",
        )
        self.assertEqual(
            pages_origin("abdulraheemoki/abdulraheemoki.github.io"),
            "https://abdulraheemoki.github.io",
        )
        self.assertIsNone(pages_origin(""))
        self.assertIsNone(pages_origin("not-a-repo"))

    def test_sitemap_follows_the_repository_name(self):
        import os
        import tempfile

        from rwh.pages import write_sitemap

        with tempfile.TemporaryDirectory() as tmp:
            os.environ["GITHUB_REPOSITORY"] = "abdulraheemoki/jobradar"
            try:
                write_sitemap(Path(tmp))
                text = (Path(tmp) / "sitemap.xml").read_text(encoding="utf-8")
            finally:
                os.environ.pop("GITHUB_REPOSITORY", None)
        self.assertIn("https://abdulraheemoki.github.io/jobradar/jobs/", text)
        self.assertNotIn("remote-work-hub", text)


class AgencyDirectoryTests(unittest.TestCase):
    GENERIC_LOCAL = {
        "info",
        "hello",
        "enquiries",
        "enquiry",
        "contact",
        "careers",
        "recruitment",
        "candidates",
        "jobs",
        "generalenquiries",
        "service.excellence",
    }
    FREE_MAIL = ("gmail.com", "yahoo.com", "hotmail.com", "outlook.com", "icloud.com", "aol.com", "live.com")

    def setUp(self):
        import json

        path = Path(__file__).resolve().parents[1] / "site" / "data" / "agencies.json"
        self.data = json.loads(path.read_text(encoding="utf-8"))

    def test_every_agency_cites_a_register_and_has_no_personal_contacts(self):
        import re

        agencies = self.data["agencies"]
        self.assertGreaterEqual(len(agencies), 1)
        mobile = re.compile(r"^(?:\+44\s?7|07)")
        for agency in agencies:
            register = agency.get("register") or {}
            source = register.get("sourceUrl") or ""
            self.assertTrue(source.startswith("https://"), agency["id"])
            if agency["country"] == "gb":
                house = register.get("companiesHouseUrl") or ""
                self.assertTrue(house.startswith("https://find-and-update.company-information.service.gov.uk/company/"), agency["id"])
                self.assertEqual(register.get("companiesHouseStatus"), "Active")
            email = (agency.get("email") or "").strip()
            if email:
                local, _, domain = email.partition("@")
                self.assertIn(local.lower(), self.GENERIC_LOCAL, agency["id"])
                self.assertNotIn(domain.lower(), self.FREE_MAIL, agency["id"])
                self.assertNotRegex(local, r"^[A-Z][a-z]+[._][A-Z][a-z]+$")
            phone = (agency.get("phone") or "").strip()
            self.assertFalse(mobile.match(phone.replace(" ", "")), agency["id"])
            blob = " ".join([
                agency.get("phone") or "",
                agency.get("email") or "",
                agency.get("website") or "",
                agency.get("candidateUrl") or "",
                agency.get("officesUrl") or "",
            ])
            self.assertNotIn("@gmail.", blob.lower())
            self.assertNotRegex(blob, r"\b(?:Mr|Mrs|Ms|Miss)\s+[A-Z][a-z]+")

    def test_countries_without_a_usable_match_are_named(self):
        omitted = {item["code"] for item in self.data["omitted"]}
        self.assertTrue({"ae", "sa", "qa", "kw", "ng"} <= omitted)
        for item in self.data["omitted"]:
            self.assertTrue(item["reason"])
            self.assertTrue(item["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
