"""Per-account personalization stored on the user, not in one browser.

The browser keeps a copy in ``localStorage`` so the first paint already has the
right theme; this module is the authoritative copy that follows the account to
every device (and lets a different account on the same browser start clean).
"""
import json
import re
from datetime import datetime

from app.db import connect as db_connect

# Values are the same short strings the preference engine stores locally.
KEY_RE = re.compile(r"^[a-z][A-Za-z0-9]{0,31}$")
MAX_KEYS = 120
MAX_VALUE_LENGTH = 160
MAX_PAYLOAD_BYTES = 16 * 1024


def _now():
    # Microseconds keep two saves in the same second ordered: the browser
    # compares revisions as strings to decide which copy is newer.
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")


def sanitize(payload):
    """Keep only plausible preference entries and return a clean mapping."""
    if not isinstance(payload, dict):
        return {}
    clean = {}
    for key, value in payload.items():
        if not isinstance(key, str) or not KEY_RE.match(key):
            continue
        if isinstance(value, bool):
            value = "1" if value else "0"
        elif isinstance(value, (int, float)):
            value = str(value)
        if not isinstance(value, str):
            continue
        value = value.strip()
        if len(value) > MAX_VALUE_LENGTH:
            continue
        clean[key] = value
        if len(clean) >= MAX_KEYS:
            break
    if len(json.dumps(clean, ensure_ascii=False).encode("utf-8")) > MAX_PAYLOAD_BYTES:
        return {}
    return clean


def load(user_id):
    """Return ``(preferences, revision)`` for one account."""
    conn = db_connect()
    try:
        row = conn.execute(
            "SELECT data, updated_at FROM user_preferences WHERE user_id = ?",
            (int(user_id),),
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return {}, ""
    try:
        data = json.loads(row["data"] or "{}")
    except ValueError:
        data = {}
    return sanitize(data), row["updated_at"] or ""


def save(user_id, payload):
    """Replace the stored preferences and return the new revision."""
    data = sanitize(payload)
    stamp = _now()
    conn = db_connect()
    try:
        conn.execute(
            "INSERT INTO user_preferences (user_id, data, updated_at) VALUES (?,?,?) "
            "ON CONFLICT(user_id) DO UPDATE SET data = excluded.data, "
            "updated_at = excluded.updated_at",
            (int(user_id), json.dumps(data, ensure_ascii=False), stamp),
        )
        conn.commit()
    finally:
        conn.close()
    return data, stamp
