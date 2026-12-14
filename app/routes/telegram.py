"""Telegram mini app, one-time site login and JSON API.

The page itself is a thin shell: the mini-app JavaScript asks Telegram for
``initData`` and exchanges it for a short-lived Quantix session. This keeps
the same Flask session and the same SQLite database as the main site.
"""
from __future__ import annotations

import hmac

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.models.user import User
from app.routes.auth import _record_login_safely
from app.services.account import (
    MAX_BIO,
    MAX_CITY,
    normalize_birth_date,
)
from app.services.security import CSRF_SESSION_KEY, get_csrf_token
from app.services.telegram import (
    consume_login_token,
    create_miniapp_session,
    get_bot_user,
    get_miniapp_session,
    issue_login_token,
    profile_payload,
    revoke_miniapp_session,
    revoke_user_miniapp_sessions,
    set_bot_user_account,
    site_login_url,
    verify_init_data,
)

bp = Blueprint("telegram", __name__)


def _json_error(code: str, status: int = 400, **extra):
    payload = {"ok": False, "error": code}
    payload.update(extra)
    return jsonify(payload), status


def _public_base_url() -> str:
    configured = (current_app.config.get("PUBLIC_BASE_URL") or "").strip().rstrip("/")
    if configured:
        return configured
    return request.url_root.rstrip("/")


def _bot_username() -> str:
    return current_app.config.get("TELEGRAM_BOT_USERNAME", "").lstrip("@")


def _bearer_token() -> str:
    auth = request.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return (request.headers.get("X-Quantix-Token") or "").strip()


def _current_miniapp_user() -> tuple[User | None, str | None]:
    """Resolve the user from a bearer mini-app session or the Flask session."""
    token = _bearer_token()
    if token:
        stored = get_miniapp_session(token)
        if not stored:
            return None, None
        user = User.get_by_id(stored.get("user_id"))
        if not user or not user.telegram_chat_id:
            return None, None
        if stored.get("chat_id") and str(stored["chat_id"]) != str(user.telegram_chat_id):
            return None, None
        return user, token

    if g.user:
        user = User.get_by_id(g.user["id"])
        if user:
            return user, None
    return None, None


def _csrf_ok(token: str | None) -> bool:
    """Bearer sessions are not cookie-authenticated, so CSRF is not needed."""
    if token:
        return True
    submitted = (
        request.headers.get("X-CSRF-Token")
        or (request.get_json(silent=True) or {}).get("csrf_token")
        or ""
    )
    expected = session.get(CSRF_SESSION_KEY)
    return bool(
        submitted
        and expected
        and hmac.compare_digest(str(submitted), str(expected))
    )


def _profile_response(user: User, token: str | None = None):
    bot_user = get_bot_user(user.telegram_chat_id) if user.telegram_chat_id else None
    data = {
        "linked": bool(user.telegram_chat_id),
        "profile": profile_payload(user, bot_user),
        "bot_username": _bot_username(),
        "public_base_url": _public_base_url(),
        "csrf_token": get_csrf_token(),
    }
    if token:
        data["token"] = token
    return jsonify({"ok": True, "data": data})


# ---------------------------------------------------------------------------
# Mini app page and one-time site login
# ---------------------------------------------------------------------------
@bp.route("/telegram/app")
def miniapp():
    response = current_app.make_response(
        render_template(
            "telegram/app.html",
            telegram_bot_username=_bot_username(),
            public_base_url=_public_base_url(),
            telegram_app=True,
        )
    )
    response.headers["Cache-Control"] = "no-store"
    return response


@bp.route("/telegram/login/<token>")
def login_with_token(token):
    user_id = consume_login_token(token, purpose="site")
    if not user_id:
        flash("Ссылка для входа недействительна или истекла. Запросите новую в боте.", "error")
        return redirect(url_for("auth.login"))

    user = User.get_by_id(user_id)
    if not user:
        flash("Пользователь не найден", "error")
        return redirect(url_for("auth.login"))

    session.clear()
    session["user_id"] = user.id
    session["user_phone"] = user.phone
    _record_login_safely(user)
    flash(f"Вы вошли через Telegram, {user.first_name}!", "success")
    return redirect(url_for("auth.profile"))


# ---------------------------------------------------------------------------
# Mini app API
# ---------------------------------------------------------------------------
@bp.route("/api/telegram/miniapp/session", methods=["POST"])
def miniapp_session():
    payload = request.get_json(silent=True) or {}
    init_data = (
        (payload.get("init_data") or "").strip()
        or (request.headers.get("X-Telegram-Init-Data") or "").strip()
    )

    # Local browser testing / already authenticated site session.
    if not init_data:
        if g.user:
            user = User.get_by_id(g.user["id"])
            if user:
                return _profile_response(user)
        return _json_error("init_data_required", 401)

    verified = verify_init_data(
        init_data,
        current_app.config.get("TELEGRAM_BOT_TOKEN", ""),
        max_age=int(current_app.config.get("TELEGRAM_INITDATA_MAX_AGE", 86400) or 86400),
    )
    if not verified:
        return _json_error("invalid_init_data", 401)

    telegram_user = verified.get("user") or {}
    telegram_id = telegram_user.get("id")
    if not telegram_id:
        return _json_error("invalid_init_data", 401)

    user = User.get_by_telegram_chat(telegram_id)
    if not user:
        return jsonify(
            {
                "ok": True,
                "data": {
                    "linked": False,
                    "telegram": {
                        "id": telegram_id,
                        "first_name": telegram_user.get("first_name") or "",
                        "last_name": telegram_user.get("last_name") or "",
                        "username": telegram_user.get("username") or "",
                        "language_code": telegram_user.get("language_code") or "",
                    },
                    "bot_username": _bot_username(),
                    "public_base_url": _public_base_url(),
                },
            }
        )

    session.clear()
    session["user_id"] = user.id
    session["user_phone"] = user.phone
    session["telegram_chat_id"] = str(telegram_id)
    _record_login_safely(user)
    token = create_miniapp_session(
        user.id,
        telegram_id,
        days=int(current_app.config.get("TELEGRAM_MINIAPP_SESSION_DAYS", 7) or 7),
    )
    return _profile_response(user, token=token)


