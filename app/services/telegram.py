"""Shared Telegram helpers used by both the Flask site and the aiogram bot.

The module deliberately has no Flask dependency: the bot runs in a separate
process and only needs the SQLite database plus the bot token. Flask routes
call the same functions, so linking, one-time login links and mini-app
sessions always stay in sync.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
from datetime import datetime
from urllib.parse import parse_qsl

from app.models.user import (
    User,
    expires_string,
    get_db,
    normalize_phone,
    now_string,
)
from app.services.security import hash_code

SUPPORTED_LANGUAGES = ("ru", "uz", "en")
DEFAULT_LANGUAGE = "ru"


# ---------------------------------------------------------------------------
# Small utilities
# ---------------------------------------------------------------------------
def mask_phone(phone: str | None) -> str:
    """Return a privacy-friendly phone representation."""
    value = (phone or "").strip()
    if not value:
        return "—"
    digits = "".join(ch for ch in value if ch.isdigit())
    if len(digits) < 7:
        return value
    return f"+{digits[:3]} {digits[3:5]} *** {digits[-4:-2]} {digits[-2:]}"


def initials(first_name: str | None, last_name: str | None) -> str:
    letters = []
    for value in (first_name or "", last_name or ""):
        value = value.strip()
        if value:
            letters.append(value[0].upper())
    return "".join(letters) or "Q"


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _is_future(value: str | None) -> bool:
    if not value:
        return False
    try:
        parsed = datetime.strptime(str(value)[:19], "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return False
    return parsed > datetime.now()


def _row_to_dict(row) -> dict | None:
    return dict(row) if row is not None else None


# ---------------------------------------------------------------------------
# Telegram WebApp initData validation
# ---------------------------------------------------------------------------
def verify_init_data(init_data: str, bot_token: str, max_age: int = 86400) -> dict | None:
    """Validate Telegram WebApp initData using the documented HMAC scheme.

    Returns the parsed payload (including ``user``) or ``None`` when the
    signature is missing, invalid, or stale.
    """
    if not init_data or not bot_token:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True, strict_parsing=False))
    except ValueError:
        return None

    received_hash = pairs.pop("hash", "")
    if not received_hash:
        return None

    data_check_string = "\n".join(
        f"{key}={value}" for key, value in sorted(pairs.items())
    )
    secret_key = hmac.new(
        b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256
    ).digest()
    expected_hash = hmac.new(
        secret_key, data_check_string.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash):
        return None

    try:
        auth_date = int(pairs.get("auth_date") or 0)
    except (TypeError, ValueError):
        return None
    if not auth_date:
        return None
    if max_age and (datetime.now().timestamp() - auth_date) > max_age:
        return None

    payload = dict(pairs)
    payload["auth_date"] = auth_date
    raw_user = pairs.get("user")
    if raw_user:
        try:
            payload["user"] = json.loads(raw_user)
        except (TypeError, ValueError):
            return None
    return payload


def user_from_init_data(init_data: str, bot_token: str, max_age: int = 86400) -> User | None:
    """Resolve a linked Quantix user from Telegram WebApp initData."""
    payload = verify_init_data(init_data, bot_token, max_age=max_age)
    if not payload:
        return None
    telegram_user = payload.get("user") or {}
    telegram_id = telegram_user.get("id")
    if not telegram_id:
        return None
    return User.get_by_telegram_chat(telegram_id)


# ---------------------------------------------------------------------------
# One-time site login tokens
# ---------------------------------------------------------------------------
def issue_login_token(
    user_id: int,
    chat_id: int | str | None = None,
    purpose: str = "site",
    ttl_minutes: int = 10,
) -> str:
    """Create a one-time token and return the raw value (never stored)."""
    raw = secrets.token_urlsafe(32)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO telegram_login_tokens "
            "(token_hash, user_id, chat_id, purpose, expires_at) VALUES (?, ?, ?, ?, ?)",
            (
                _hash_token(raw),
                int(user_id),
                str(chat_id) if chat_id is not None else None,
                purpose,
                expires_string(ttl_minutes),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return raw


def consume_login_token(raw: str, purpose: str = "site") -> int | None:
    """Consume a one-time token and return the user id, or ``None``."""
    if not raw:
        return None
    token_hash = _hash_token(raw)
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM telegram_login_tokens WHERE token_hash = ? AND purpose = ? "
            "AND used_at IS NULL LIMIT 1",
            (token_hash, purpose),
        ).fetchone()
        if not row or not _is_future(row["expires_at"]):
            return None
        conn.execute(
            "UPDATE telegram_login_tokens SET used_at = ? WHERE id = ?",
            (now_string(), row["id"]),
        )
        conn.commit()
        return int(row["user_id"])
    finally:
        conn.close()


def site_login_url(base_url: str, raw_token: str) -> str:
    return "{}/telegram/login/{}".format((base_url or "").rstrip("/"), raw_token)


# ---------------------------------------------------------------------------
# Mini-app sessions (cookie-free fallback for Telegram webviews)
# ---------------------------------------------------------------------------
def create_miniapp_session(
    user_id: int,
    chat_id: int | str | None = None,
    days: int = 7,
) -> str:
    raw = secrets.token_urlsafe(32)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO telegram_miniapp_sessions "
            "(token_hash, user_id, chat_id, expires_at) VALUES (?, ?, ?, ?)",
            (
                _hash_token(raw),
                int(user_id),
                str(chat_id) if chat_id is not None else None,
                expires_string(days * 24 * 60),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return raw


def get_miniapp_session(raw: str) -> dict | None:
    if not raw:
        return None
    token_hash = _hash_token(raw)
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM telegram_miniapp_sessions WHERE token_hash = ? "
            "AND revoked_at IS NULL LIMIT 1",
            (token_hash,),
        ).fetchone()
        if not row or not _is_future(row["expires_at"]):
            return None
        conn.execute(
            "UPDATE telegram_miniapp_sessions SET last_seen_at = ? WHERE id = ?",
            (now_string(), row["id"]),
        )
        conn.commit()
        return dict(row)
    finally:
        conn.close()


def revoke_miniapp_session(raw: str) -> None:
    if not raw:
        return
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_miniapp_sessions SET revoked_at = ? "
            "WHERE token_hash = ? AND revoked_at IS NULL",
            (now_string(), _hash_token(raw)),
        )
        conn.commit()
    finally:
        conn.close()


def revoke_user_miniapp_sessions(user_id: int) -> None:
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_miniapp_sessions SET revoked_at = ? "
            "WHERE user_id = ? AND revoked_at IS NULL",
            (now_string(), int(user_id)),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Bot user state
# ---------------------------------------------------------------------------
def get_bot_user(chat_id: int | str) -> dict | None:
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM telegram_bot_users WHERE chat_id = ?", (str(chat_id),)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def upsert_bot_user(
    chat_id: int | str,
    telegram_user_id: int | str | None = None,
    username: str | None = None,
    first_name: str | None = None,
    last_name: str | None = None,
    language: str | None = None,
) -> dict:
    chat_key = str(chat_id)
    tg_key = str(telegram_user_id) if telegram_user_id is not None else chat_key
    lang = language if language in SUPPORTED_LANGUAGES else None
    conn = get_db()
    try:
        existing = conn.execute(
            "SELECT chat_id FROM telegram_bot_users WHERE chat_id = ?", (chat_key,)
        ).fetchone()
        if existing:
            # Language is changed explicitly via the /language menu; a normal
            # update must not overwrite the user's choice.
            conn.execute(
                "UPDATE telegram_bot_users SET telegram_user_id = ?, username = ?, "
                "first_name = COALESCE(?, first_name), last_name = COALESCE(?, last_name), "
                "updated_at = ? WHERE chat_id = ?",
                (
                    tg_key,
                    username,
                    first_name,
                    last_name,
                    now_string(),
                    chat_key,
                ),
            )
        else:
            conn.execute(
                "INSERT INTO telegram_bot_users "
                "(chat_id, telegram_user_id, username, first_name, last_name, language, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    chat_key,
                    tg_key,
                    username,
                    first_name or "",
                    last_name or "",
                    lang or DEFAULT_LANGUAGE,
                    now_string(),
                ),
            )
        conn.commit()
    finally:
        conn.close()
    return get_bot_user(chat_key) or {}


def set_bot_user_state(chat_id: int | str, state: str) -> None:
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_bot_users SET state = ?, updated_at = ? WHERE chat_id = ?",
            (state, now_string(), str(chat_id)),
        )
        conn.commit()
    finally:
        conn.close()


def set_bot_user_language(chat_id: int | str, language: str) -> str:
    lang = language if language in SUPPORTED_LANGUAGES else DEFAULT_LANGUAGE
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_bot_users SET language = ?, updated_at = ? WHERE chat_id = ?",
            (lang, now_string(), str(chat_id)),
        )
        conn.commit()
    finally:
        conn.close()
    return lang


def set_bot_user_account(chat_id: int | str, user_id: int | None) -> None:
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_bot_users SET user_id = ?, state = 'idle', updated_at = ? "
            "WHERE chat_id = ?",
            (int(user_id) if user_id is not None else None, now_string(), str(chat_id)),
        )
        conn.commit()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Linking: phone confirmation requests
# ---------------------------------------------------------------------------
def create_link_request(
    chat_id: int | str,
    telegram_user_id: int | str | None,
    phone: str,
    mode: str = "link",
    user_id: int | None = None,
    ttl_minutes: int = 10,
) -> str | None:
    normalized = normalize_phone(phone)
    if not normalized or mode not in ("link", "create"):
        return None
    nonce = secrets.token_urlsafe(18)
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO telegram_link_requests "
            "(nonce, chat_id, telegram_user_id, phone, mode, user_id, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                nonce,
                str(chat_id),
                str(telegram_user_id) if telegram_user_id is not None else None,
                normalized,
                mode,
                int(user_id) if user_id is not None else None,
                expires_string(ttl_minutes),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return nonce


def get_link_request(nonce: str) -> dict | None:
    if not nonce:
        return None
    conn = get_db()
    try:
        row = conn.execute(
            "SELECT * FROM telegram_link_requests WHERE nonce = ? LIMIT 1", (nonce,)
        ).fetchone()
        return _row_to_dict(row)
    finally:
        conn.close()


def close_link_request(nonce: str, status: str = "cancelled") -> None:
    if not nonce:
        return
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_link_requests SET status = ? WHERE nonce = ? AND status = 'pending'",
            (status, nonce),
        )
        conn.commit()
    finally:
        conn.close()


def close_pending_link_requests(chat_id: int | str, status: str = "cancelled") -> None:
    """Invalidate older phone-confirmation prompts before sending a new one."""
    conn = get_db()
    try:
        conn.execute(
            "UPDATE telegram_link_requests SET status = ? "
            "WHERE chat_id = ? AND status = 'pending'",
            (status, str(chat_id)),
        )
        conn.commit()
    finally:
        conn.close()


def _link_user(user: User, chat_id: int | str, username: str | None, phone_verified: bool) -> tuple[bool, str | None]:
    if User.telegram_chat_in_use(chat_id, exclude_id=user.id):
        return False, "chat_in_use"
    try:
        user.link_telegram(chat_id, username, phone_verified=phone_verified)
    except sqlite3.IntegrityError:
        return False, "chat_in_use"
    set_bot_user_account(chat_id, user.id)
    return True, None


def link_user_account(
    user: User,
    chat_id: int | str,
    username: str | None,
    phone_verified: bool = True,
) -> tuple[bool, str | None]:
    """Link an existing Quantix account to a Telegram chat."""
    if user.telegram_chat_id and str(user.telegram_chat_id) != str(chat_id):
        return False, "account_linked_elsewhere"
    if str(user.telegram_chat_id or "") == str(chat_id):
        set_bot_user_account(chat_id, user.id)
        return True, "already_linked"
    return _link_user(user, chat_id, username, phone_verified)


def link_with_code(
    chat_id: int | str,
    username: str | None,
    code: str,
    secret_key: str,
    phone_verified: bool = False,
) -> tuple[User | None, str | None]:
    """Link using the 8-character code generated on the site."""
    code = (code or "").strip().upper()
    if not code:
        return None, "invalid_code"
    user = User.find_by_telegram_code(hash_code(code, secret_key))
    if not user:
        return None, "invalid_code"
    ok, error = link_user_account(user, chat_id, username, phone_verified=phone_verified)
    if not ok:
        return None, error
    return user, error


def create_account_from_telegram(
    chat_id: int | str,
    username: str | None,
    first_name: str,
    last_name: str,
    phone: str,
    language: str = DEFAULT_LANGUAGE,
) -> tuple[User | None, str | None]:
    """Create a Quantix account for a Telegram user after phone confirmation."""
    normalized = normalize_phone(phone)
    if not normalized:
        return None, "invalid_phone"
    if User.get_by_phone(normalized):
        return None, "phone_exists"

    safe_first = (first_name or "").strip()[:50] or "Quantix"
    safe_last = (last_name or "").strip()[:50] or "Telegram"
    temporary_password = secrets.token_urlsafe(24)
    user = User.create(
        safe_first,
        safe_last,
        None,
        normalized,
        temporary_password,
        password_set=False,
    )
    if not user:
        return None, "phone_exists"
    ok, error = _link_user(user, chat_id, username, phone_verified=True)
    if not ok:
        User.delete(user.id)
        return None, error
    set_bot_user_language(chat_id, language)
    return user, None


def confirm_link_request(nonce: str, chat_id: int | str) -> tuple[User | None, str | None]:
    """Confirm a pending phone link request for this chat."""
    request = get_link_request(nonce)
    if not request:
        return None, "not_found"
    if str(request.get("chat_id")) != str(chat_id):
        return None, "not_found"
    if request.get("status") != "pending":
        return None, "already_processed"
    if not _is_future(request.get("expires_at")):
        close_link_request(nonce, "expired")
        return None, "expired"

    bot_user = get_bot_user(chat_id) or {}
    username = bot_user.get("username")
    mode = request.get("mode")
    if mode == "link":
        user = User.get_by_id(request.get("user_id"))
        if not user:
            close_link_request(nonce, "failed")
            return None, "user_not_found"
        ok, error = link_user_account(user, chat_id, username, phone_verified=True)
        if not ok:
            return None, error
        user.mark_telegram_phone_verified()
    elif mode == "create":
        user, error = create_account_from_telegram(
            chat_id,
            username,
            bot_user.get("first_name") or "",
            bot_user.get("last_name") or "",
            request.get("phone") or "",
            bot_user.get("language") or DEFAULT_LANGUAGE,
        )
        if error:
            return None, error
    else:
        close_link_request(nonce, "failed")
        return None, "invalid_mode"

    close_link_request(nonce, "confirmed")
    return user, None


# ---------------------------------------------------------------------------
# Presentation payloads
# ---------------------------------------------------------------------------
def _member_days(created_at: str | None) -> int:
    if not created_at:
        return 0
    try:
        parsed = datetime.strptime(str(created_at)[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return 0
    return max(0, (datetime.now().date() - parsed.date()).days)


def profile_payload(user: User, bot_user: dict | None = None) -> dict:
    """JSON-safe profile used by the mini app."""
    bot_user = bot_user or {}
    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "patronymic": user.patronymic,
        "full_name": user.full_name(),
        "initials": initials(user.first_name, user.last_name),
        "phone": user.phone,
        "phone_masked": mask_phone(user.phone),
        "email": user.email,
        "email_verified": bool(user.email and user.email_verified_at),
        "city": user.city,
        "bio": user.bio,
        "birth_date": user.birth_date,
        "created_at": user.created_at,
        "member_days": _member_days(user.created_at),
        "last_login_at": user.last_login_at,
        "login_count": user.login_count or 0,
        "password_set": bool(user.password_set),
        "telegram_username": user.telegram_username,
        "telegram_linked_at": user.telegram_linked_at,
        "telegram_phone_verified_at": user.telegram_phone_verified_at,
        "language": bot_user.get("language") or DEFAULT_LANGUAGE,
    }
