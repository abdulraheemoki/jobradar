"""Write the static HTML shells. Data is loaded in the browser."""

from __future__ import annotations

from pathlib import Path

PAGES = [
    ("index.html", "home", None, "Remote Work Hub", 0),
    ("jobs/index.html", "jobs", None, "Live jobs · Remote Work Hub", 1),
    ("companies/index.html", "companies", None, "Companies · Remote Work Hub", 1),
    ("company/index.html", "company", None, "Company · Remote Work Hub", 1),
    ("articles/index.html", "section", "articles-posts", "Articles & posts · Remote Work Hub", 1),
    ("videos/index.html", "section", "videos", "Videos · Remote Work Hub", 1),
    ("books/index.html", "section", "books", "Books · Remote Work Hub", 1),
    ("humour/index.html", "section", "humor", "Humour · Remote Work Hub", 1),
    ("job-boards/index.html", "section", "job-boards", "Job boards · Remote Work Hub", 1),
    ("aggregators/index.html", "section", "job-boards-aggregators", "Job board aggregators · Remote Work Hub", 1),
    ("housing/index.html", "section", "housing", "Housing · Remote Work Hub", 1),
    ("relocation/index.html", "section", "relocation-incentives", "Relocation incentives · Remote Work Hub", 1),
    ("interviewing/index.html", "section", "interviewing", "Interviewing · Remote Work Hub", 1),
    ("events/index.html", "section", "events", "Events · Remote Work Hub", 1),
    ("newsletters/index.html", "section", "newsletters", "Newsletters · Remote Work Hub", 1),
    ("podcasts/index.html", "section", "podcasts", "Podcasts · Remote Work Hub", 1),
    ("qa/index.html", "section", "qa", "Q&A · Remote Work Hub", 1),
    ("communities/index.html", "section", "communities", "Communities · Remote Work Hub", 1),
    ("conferences/index.html", "section", "conferences", "Conferences · Remote Work Hub", 1),
    ("tools/index.html", "section", "tools", "Tools · Remote Work Hub", 1),
    ("law/index.html", "section", "law-finance", "Law & finance · Remote Work Hub", 1),
    ("others/index.html", "section", "others", "Others · Remote Work Hub", 1),
    ("country-boards/index.html", "section", "country-boards", "Country job boards · Remote Work Hub", 1),
    ("about/index.html", "about", None, "How this works · Remote Work Hub", 1),
    ("s/index.html", "section", None, "Directory · Remote Work Hub", 1),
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
    "about/",
]


def write_pages(site: Path) -> None:
    for relative, page, section, title, depth in PAGES:
        prefix = "../" * depth
        root = "../" * depth if depth else "./"
        section_attr = f' data-section="{section}"' if section else ""
        heading = {
            "home": "Jobs, kept current.",
            "jobs": "Live jobs",
            "companies": "Companies",
            "company": "Company",
        }.get(page, title.split(" · ")[0])
        def current(name: str) -> str:
            active = page == name or (page == "company" and name == "companies")
            return ' aria-current="page"' if active else ""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Live remote, hybrid, and on-site jobs, plus the remote-work directory. Built for a search across the UK, Kuwait, Saudi Arabia, the UAE, Qatar, and Nigeria.">
<meta name="theme-color" content="#122421">
<title>{title}</title>
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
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
<a class="brand" href="{root}">Remote <span>Work Hub</span></a>
<p class="updated">Updated <time data-updated>…</time></p>
</div>
<nav class="wrap nav" aria-label="Primary">
<a href="{root}"{current("home")}>Home</a>
<a href="{root}jobs/"{current("jobs")}>Jobs</a>
<a href="{root}companies/"{current("companies")}>Companies</a>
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
    (site / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\nSitemap: https://abdulraheemoki.github.io/remote-work-hub/sitemap.xml\n",
        encoding="utf-8",
    )
    (site / "404.html").write_text(
        """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Page not found · Remote Work Hub</title>
<style>
body{margin:0;font-family:Georgia,serif;background:#f3efe6;color:#1c1915}
main{max-width:36rem;margin:0 auto;padding:3rem 1.25rem}
a{color:#0e6b62}
</style>
</head>
<body>
<main>
<h1>That page is not on the hub.</h1>
<p><a href="https://abdulraheemoki.github.io/remote-work-hub/">Back to Remote Work Hub</a></p>
</main>
</body>
</html>
""",
        encoding="utf-8",
    )


def write_sitemap(site: Path) -> None:
    base = "https://abdulraheemoki.github.io/remote-work-hub/"
    urls = "\n".join(f"  <url><loc>{base}{path}</loc></url>" for path in SITEMAP_PATHS)
    xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{urls}
</urlset>
"""
    (site / "sitemap.xml").write_text(xml, encoding="utf-8")
