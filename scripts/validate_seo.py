#!/usr/bin/env python3
"""Validate MAXIMUM+ organic-search pages using only the Python standard library."""
from html.parser import HTMLParser
from pathlib import Path
import json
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
SERVICE_PAGES = PAGES[1:]

class SEOParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.description = ""
        self.canonical = ""
        self.og = {}
        self.jsonld = []
        self.h1_count = 0
        self.links = []
        self.in_title = False
        self.in_jsonld = False
        self.jsonld_parts = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta" and attrs.get("name", "").lower() == "description":
            self.description = attrs.get("content", "")
        elif tag == "meta" and attrs.get("property", "").lower().startswith("og:"):
            self.og[attrs["property"].lower()] = attrs.get("content", "")
        elif tag == "link" and attrs.get("rel", "").lower() == "canonical":
            self.canonical = attrs.get("href", "")
        elif tag == "a" and attrs.get("href"):
            self.links.append(attrs["href"])
        elif tag == "script" and attrs.get("type", "").lower() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_parts = []

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script" and self.in_jsonld:
            raw = "".join(self.jsonld_parts).strip()
            if raw:
                try:
                    self.jsonld.append(json.loads(raw))
                except json.JSONDecodeError as exc:
                    self.jsonld.append({"__invalid_json__": str(exc)})
            self.in_jsonld = False
            self.jsonld_parts = []

    def handle_data(self, data):
        if self.in_title:
            self.title += data.strip()
        if self.in_jsonld:
            self.jsonld_parts.append(data)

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
    for field in ("og:title", "og:description", "og:url"):
        if not parser.og.get(f"property"):
            pass
        if not parser.og.get(field):
            fail(f"Missing {field} metadata: {page}")
    if parser.og["og:url"] != expected:
        fail(f"Open Graph URL must match canonical in {page}")
    if not parser.jsonld:
        fail(f"Missing JSON-LD structured data: {page}")
    if any("__invalid_json__" in item for item in parser.jsonld):
        fail(f"Invalid JSON-LD syntax: {page}")
    if page in SERVICE_PAGES:
        services = [item for item in parser.jsonld if item.get("@type") == "Service"]
        if not services:
            fail(f"Missing Service structured data: {page}")
        service = services[0]
        if not service.get("name") or not service.get("description"):
            fail(f"Service name/description missing: {page}")
        area = service.get("areaServed", {})
        if area.get("@type") != "City" or area.get("name") != "Миколаїв":
            fail(f"Service area must identify Mykolaiv: {page}")
        provider = service.get("provider", {})
        if provider.get("@type") != "Organization" or provider.get("name") != "MAXIMUM+":
            fail(f"Service provider must identify MAXIMUM+: {page}")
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
for page in SERVICE_PAGES:
    if f"/{page}" not in home_links:
        fail(f"Homepage must link to /{page}")

print(f"SEO validation passed: {len(PAGES)} pages, Open Graph, JSON-LD, canonical URLs, sitemap, and internal links.")