@bp.route("/api/telegram/miniapp/me", methods=["GET"])
def miniapp_me():
    user, _token = _current_miniapp_user()
    if not user:
        return _json_error("auth_required", 401)
    return _profile_response(user)


@bp.route("/api/telegram/miniapp/profile", methods=["POST"])
def miniapp_profile():
    user, token = _current_miniapp_user()
    if not user:
        return _json_error("auth_required", 401)
    if not _csrf_ok(token):
        return _json_error("csrf_failed", 400)

    payload = request.get_json(silent=True) or {}
    first_name = (payload.get("first_name") or "").strip()
    last_name = (payload.get("last_name") or "").strip()
    patronymic = (payload.get("patronymic") or "").strip() or None
    city = (payload.get("city") or "").strip() or None
    bio = (payload.get("bio") or "").strip() or None
    birth_date, birth_error = normalize_birth_date(payload.get("birth_date"))

    errors = []
    if not first_name:
        errors.append("first_name_required")
    if not last_name:
        errors.append("last_name_required")
    if len(first_name) > 50 or len(last_name) > 50 or len(patronymic or "") > 50:
        errors.append("name_too_long")
    if city and len(city) > MAX_CITY:
        errors.append("city_too_long")
    if bio and len(bio) > MAX_BIO:
        errors.append("bio_too_long")
    if birth_error == "invalid":
        errors.append("birth_date_invalid")
    elif birth_error == "future":
        errors.append("birth_date_future")
    elif birth_error == "old":
        errors.append("birth_date_old")

    if errors:
        return _json_error("validation", 400, fields=errors)

    user.update_profile(
        first_name,
        last_name,
        patronymic,
        user.phone,
        city,
        birth_date or None,
        bio,
    )
    return _profile_response(user)


@bp.route("/api/telegram/miniapp/password", methods=["POST"])
def miniapp_password():
    user, token = _current_miniapp_user()
    if not user:
        return _json_error("auth_required", 401)
    if not _csrf_ok(token):
        return _json_error("csrf_failed", 400)

    payload = request.get_json(silent=True) or {}
    current_password = payload.get("current_password") or ""
    new_password = payload.get("new_password") or ""
    confirm_password = payload.get("confirm_password") or ""

    errors = []
    if user.password_set and not user.check_password(current_password):
        errors.append("current_password_invalid")
    if len(new_password) < 8:
        errors.append("password_too_short")
    if new_password != confirm_password:
        errors.append("passwords_mismatch")
    if user.password_set and current_password and current_password == new_password:
        errors.append("password_same")

    if errors:
        return _json_error("validation", 400, fields=errors)

    user.set_password(new_password)
    return jsonify(
        {
            "ok": True,
            "data": {
                "message": "password_updated",
                "profile": profile_payload(user, get_bot_user(user.telegram_chat_id)),
            },
        }
    )


@bp.route("/api/telegram/miniapp/site-link", methods=["POST"])
def miniapp_site_link():
    user, token = _current_miniapp_user()
    if not user:
        return _json_error("auth_required", 401)
    if not _csrf_ok(token):
        return _json_error("csrf_failed", 400)

    minutes = int(current_app.config.get("TELEGRAM_LOGIN_TTL_MINUTES", 10) or 10)
    raw = issue_login_token(
        user.id,
        user.telegram_chat_id,
        purpose="site",
        ttl_minutes=minutes,
    )
    return jsonify(
        {
            "ok": True,
            "data": {
                "url": site_login_url(_public_base_url(), raw),
                "expires_minutes": minutes,
            },
        }
    )


@bp.route("/api/telegram/miniapp/logout", methods=["POST"])
def miniapp_logout():
    _user, token = _current_miniapp_user()
    if token:
        revoke_miniapp_session(token)
    session.clear()
    return jsonify({"ok": True, "data": {"logged_out": True}})


@bp.route("/api/telegram/miniapp/unlink", methods=["POST"])
def miniapp_unlink():
    user, token = _current_miniapp_user()
    if not user:
        return _json_error("auth_required", 401)
    if not _csrf_ok(token):
        return _json_error("csrf_failed", 400)

    payload = request.get_json(silent=True) or {}
    if payload.get("confirm") is not True:
        return _json_error("confirmation_required", 400)

    chat_id = user.telegram_chat_id
    user.unlink_telegram()
    if chat_id:
        set_bot_user_account(chat_id, None)
    revoke_user_miniapp_sessions(user.id)
    if token:
        revoke_miniapp_session(token)
    session.clear()
    return jsonify({"ok": True, "data": {"unlinked": True}})
