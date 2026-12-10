"""Small security helpers for the account cabinet.

The project intentionally keeps dependencies minimal, so CSRF protection and
one-time code generation live here instead of pulling in Flask-WTF.
"""
import hashlib
import hmac
import secrets

from flask import abort, request, session

CSRF_SESSION_KEY = "_csrf_token"
EMAIL_CODE_ALPHABET = "0123456789"
LINK_CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def get_csrf_token():
    """Return the per-session CSRF token, creating it on first use."""
    token = session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


def validate_csrf():
    """Abort with 400 when the submitted token is missing or invalid."""
    submitted = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
    expected = session.get(CSRF_SESSION_KEY)
    if not submitted or not expected or not hmac.compare_digest(str(submitted), str(expected)):
        abort(400, description="Invalid CSRF token")


def wants_json(req=None):
    """True when the caller is script-driven and must receive JSON, not HTML.

    Fetch/XHR calls from the cabinet send the CSRF header or ask for JSON; a
    browser form post does neither and keeps the normal HTML error pages.
    """
    req = req if req is not None else request
    if req.headers.get("X-CSRF-Token") or req.headers.get("X-Requested-With") == "XMLHttpRequest":
        return True
    if "application/json" in (req.headers.get("Accept") or ""):
        return True
    return req.path.startswith(("/api/", "/account/avatar"))


def generate_email_code():
    return "".join(secrets.choice(EMAIL_CODE_ALPHABET) for _ in range(6))


def generate_link_code():
    return "".join(secrets.choice(LINK_CODE_ALPHABET) for _ in range(8))


def hash_code(code, secret):
    """Hash a one-time code with the application secret as a pepper."""
    payload = "{}:{}".format(secret or "", code or "").encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def code_matches(code, stored_hash, secret):
    if not code or not stored_hash:
        return False
    return hmac.compare_digest(hash_code(code, secret), str(stored_hash))
