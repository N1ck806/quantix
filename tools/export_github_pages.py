"""Export the running Flask pages as static HTML for GitHub Pages.

GitHub Pages serves static files only. It does not run Python.
This script downloads the guest pages from the local server,
rewrites absolute links (/static/..., /library/...) to relative
links, and writes them to the repository root:

    /            -> index.html
    /library/    -> library/index.html
    /library/x   -> library/x/index.html

Run the local server first (PORT=8001), then:
    .venv\\Scripts\\python tools\\export_github_pages.py
"""
from __future__ import annotations

import posixpath
import re
import urllib.request
from collections import deque
from pathlib import Path
from urllib.parse import urljoin, urlparse

BASE = "http://127.0.0.1:8001"
ROOT = Path(__file__).resolve().parent.parent
REPO_URL = "https://github.com/N1ck806/quantix"

HREF_RE = re.compile(r'href="(/[^"]*)"')
SRC_RE = re.compile(r'src="(/[^"]*)"')
ACTION_RE = re.compile(r'action="(/[^"]*)"')

# Pages that need the Flask server (PDF report) cannot be exported.
SKIP_PREFIXES = ("/report/", "/api/", "/static/", "/telegram/")
MAX_PAGES = 40


def fetch(url: str) -> str:
    with urllib.request.urlopen(url, timeout=20) as resp:  # follows redirects
        return resp.read().decode("utf-8", errors="replace")


def page_to_file(url_path: str) -> Path:
    clean = url_path.strip("/")
    if not clean:
        return ROOT / "index.html"
    return ROOT / clean / "index.html"


def rel_link(from_file: Path, url_path: str) -> str:
    """Relative link from from_file to the exported file for url_path."""
    target = page_to_file(url_path)
    start = from_file.parent
    rel = posixpath.relpath(target, start)
    rel = rel.replace("\\", "/")
    if not rel.startswith("."):
        rel = "./" + rel
    return rel


def static_link(from_file: Path, url_path: str) -> str:
    start = from_file.parent
    target = ROOT / "static" / url_path[len("/static/") :]
    rel = posixpath.relpath(target, start).replace("\\", "/")
    if not rel.startswith("."):
        rel = "./" + rel
    return rel


def page_path(raw: str) -> str:
    """Strip query string / fragment and return the path only."""
    return urlparse(raw).path


def rewrite(html: str, from_file: Path, pages: set[str]) -> str:
    def fix(raw: str) -> str:
        path = page_path(raw)
        suffix = raw[len(path) :]  # ?v=1 etc.
        if path.startswith("/static/"):
            return static_link(from_file, path) + suffix
        if path.startswith(SKIP_PREFIXES[:2]):
            return REPO_URL
        if path in pages:
            return rel_link(from_file, path) + suffix
        if path.startswith("/"):
            return rel_link(from_file, path) + suffix
        return raw

    html = HREF_RE.sub(lambda m: f'href="{fix(m.group(1))}"', html)
    html = SRC_RE.sub(lambda m: f'src="{fix(m.group(1))}"', html)
    html = ACTION_RE.sub(lambda m: f'action="{fix(m.group(1))}"', html)
    return html


def collect_links(html: str) -> list[str]:
    links = []
    for raw in HREF_RE.findall(html) + SRC_RE.findall(html):
        path = page_path(raw)
        if path.startswith("/") and not path.startswith(SKIP_PREFIXES):
            links.append(path)
    return links


def main() -> None:
    queue: deque[str] = deque(["/"])
    seen: set[str] = set(queue)
    pages: dict[str, str] = {}

    while queue and len(pages) < MAX_PAGES:
        path = queue.popleft()
        try:
            html = fetch(urljoin(BASE, path))
        except Exception as exc:  # server down or route error
            print(f"skip {path}: {exc}")
            continue
        pages[path] = html
        for link in collect_links(html):
            if link not in seen:
                seen.add(link)
                queue.append(link)
        print(f"fetched {path} ({len(html)} bytes)")

    for path, html in pages.items():
        out = page_to_file(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rewrite(html, out, set(pages)), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}")

    print(f"done: {len(pages)} pages")


if __name__ == "__main__":
    main()
