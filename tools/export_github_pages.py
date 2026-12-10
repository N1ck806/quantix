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

import os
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
# Auth pages must NOT be exported as working forms: GitHub Pages has no
# server, so POST gives "405 Not Allowed". They stay in the repo for
# reference but link to the local app instead (see STATIC_ONLY below).
FORM_PAGES = ("/auth/login", "/auth/register")
STATIC_NOTICE = (
    '<p class="qx-pages-notice" style="margin:0 0 16px;padding:12px 16px;border:1px solid #475569;border-radius:10px;background:#0f172a;color:#e2e8f0;line-height:1.5">'
    'Статичная версия на GitHub Pages. Вход и регистрация работают только в полной версии: запустите <code>.venv\\Scripts\\python run.py</code> и откройте <a href="http://127.0.0.1:8001/auth/login" style="color:#38bdf8">http://127.0.0.1:8001/auth/login</a>.'
    "</p>"
)
MAX_PAGES = 40


def fetch(url: str) -> str:
    with urllib.request.urlopen(url, timeout=20) as resp:  # follows redirects
        return resp.read().decode("utf-8", errors="replace")


def page_to_file(url_path: str) -> Path:
    clean = url_path.strip("/")
    if not clean:
        return ROOT / "index.html"
    return ROOT / clean / "index.html"


def _rel(target: Path, start: Path) -> str:
    rel = os.path.relpath(str(target), str(start)).replace("\\", "/")
    if not rel.startswith("."):
        rel = "./" + rel
    return rel


def rel_link(from_file: Path, url_path: str) -> str:
    """Relative link from from_file to the exported file for url_path."""
    return _rel(page_to_file(url_path), from_file.parent)


def static_link(from_file: Path, url_path: str) -> str:
    target = ROOT / "static" / url_path[len("/static/") :]
    return _rel(target, from_file.parent)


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


def neutralize_forms(html: str) -> str:
    """Make POST forms on GitHub Pages harmless: no 405 error."""
    def form_repl(m: re.Match) -> str:
        tag = m.group(0)
        return tag.replace(
            'method="POST"', 'method="GET" data-pages-static="1"'
        ).replace("method='POST'", "method='GET' data-pages-static='1'")

    html = re.sub(r"<form\b[^>]*>", form_repl, html, flags=re.I)
    # Insert a short notice right after the opening <main> / first form card.
    if "qx-pages-notice" not in html:
        html = html.replace("<main", STATIC_NOTICE + "<main", 1) if "<main" in html else STATIC_NOTICE + html
    # JS submit handlers would show a loader and then POST anyway; stop them.
    html = html.replace(
        "form.addEventListener('submit'",
        "form.addEventListener('submit', (e) => { e.preventDefault(); "
        "alert('Вход работает только в полной версии. Запустите run.py и откройте http://127.0.0.1:8001/auth/login'); }, true); form.addEventListener('submit'",
        1,
    )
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
        exported = rewrite(html, out, set(pages))
        if path in FORM_PAGES:
            exported = neutralize_forms(exported)
        out.write_text(exported, encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)}")

    print(f"done: {len(pages)} pages")


if __name__ == "__main__":
    main()
