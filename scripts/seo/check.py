"""Check the SEO output of a rendered Hugo site.

Usage: python3 -I scripts/seo/check.py PUBLIC_DIR BASE_URL

Exits 1 and prints one line per problem when any check fails. Standard library only,
so it runs inside the Nix build sandbox.
"""

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

SITEMAP_NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"

# Required properties per schema.org type the theme emits.
REQUIRED = {
    "BlogPosting": ["headline", "datePublished", "dateModified", "author", "image", "mainEntityOfPage", "publisher"],
    "VideoObject": ["name", "thumbnailUrl", "uploadDate"],
    "WebSite": ["name", "url"],
    "Person": ["name"],
    "ProfilePage": ["mainEntity"],
    "CollectionPage": ["name", "url"],
    "BreadcrumbList": ["itemListElement"],
    "ListItem": ["position", "name", "item"],
}

URL_KEYS = {"@id", "url"}


class Head(HTMLParser):
    """Collects the tags and the JSON-LD blocks the checks need."""

    def __init__(self):
        super().__init__()
        self.title = None
        self.titles = 0
        self.metas = []
        self.links = []
        self.ld = []
        self._in = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self.titles += 1
            self._in, self._buf = "title", []
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.links.append(a)
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._in, self._buf = "ld", []

    def handle_endtag(self, tag):
        if self._in == "title" and tag == "title":
            self.title = "".join(self._buf).strip()
            self._in = None
        elif self._in == "ld" and tag == "script":
            self.ld.append("".join(self._buf))
            self._in = None

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)

    def meta(self, key, value):
        return [m.get("content") for m in self.metas if m.get(key) == value]

    def link(self, rel):
        return [l.get("href") for l in self.links if l.get("rel") == rel]


def walk(node, path=""):
    """Yield (path, key, value) for every scalar in a JSON document."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, f"{path}.{k}")
            if not isinstance(v, (dict, list)):
                yield path, k, v
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, f"{path}[{i}]")


def types_of(node):
    """Yield every object with an @type, including nested ones and @graph members."""
    if isinstance(node, dict):
        if "@type" in node:
            yield node
        for v in node.values():
            yield from types_of(v)
    elif isinstance(node, list):
        for v in node:
            yield from types_of(v)


def page_url(base, rel):
    rel = rel.as_posix()
    if rel == "index.html":
        return base
    if rel.endswith("/index.html"):
        return base + rel[: -len("index.html")]
    return base + rel


def check_page(rel, html, base, errors):
    p = Head()
    p.feed(html)
    where = rel.as_posix()

    def err(msg):
        errors.append(f"{where}: {msg}")

    if p.titles != 1 or not p.title:
        err(f"expected one non-empty <title>, found {p.titles}")

    robots = ",".join(p.meta("name", "robots"))
    noindex = "noindex" in robots
    canonical = p.link("canonical")

    if where == "404.html":
        if not noindex:
            err("404 page must carry robots noindex")
        if canonical:
            err("404 page must not declare a canonical URL")
    else:
        if len(canonical) != 1:
            err(f"expected one canonical link, found {len(canonical)}")
        elif canonical[0] != page_url(base, rel):
            err(f"canonical {canonical[0]} does not match the page URL {page_url(base, rel)}")
        descriptions = p.meta("name", "description")
        if len(descriptions) != 1 or not (descriptions[0] or "").strip():
            err("expected one non-empty meta description")

    types = set()
    for block in p.ld:
        try:
            data = json.loads(block)
        except json.JSONDecodeError as e:
            err(f"JSON-LD does not parse: {e}")
            continue
        for path, key, value in walk(data):
            if isinstance(value, str) and len(value) >= 2 and value[0] == '"' and value[-1] == '"':
                err(f"JSON-LD {path}.{key} is double-encoded: {value[:60]}")
            if key in URL_KEYS and isinstance(value, str) and not re.match(r"https?://", value):
                err(f"JSON-LD {path}.{key} is not an absolute URL: {value[:60]}")
            if key.startswith("date") and isinstance(value, str) and value.startswith("0001-"):
                err(f"JSON-LD {path}.{key} is Hugo's zero date: {value}")
        for obj in types_of(data):
            t = obj["@type"]
            types.add(t)
            for prop in REQUIRED.get(t, []):
                if obj.get(prop) in (None, "", [], {}):
                    err(f"JSON-LD {t} lacks {prop}")

    og_type = p.meta("property", "og:type")
    is_article = og_type == ["article"]
    if is_article != ("BlogPosting" in types):
        err(f"og:type {og_type} disagrees with JSON-LD types {sorted(types)}")

    descriptions = p.meta("name", "description")
    return noindex, p.title, descriptions[0] if descriptions else None


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    root = Path(sys.argv[1])
    base = sys.argv[2].rstrip("/") + "/"
    errors = []

    pages = {}
    for path in sorted(root.rglob("*.html")):
        html = path.read_text(encoding="utf-8")
        if re.search(r'<meta http-equiv="?refresh', html, re.I):
            continue  # Hugo alias redirect
        rel = path.relative_to(root)
        pages[page_url(base, rel)] = (rel, *check_page(rel, html, base, errors))
    if not pages:
        errors.append(f"{root}: no HTML pages found")

    sitemap = root / "sitemap.xml"
    locs = []
    if sitemap.exists():
        locs = [e.text for e in ET.parse(sitemap).getroot().iter(f"{SITEMAP_NS}loc")]
    else:
        errors.append("sitemap.xml is missing")
    for loc in locs:
        if loc not in pages:
            errors.append(f"sitemap.xml: {loc} has no rendered page")
        elif pages[loc][1]:
            errors.append(f"sitemap.xml: {loc} is noindex but listed")
    listed = set(locs)
    for url, (rel, noindex, _, _) in pages.items():
        if not noindex and url not in listed and rel.as_posix() != "404.html":
            errors.append(f"{rel.as_posix()}: indexable page missing from sitemap.xml")

    robots = root / "robots.txt"
    if not robots.exists():
        errors.append("robots.txt is missing")
    else:
        lines = [l.split("#", 1)[0].strip() for l in robots.read_text(encoding="utf-8").splitlines()]
        if f"Sitemap: {base}sitemap.xml" not in lines:
            errors.append(f"robots.txt does not point at {base}sitemap.xml")
        if any(re.fullmatch(r"Disallow:\s*/", l, re.I) for l in lines):
            errors.append("robots.txt disallows the whole site")

    # Search engines treat indexable pages that share a title or description as duplicates.
    for field, index in (("title", 2), ("description", 3)):
        seen = {}
        for url, entry in pages.items():
            if not entry[1] and entry[index]:
                seen.setdefault(entry[index], []).append(url)
        for value, urls in seen.items():
            if len(urls) > 1:
                errors.append(f"duplicate {field} {value[:60]!r} on {', '.join(urls)}")

    for e in errors:
        print(e)
    print(f"checked {len(pages)} pages, {len(locs)} sitemap URLs: {len(errors)} problem(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
