"""UI smoke test for the home direction cards.

Boots the real app on a loopback port and drives a headless Chromium, so the
photographic cards are checked the way a visitor sees them: assets decode,
the grid reflows, nothing overflows, and a card click reaches its section.

Skipped (not failed) when Playwright or its browser is unavailable, so the
suite stays green on machines without a headless browser.
"""
import threading

import pytest

sync_api = pytest.importorskip("playwright.sync_api", reason="playwright not installed")

from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402


@pytest.fixture(scope="module")
def live_url(isolated_database):
    app = create_app()
    app.config.update(TESTING=True, CSRF_ENABLED=False)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)


@pytest.fixture(scope="module")
def browser():
    try:
        instance = sync_api.sync_playwright().start()
        browser = instance.chromium.launch(headless=True)
    except Exception as exc:  # missing browser must skip, not fail
        pytest.skip(f"headless chromium unavailable: {exc}")
    yield browser
    browser.close()
    instance.stop()


def _open_cards(browser, live_url, width, height, scheme="dark"):
    page = browser.new_page(viewport={"width": width, "height": height}, color_scheme=scheme)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(live_url + "/#directions", wait_until="networkidle")
    page.eval_on_selector_all(".dir-card__media img", "els => els.forEach(i => i.loading = 'eager')")
    page.wait_for_function(
        "() => [...document.querySelectorAll('.dir-card__media img')].every(i => i.complete && i.naturalWidth > 0)",
        timeout=20000,
    )
    return page, errors


def test_cards_render_and_reflow(browser, live_url):
    for width, height, cols in ((1440, 900, 3), (820, 1180, 2), (390, 844, 1)):
        page, errors = _open_cards(browser, live_url, width, height)
        info = page.evaluate(
            """() => ({
              loaded: [...document.querySelectorAll('.dir-card__media img')].filter(i => i.complete && i.naturalWidth > 0).length,
              cols: getComputedStyle(document.querySelector('.dir-grid')).gridTemplateColumns.split(' ').length,
              overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
              ratio: (() => { const r = document.querySelector('.dir-card__media').getBoundingClientRect(); return r.width / r.height; })(),
              badge: getComputedStyle(document.querySelector('.dir-card__index')).color
            })"""
        )
        assert info["loaded"] == 6, f"{width}px: only {info['loaded']} card photos decoded"
        assert info["cols"] == cols, f"{width}px: expected {cols} columns, got {info['cols']}"
        assert not info["overflow"], f"{width}px: horizontal overflow"
        assert abs(info["ratio"] - 1.5) < 0.01, f"{width}px: artwork frame is cropped"
        assert info["badge"] == "rgb(238, 242, 247)", f"{width}px: index badge unreadable"
        assert not errors, f"{width}px: runtime errors {errors}"
        page.close()


def test_card_click_opens_its_section(browser, live_url):
    page, errors = _open_cards(browser, live_url, 1440, 900)
    page.locator("#directions").scroll_into_view_if_needed()
    page.click(".dir-card")
    # the site's page-transition script delays the navigation
    page.wait_for_url("**/library/**", timeout=8000)
    assert "linear-algebra" in page.url
    assert not errors
    page.close()
