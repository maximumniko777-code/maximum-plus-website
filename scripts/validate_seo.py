#!/usr/bin/env python3
"""Validate MAXIMUM+ organic-search landing pages using only the Python stdlib."""
from html.parser import HTMLParser
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "https://maximum-plus-website.onrender.com"
PAGES = [
    "index.html",
    "santehnika-mykolaiv.html",
    "elektryka-mykolaiv.html",
    "opalennia-mykolaiv.html",
    "dostavka-montazh-mykolaiv.html",
]

class SEOParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.description = ""
        self.canonical = ""
        self.h1_count = 0
        self.links = []
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta" and attrs.get("name", "").lower() == "description":
            self.description = attrs.get("content", "")
        elif tag == "link" and attrs.get("rel", "").lower() == "canonical":
            self.canonical = attrs.get("href", "")
        elif tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data.strip()

def fail(message):
    print(f"ERROR: {message}")
    sys.exit(1)

parsed = {}
for page in PAGES:
    path = ROOT / page
    if not path.is_file():
        fail(f"Missing page: {page}")
    parser = SEOParser()
    parser.feed(path.read_text(encoding="utf-8"))
    if not parser.title:
        fail(f"Missing title: {page}")
    if not parser.description:
        fail(f"Missing meta description: {page}")
    if parser.h1_count != 1:
        fail(f"Expected exactly one H1 in {page}; found {parser.h1_count}")
    expected = f"{DOMAIN}/" if page == "index.html" else f"{DOMAIN}/{page}"
    if parser.canonical != expected:
        fail(f"Unexpected canonical in {page}: {parser.canonical!r}")
    parsed[page] = parser

titles = [p.title for p in parsed.values()]
descriptions = [p.description for p in parsed.values()]
if len(set(titles)) != len(titles):
    fail("Page titles must be unique")
if len(set(descriptions)) != len(descriptions):
    fail("Meta descriptions must be unique")

ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
try:
    sitemap = ET.parse(ROOT / "sitemap.xml")
except (ET.ParseError, OSError) as exc:
    fail(f"Invalid sitemap.xml: {exc}")
urls = {node.text for node in sitemap.findall(".//sm:loc", ns)}
for page in PAGES:
    url = f"{DOMAIN}/" if page == "index.html" else f"{DOMAIN}/{page}"
    if url not in urls:
        fail(f"Missing sitemap URL: {url}")

home_links = parsed["index.html"].links
for page in PAGES[1:]:
    if f"/{page}" not in home_links:
        fail(f"Homepage must link to /{page}")

print(f"SEO validation passed: {len(PAGES)} pages, unique metadata, canonical URLs, sitemap, and internal links.")
