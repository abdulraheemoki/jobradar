#!/usr/bin/env python3
"""Unit tests for parsing, categories, regions, and dedupe. No network."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from rwh.classify import classify, regions_from_text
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
