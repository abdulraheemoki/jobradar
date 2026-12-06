#!/usr/bin/env python3
"""Unit tests for parsing, categories, regions, and dedupe. No network."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rwh.classify import classify, classify_level, clean_location, clean_salary, regions_from_text, salary_text
from rwh.merge import dedupe
from rwh.parse_readme import parse_readme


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
        self.assertEqual(classify("Product Designer"), "design")
        self.assertEqual(classify("Backend Engineer"), "software")
        self.assertEqual(classify("Office Coordinator"), "other")
        self.assertEqual(classify("Sales Development Representative"), "other")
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


class CleanupTests(unittest.TestCase):
    def test_location_and_salary(self):
        self.assertEqual(clean_location("United Kingdom, 0"), "United Kingdom")
        self.assertEqual(clean_location("Spain, 0, 1"), "Spain")
        self.assertEqual(clean_location("Canada, United States, -10, -9, 5.5"), "Canada, United States")
        self.assertEqual(clean_location("Anywhere in the World"), "Anywhere in the World")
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


class DedupeTests(unittest.TestCase):
    def test_merges_sources_and_prefers_board_apply_link(self):
        jobs = [
            {
                "title": "Marketing Manager",
                "company": "Acme Inc.",
                "applyUrl": "https://acme.example/jobs/1",
                "postedAt": "2026-12-06T00:00:00Z",
                "location": "Remote",
                "regions": ["Unspecified"],
                "category": "marketing",
                "snippet": "",
                "sourceId": "company",
                "sourceName": "Acme",
            },
            {
                "title": "Marketing Manager",
                "company": "Acme",
                "applyUrl": "https://remotive.com/remote-jobs/marketing-manager",
                "postedAt": "2026-12-05T00:00:00Z",
                "location": "Worldwide",
                "regions": ["Worldwide"],
                "category": "marketing",
                "snippet": "Write campaigns.",
                "sourceId": "remotive",
                "sourceName": "Remotive",
            },
        ]
        merged = dedupe(jobs)
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["applyUrl"], "https://remotive.com/remote-jobs/marketing-manager")
        self.assertEqual({source["id"] for source in merged[0]["sources"]}, {"company", "remotive"})
        self.assertEqual(merged[0]["regions"], ["Worldwide"])
        self.assertEqual(merged[0]["postedAt"], "2026-12-06T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
