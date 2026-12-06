"""Write the static HTML shells. Data is loaded in the browser."""

from __future__ import annotations

import json
import os
from pathlib import Path

SITE_NAME = "JobRadar"
TAGLINE = (
    "Remote and on-site jobs in the UK, the Gulf, and Nigeria, with visa sponsorship marked."
)

PAGES = [
    ("index.html", "home", None, SITE_NAME, 0),
    ("jobs/index.html", "jobs", None, "Live jobs", 1),
    ("companies/index.html", "companies", None, "Companies", 1),
    ("company/index.html", "company", None, "Company", 1),
    ("articles/index.html", "section", "articles-posts", "Articles & posts", 1),
    ("videos/index.html", "section", "videos", "Videos", 1),
    ("books/index.html", "section", "books", "Books", 1),
    ("humour/index.html", "section", "humor", "Humour", 1),
    ("job-boards/index.html", "section", "job-boards", "Job boards", 1),
    ("aggregators/index.html", "section", "job-boards-aggregators", "Job board aggregators", 1),
    ("housing/index.html", "section", "housing", "Housing", 1),
    ("relocation/index.html", "section", "relocation-incentives", "Relocation incentives", 1),
    ("interviewing/index.html", "section", "interviewing", "Interviewing", 1),
    ("events/index.html", "section", "events", "Events", 1),
    ("newsletters/index.html", "section", "newsletters", "Newsletters", 1),
    ("podcasts/index.html", "section", "podcasts", "Podcasts", 1),
    ("qa/index.html", "section", "qa", "Q&A", 1),
    ("communities/index.html", "section", "communities", "Communities", 1),
    ("conferences/index.html", "section", "conferences", "Conferences", 1),
    ("tools/index.html", "section", "tools", "Tools", 1),
    ("law/index.html", "section", "law-finance", "Law & finance", 1),
    ("others/index.html", "section", "others", "Others", 1),
    ("country-boards/index.html", "section", "country-boards", "Country job boards", 1),
    ("government/index.html", "section", "government-portals", "Government & official portals", 1),
    ("agencies/index.html", "agencies", None, "Verified recruitment agencies", 1),
    ("about/index.html", "about", None, "How this works", 1),
    ("s/index.html", "section", None, "Directory", 1),
]

SITEMAP_PATHS = [
    "",
    "jobs/",
    "companies/",
    "articles/",
    "videos/",
    "books/",
    "humour/",
    "job-boards/",
    "aggregators/",
    "housing/",
    "relocation/",
    "interviewing/",
    "events/",
    "newsletters/",
    "podcasts/",
    "qa/",
    "communities/",
    "conferences/",
    "tools/",
    "law/",
    "others/",
    "country-boards/",
    "government/",
    "agencies/",
    "about/",
    "entry-level/uk/",
    "entry-level/nigeria/",
    "entry-level/uae/",
    "entry-level/saudi-arabia/",
    "entry-level/qatar/",
    "entry-level/kuwait/",
]


def pages_origin(repository: str | None = None) -> str | None:
    """Absolute site origin for this repository, with no trailing slash.

    GitHub Actions sets GITHUB_REPOSITORY. A project site is
    https://owner.github.io/<repo> and follows a repository rename.
    A user site named owner.github.io is served at the root.
    """
    if repository is None:
        repository = os.environ.get("GITHUB_REPOSITORY", "")
    repository = (repository or "").strip().strip("/")
    if "/" not in repository:
        return None
    owner, name = repository.split("/", 1)
    owner = owner.strip()
    name = name.strip()
    if not owner or not name:
        return None
    if name.lower() == f"{owner}.github.io".lower():
        return f"https://{owner}.github.io"
    return f"https://{owner}.github.io/{name}"


def write_pages(site: Path) -> None:
    origin = pages_origin()
    for relative, page, section, title, depth in PAGES:
        prefix = "../" * depth
        root = "../" * depth if depth else "./"
        section_attr = f' data-section="{section}"' if section else ""
        full_title = title if title == SITE_NAME else f"{title} · {SITE_NAME}"
        heading = {
            "home": "Entry-level jobs you can do from the UK",
            "jobs": "Live jobs",
            "companies": "Companies",
            "company": "Company",
            "agencies": "Verified recruitment agencies",
        }.get(page, title)
        page_path = "" if relative == "index.html" else str(Path(relative).parent).replace("\\", "/") + "/"
        social = (
            f'<meta property="og:site_name" content="{SITE_NAME}">\n'
            f'<meta property="og:title" content="{full_title}">\n'
            f'<meta property="og:description" content="{TAGLINE}">\n'
            f'<meta property="og:type" content="website">\n'
            f'<meta name="twitter:card" content="summary">\n'
        )
        if origin:
            url = f"{origin}/{page_path}"
            social += f'<link rel="canonical" href="{url}">\n<meta property="og:url" content="{url}">\n'
        def current(name: str) -> str:
            active = page == name or (page == "company" and name == "companies")
            return ' aria-current="page"' if active else ""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{TAGLINE}">
