"""Regression tests for the settings → preferences pipeline.

Every key in the browser engine's DEFAULTS must survive the account sync
round trip, because that is what carries a change from one device/page to
another. The static checks guard the two CSS variables that used to be set
but never consumed (glass and shadows), so a setting can never again be
written by JS and ignored by every stylesheet.
"""
from pathlib import Path

from conftest import csrf_token_for

ROOT = Path(__file__).resolve().parent.parent
PREFS_JS = (ROOT / "static" / "js" / "core" / "preferences.js").read_text(encoding="utf-8")
ALL_CSS = "\n".join(
    p.read_text(encoding="utf-8", errors="ignore")
    for p in sorted((ROOT / "static" / "css").rglob("*.css"))
)


def _default_keys():
    import re
    block = re.search(r"var DEFAULTS = \{(.*?)\n  \};", PREFS_JS, re.S)
    assert block, "DEFAULTS block not found in preferences.js"
    return re.findall(r"^\s{4}(\w+):", block.group(1), re.M)


def test_every_preference_key_round_trips_through_account_sync(auth_client):
    from app.services import preferences as service

    payload = {key: "probe-value" for key in _default_keys()}
    saved, revision = service.save(1, payload)
    assert revision
    for key in _default_keys():
        assert saved.get(key) == "probe-value", key

    data, loaded_revision = service.load(1)
    assert loaded_revision == revision
    for key in _default_keys():
        assert data.get(key) == "probe-value", key


def test_preferences_endpoint_login_and_round_trip(app, auth_client):
    # A fresh client is needed for the anonymous leg: ``auth_client`` shares
    # the module-scoped client instance and already has a user_id in session.
    with app.test_client() as anonymous:
        assert anonymous.get("/account/preferences").status_code == 302

    payload = {key: "probe" for key in _default_keys()}
    headers = {"X-CSRF-Token": csrf_token_for(auth_client)}
    response = auth_client.post("/account/preferences", json={"preferences": payload}, headers=headers)
    assert response.status_code == 200, response.get_data(as_text=True)
    body = response.get_json()
    assert body["ok"] is True
    assert body["count"] == len(_default_keys())
    assert body["rev"]

    response = auth_client.get("/account/preferences")
    assert response.status_code == 200
    data = response.get_json()
    assert data["ok"] is True
    assert data["rev"] == body["rev"]
    for key in _default_keys():
        assert data["preferences"].get(key) == "probe", key


def test_glass_and_shadow_variables_are_consumed_by_css():
    # --glass-opacity must feed the surface colours, --shadow-intensity the
    # shadow alphas. Both fixes live in base.css; assert the consumption so a
    # future cleanup cannot silently disconnect them again.
    assert "var(--glass-opacity" in ALL_CSS
    assert "var(--shadow-intensity" in ALL_CSS
    assert "--surface-1:" in ALL_CSS and "calc(78% * var(--glass-opacity" in ALL_CSS
    assert "calc(0.45 * var(--shadow-intensity" in ALL_CSS


def test_animation_fps_setting_reaches_background_css():
    assert 'data-anim-fps="30"' in ALL_CSS


def test_language_change_is_applied_immediately_in_engine():
    assert "if (key === 'language') applyLanguagePref(value);" in PREFS_JS


def test_autosave_setting_gates_account_sync():
    assert "if (read('autoSave') === '1') scheduleSync()" in PREFS_JS
