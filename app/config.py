import os
from typing import ClassVar


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")
    DEBUG = False
    TESTING = False
    # Set to false only in tests; every state-changing request needs a valid
    # CSRF token otherwise. See app/__init__.py::enforce_csrf.
    CSRF_ENABLED = _env_bool("CSRF_ENABLED", True)
    LANGUAGES: ClassVar[tuple[str, ...]] = ("ru", "uz", "en")
    DEFAULT_LANGUAGE = "ru"
    # A material may carry up to 12 attachments plus a 4 MB cover, and a
    # multipart body also carries boundaries, headers and the CSRF field. The
    # transport limit therefore covers the whole request; the real per-file and
    # per-material limits live in app/services/uploads.py so the route can
    # answer with a friendly error instead of a raw 413.
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "sqlite:///quantix.db")

    # Account cabinet / email confirmation
    ACCOUNT_CODE_TTL_MINUTES = int(os.environ.get("ACCOUNT_CODE_TTL_MINUTES", "15") or 15)
    ACCOUNT_SHOW_DEV_CODES = _env_bool("ACCOUNT_SHOW_DEV_CODES", False)

    MAIL_SERVER = os.environ.get("MAIL_SERVER", "")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", "587") or 587)
    MAIL_USE_TLS = _env_bool("MAIL_USE_TLS", True)
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "")
    MAIL_TIMEOUT = int(os.environ.get("MAIL_TIMEOUT", "10") or 10)
    # When True, missing SMTP is a loud startup error (email confirm required).
    REQUIRE_VERIFIED_EMAIL = _env_bool("REQUIRE_VERIFIED_EMAIL", False)

    # Telegram bot linking
    TELEGRAM_BOT_USERNAME = os.environ.get("TELEGRAM_BOT_USERNAME", "").lstrip("@")
    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_WEBHOOK_SECRET = os.environ.get("TELEGRAM_WEBHOOK_SECRET", "")
    TELEGRAM_LINK_TTL_MINUTES = int(os.environ.get("TELEGRAM_LINK_TTL_MINUTES", "10") or 10)
    TELEGRAM_LOGIN_TTL_MINUTES = int(os.environ.get("TELEGRAM_LOGIN_TTL_MINUTES", "10") or 10)
    TELEGRAM_MINIAPP_SESSION_DAYS = int(os.environ.get("TELEGRAM_MINIAPP_SESSION_DAYS", "7") or 7)
    TELEGRAM_INITDATA_MAX_AGE = int(os.environ.get("TELEGRAM_INITDATA_MAX_AGE", "86400") or 86400)

    # Public URL of the site (filled by run.py from the cloudflared tunnel).
    PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")

    # Session cookies: Telegram WebApp runs on HTTPS, but local development
    # still uses http://127.0.0.1, so "secure" is opt-in.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _env_bool("SESSION_COOKIE_SECURE", False)