<meta name="theme-color" content="#122421">
<meta name="application-name" content="{SITE_NAME}">
{social}<title>{full_title}</title>
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{prefix}manifest.webmanifest">
<link rel="stylesheet" href="{prefix}assets/styles.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,560;9..144,680&family=Source+Sans+3:wght@400;600;700&display=swap" media="print" onload="this.media='all'">
<noscript><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,560;9..144,680&family=Source+Sans+3:wght@400;600;700&display=swap"></noscript>
</head>
<body data-page="{page}"{section_attr}>
<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
<div class="wrap bar">
<a class="brand" href="{root}">Job<span>Radar</span></a>
<p class="updated">Updated <time data-updated>…</time></p>
</div>
<nav class="wrap nav" aria-label="Primary">
<a href="{root}"{current("home")}>Home</a>
<a href="{root}entry-level/uk/"{current("entry")}>Entry level</a>
<a href="{root}jobs/"{current("jobs")}>All jobs</a>
<a href="{root}companies/"{current("companies")}>Companies</a>
<a href="{root}agencies/"{current("agencies")}>Agencies</a>
<a href="{root}#directory">Directory</a>
<a href="{root}about/"{current("about")}>How it works</a>
</nav>
</header>
<main id="content" class="page"><div class="wrap" id="app">
<h1>{heading}</h1>
<div class="skeleton" aria-busy="true" aria-label="Loading">
<span class="sk sk-line"></span>
<span class="sk sk-card"></span>
<span class="sk sk-card"></span>
</div>
</div></main>
<footer class="site-footer"><div class="wrap">
<p>{SITE_NAME}. {TAGLINE}</p>
<p>Job listings stay on their original sites. The directory is from <a href="https://github.com/lukasz-madon/awesome-remote-job">awesome-remote-job</a> (CC0).</p>
<p>Last updated <time data-updated>…</time>.</p>
</div></footer>
<noscript><p class="noscript">Turn on JavaScript to browse the jobs and directory. The site is static and needs no account.</p></noscript>
<script src="{prefix}assets/app.js" defer></script>
</body>
</html>
"""
        path = site / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(html, encoding="utf-8")
    (site / ".nojekyll").write_text("", encoding="utf-8")
    (site / "manifest.webmanifest").write_text(
        json.dumps(
            {
                "name": SITE_NAME,
                "short_name": SITE_NAME,
                "description": TAGLINE,
                "start_url": "./",
                "scope": "./",
                "display": "browser",
                "background_color": "#f3efe6",
                "theme_color": "#122421",
                "icons": [
                    {
                        "src": "assets/favicon.svg",
                        "sizes": "any",
                        "type": "image/svg+xml",
                        "purpose": "any",
                    }
                ],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    sitemap_line = f"Sitemap: {origin}/sitemap.xml\n" if origin else "Sitemap: sitemap.xml\n"
    (site / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n" + sitemap_line,
        encoding="utf-8",
    )
    (site / "404.html").write_text(
        f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found · {SITE_NAME}</title>
<style>
body{{margin:0;font-family:Georgia,serif;background:#f3efe6;color:#1c1915}}
main{{max-width:36rem;margin:0 auto;padding:3rem 1.25rem}}
a{{color:#0e6b62}}
</style>
</head>
<body>
<main>
<h1>That page is not on {SITE_NAME}.</h1>
<p><a id="home" href="/">Back to {SITE_NAME}</a></p>
</main>
<script>
(function () {{
  var bits = location.pathname.split("/").filter(Boolean);
  var home = document.getElementById("home");
  if (bits.length >= 2) home.href = "/" + bits[0] + "/";
}})();
</script>
</body>
</html>
""",
        encoding="utf-8",
    )


def write_sitemap(site: Path) -> None:
    origin = pages_origin()
    locs = []
    for path in SITEMAP_PATHS:
        if origin:
            locs.append(f"{origin}/{path}")
        else:
            locs.append("./" if path == "" else path)
    urls = "\n".join(f"  <url><loc>{loc}</loc></url>" for loc in locs)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
"""
    (site / "sitemap.xml").write_text(xml, encoding="utf-8")
