#!/usr/bin/env python3
"""
Rebuilds two search-engine files from your content lists:
  1. the plain-HTML fallback list inside index.html (between the SEO-FALLBACK markers)
  2. sitemap.xml (home page, resume, every PDF, and the main photos)

Run it after adding or removing anything in videos.js, game-notes.js or articles.js:
    python3 update-seo.py
Visitors never see the fallback list; it is only for crawlers that skip JavaScript.
"""
import re, datetime, html, pathlib
from urllib.parse import quote

ROOT = pathlib.Path(__file__).parent
SITE = "https://kyledbeene.com/"

def load(name):
    txt = (ROOT / name).read_text(encoding="utf-8")
    txt = re.sub(r"/\*.*?\*/", "", txt, flags=re.S)       # block comments
    txt = re.sub(r"^\s*//.*$", "", txt, flags=re.M)        # line comments
    items = []
    for block in re.findall(r"\{(.*?)\}", txt, flags=re.S):
        d = {k: v.replace('\\"', '"') for k, v in re.findall(r'(\w+):\s*"((?:[^"\\]|\\.)*)"', block)}
        if d:
            items.append(d)
    return items

videos, notes, articles = load("videos.js"), load("game-notes.js"), load("articles.js")
e = html.escape

# 1. fallback list in index.html
parts = ['<noscript>']
if videos:
    parts.append('<h3>Videos</h3><ul>')
    for v in videos:
        parts.append(f'<li><a href="https://www.youtube.com/watch?v={e(v["id"])}">{e(v["title"])}</a> — {e(v.get("desc",""))}</li>')
    parts.append('</ul>')
if notes:
    parts.append('<h3>Game notes</h3><ul>')
    for n in notes:
        parts.append(f'<li><a href="{e(quote(n["pdf"]))}">{e(n["title"])}</a> — {e(n.get("desc",""))}</li>')
    parts.append('</ul>')
if articles:
    parts.append('<h3>Feature articles</h3><ul>')
    for a in articles:
        parts.append(f'<li><a href="{e(quote(a["pdf"]))}">{e(a["title"])}</a> — {e(a.get("desc",""))}</li>')
    parts.append('</ul>')
parts.append('<p><a href="Kyle%20Beene%20Resume.pdf">Resume (PDF)</a></p></noscript>')
block = "\n".join(parts)

idx = ROOT / "index.html"
page = idx.read_text(encoding="utf-8")
start, end = "<!-- SEO-FALLBACK-START -->", "<!-- SEO-FALLBACK-END -->"
pattern = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
assert pattern.search(page), "SEO-FALLBACK markers not found in index.html"
idx.write_text(pattern.sub(lambda m: f"{start}\n{block}\n    {end}", page), encoding="utf-8")

# 2. sitemap.xml
today = datetime.date.today().isoformat()
photos = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "images").glob("*.jpg")) + ["IMG_2785.jpg"]
lines = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
         f'  <url>\n    <loc>{SITE}</loc>\n    <lastmod>{today}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>1.0</priority>']
for ph in photos:
    lines.append(f'    <image:image><image:loc>{SITE}{e(quote(ph))}</image:loc></image:image>')
lines.append('  </url>')
pdfs = ["Kyle Beene Resume.pdf"] + [d["pdf"] for d in notes + articles]
for pdf in dict.fromkeys(pdfs):
    lines.append(f'  <url>\n    <loc>{SITE}{e(quote(pdf))}</loc>\n    <lastmod>{today}</lastmod>\n    <priority>0.5</priority>\n  </url>')
lines.append('</urlset>')
(ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"Updated: {len(videos)} videos, {len(notes)} game notes, {len(articles)} articles, {len(pdfs)} PDFs in sitemap")
