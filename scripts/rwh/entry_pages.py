"""Static entry-level pages, their JSON, and share images."""

from __future__ import annotations

import html
from pathlib import Path

from rwh.curated import PLACES, headline, split_curated
from rwh.pages import SITE_NAME, pages_origin


def write_entry_pages(site: Path, jobs: list[dict], updated_at: str) -> None:
    origin = pages_origin()
    for place in PLACES:
        confirmed, check = split_curated(place["code"], jobs)
        payload = {
            "slug": place["slug"],
            "phrase": place["phrase"],
            "tab": place["tab"],
            "updatedAt": updated_at,
            "confirmedCount": len(confirmed),
            "checkCount": len(check),
            "headline": headline(len(confirmed), place["phrase"], updated_at),
            "confirmed": confirmed,
            "check": check,
            "places": [{"slug": item["slug"], "tab": item["tab"], "phrase": item["phrase"]} for item in PLACES],
        }
        folder = site / "entry-level" / place["slug"]
        folder.mkdir(parents=True, exist_ok=True)
        _write_json(folder / "jobs.json", payload)
        # Also under data/ so the home page can fetch one file with the other JSON.
        data_dir = site / "data" / "entry-level"
        data_dir.mkdir(parents=True, exist_ok=True)
        _write_json(data_dir / f"{place['slug']}.json", payload)
        write_preview(folder / "preview.png", len(confirmed), place["phrase"], payload["headline"])
        folder.joinpath("index.html").write_text(
            _page_html(place, payload, origin),
            encoding="utf-8",
        )


def _write_json(path: Path, payload: dict) -> None:
    import json

    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _page_html(place: dict, payload: dict, origin: str | None) -> str:
    title = payload["headline"]
    full_title = f"{title} · {SITE_NAME}"
    description = (
        f"Internships, graduate roles, traineeships and assistant jobs you can do from {place['phrase']}. "
        "Senior, manager, director and VP roles are left out."
    )
    prefix = "../../"
    root = "../../"
    page_path = f"entry-level/{place['slug']}/"
    image = f"{prefix}entry-level/{place['slug']}/preview.png"
    social = (
        f'<meta property="og:site_name" content="{SITE_NAME}">\n'
        f'<meta property="og:title" content="{html.escape(full_title)}">\n'
        f'<meta property="og:description" content="{html.escape(description)}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{html.escape(full_title)}">\n'
        f'<meta name="twitter:description" content="{html.escape(description)}">\n'
    )
    if origin:
        url = f"{origin}/{page_path}"
        picture = f"{origin}/entry-level/{place['slug']}/preview.png"
        social += (
            f'<link rel="canonical" href="{url}">\n'
            f'<meta property="og:url" content="{url}">\n'
            f'<meta property="og:image" content="{picture}">\n'
            f'<meta name="twitter:image" content="{picture}">\n'
        )
    else:
        social += f'<meta property="og:image" content="{image}">\n'
    nav = _nav(root, place["slug"])
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{html.escape(description)}">
<meta name="theme-color" content="#122421">
<meta name="application-name" content="{SITE_NAME}">
{social}<title>{html.escape(full_title)}</title>
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="manifest" href="{prefix}manifest.webmanifest">
<link rel="stylesheet" href="{prefix}assets/styles.css">
</head>
<body data-page="entry" data-place="{place['slug']}">
<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
<div class="wrap bar">
<a class="brand" href="{root}">Job<span>Radar</span></a>
<p class="updated">Updated <time data-updated>…</time></p>
</div>
{nav}
</header>
<main id="content" class="page"><div class="wrap" id="app">
<h1>{html.escape(title)}</h1>
<div class="skeleton" aria-busy="true" aria-label="Loading">
<span class="sk sk-line"></span>
<span class="sk sk-card"></span>
<span class="sk sk-card"></span>
</div>
</div></main>
<footer class="site-footer"><div class="wrap">
<p>{SITE_NAME}. A short list of entry-level roles. Senior, manager, director and VP jobs are left out.</p>
<p>Last updated <time data-updated>…</time>.</p>
</div></footer>
<script src="{prefix}assets/app.js" defer></script>
</body>
</html>
"""


def _nav(root: str, slug: str) -> str:
    def current(name: str) -> str:
        return ' aria-current="page"' if name == "entry" else ""

    return f"""<nav class="wrap nav" aria-label="Primary">
<a href="{root}">Home</a>
<a href="{root}entry-level/{slug}/"{current("entry")}>Entry level</a>
<a href="{root}jobs/">All jobs</a>
<a href="{root}companies/">Companies</a>
<a href="{root}agencies/">Agencies</a>
<a href="{root}#directory">Directory</a>
<a href="{root}about/">How it works</a>
</nav>"""


def write_preview(path: Path, count: int, phrase: str, headline_text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        _pillow_preview(path, count, phrase, headline_text)
    except Exception:
        _flat_preview(path)


def _pillow_preview(path: Path, count: int, phrase: str, headline_text: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (1200, 630), "#122421")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 18, 630), fill="#f4e3c0")
    serif = _font("/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf", 72)
    sans = _font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 36)
    small = _font("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
    draw.text((72, 90), "JobRadar", font=sans, fill="#f4e3c0")
    draw.text((72, 180), str(count), font=serif, fill="#fffdf8")
    role = "entry-level role" if count == 1 else "entry-level roles"
    draw.text((72, 290), role, font=sans, fill="#fffdf8")
    draw.text((72, 350), f"you can do from {phrase}", font=sans, fill="#fffdf8")
    draw.text((72, 520), headline_text, font=small, fill="#f4e3c0")
    image.save(path, "PNG")


def _font(path: str, size: int):
    from PIL import ImageFont

    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _flat_preview(path: Path) -> None:
    """A valid PNG card when Pillow is not installed. No text."""
    import struct
    import zlib

    width, height = 1200, 630
    row = b"\x00" + (b"\x12\x24\x21" * width)
    data = zlib.compress(row * height)
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    path.write_bytes(png)
