"""Tests for bot copy, keyboards and settings."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from bot.config import Settings
from bot.keyboards import main_menu
from bot.texts import LANGUAGES, TEXTS, language_name, normalize_language, t


def buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


def test_all_languages_have_the_same_keys():
    base = set(TEXTS["ru"])
    assert set(TEXTS) == set(LANGUAGES)
    for lang in LANGUAGES:
        assert set(TEXTS[lang]) == base, lang


def test_text_formatting_and_escaping():
    text = t("ru", "start_guest", name="<Алишер>")
    assert "&lt;Алишер&gt;" in text
    assert "<Алишер>" not in text
    # Unknown keys fall back to the key rather than raising.
    assert t("en", "missing.key") == "missing.key"
    assert t("xx", "menu_help") == TEXTS["ru"]["menu_help"]


def test_language_helpers():
    assert normalize_language("en-US") == "en"
    assert normalize_language("de") == "ru"
    assert language_name("uz") == "O'zbek"


def test_main_menu_contains_webapp_when_https():
    markup = main_menu("ru", True, "https://quantix.test")
    web_apps = [button for button in buttons(markup) if button.web_app]
    assert web_apps
    assert web_apps[0].web_app.url == "https://quantix.test/telegram/app"


def test_main_menu_without_public_url_has_no_webapp():
    markup = main_menu("ru", True, "")
    assert not any(button.web_app for button in buttons(markup))
    # Local HTTP is not accepted by Telegram either.
    markup = main_menu("ru", True, "http://127.0.0.1:8000")
    assert not any(button.web_app for button in buttons(markup))


def test_settings_mini_app_url():
    settings = Settings(
        token="test-token",
        username="matrixs_solver_bot",
        public_base_url="https://quantix.test/",
        secret_key="secret",
    )
    assert settings.mini_app_url == "https://quantix.test/telegram/app"
    assert settings.site_url == "https://quantix.test"

    local = Settings(
        token="test-token",
        username="matrixs_solver_bot",
        public_base_url="",
        secret_key="secret",
    )
    assert local.mini_app_url == ""
    assert local.site_url == "http://127.0.0.1:8000"
