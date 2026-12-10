"""Account/profile presentation and validation helpers."""
import re
from datetime import date, datetime

from app.models.user import normalize_phone

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MAX_BIO = 500
MAX_CITY = 80


def normalize_email(value):
    value = (value or "").strip().lower()
    if not value or len(value) > 254 or not EMAIL_RE.match(value):
        return None
    return value


def parse_db_datetime(value):
    """Parse the timestamp formats used by SQLite and Python."""
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    text = str(value).strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text[:19] if "%H" in fmt else text[:10], fmt)
        except ValueError:
            continue
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def format_date(value):
    parsed = parse_db_datetime(value)
    return parsed.strftime("%d.%m.%Y") if parsed else ""


def format_datetime(value):
    parsed = parse_db_datetime(value)
    return parsed.strftime("%d.%m.%Y %H:%M") if parsed else ""


def member_days(created_at):
    parsed = parse_db_datetime(created_at)
    if not parsed:
        return 0
    return max(0, (datetime.now().date() - parsed.date()).days)


def is_future(value):
    parsed = parse_db_datetime(value)
    return bool(parsed and parsed > datetime.now())


def initials(first_name, last_name):
    letters = []
    for value in (first_name or "", last_name or ""):
        value = value.strip()
        if value:
            letters.append(value[0].upper())
    return "".join(letters) or "Q"


def avatar_hue(user_id):
    try:
        return (int(user_id) * 47) % 360
    except (TypeError, ValueError):
        return 168


def normalize_birth_date(value):
    value = (value or "").strip()
    if not value:
        return "", None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None, "invalid"
    if parsed > date.today():
        return None, "future"
    if parsed.year < 1900:
        return None, "old"
    return parsed.isoformat(), None


def normalize_phone_value(value):
    return normalize_phone(value or "")


def profile_completion(user):
    """Return a completion percentage plus a checklist for the profile page."""
    fields = [
        ("profile.first_name", "Имя", bool((user.get("first_name") or "").strip())),
        ("profile.last_name", "Фамилия", bool((user.get("last_name") or "").strip())),
        ("profile.patronymic", "Отчество", bool((user.get("patronymic") or "").strip())),
        ("profile.email", "Email", bool(user.get("email") and user.get("email_verified_at"))),
        ("profile.telegram", "Telegram", bool(user.get("telegram_chat_id"))),
        ("profile.city", "Город", bool((user.get("city") or "").strip())),
        ("profile.birth_date", "Дата рождения", bool(user.get("birth_date"))),
        ("profile.bio", "О себе", bool((user.get("bio") or "").strip())),
    ]
    done = sum(1 for _, _, value in fields if value)
    percent = round(done / len(fields) * 100)
    return {
        "percent": percent,
        "items": [
            {"key": key, "fallback": fallback, "done": value}
            for key, fallback, value in fields
        ],
    }


def build_profile_view(user):
    """Build everything the cabinet template needs from a user dict."""
    user = user or {}
    email_linked = bool(user.get("email") and user.get("email_verified_at"))
    telegram_linked = bool(user.get("telegram_chat_id"))
    email_pending = bool(
        user.get("pending_email")
        and user.get("email_code_expires_at")
        and is_future(user.get("email_code_expires_at"))
    )
    telegram_pending = bool(
        user.get("telegram_link_expires_at")
        and is_future(user.get("telegram_link_expires_at"))
    )
    completion = profile_completion(user)
    linked_count = int(email_linked) + int(telegram_linked)
    return {
        "initials": initials(user.get("first_name"), user.get("last_name")),
        "avatar_hue": avatar_hue(user.get("id")),
        "email_linked": email_linked,
        "telegram_linked": telegram_linked,
        "email_pending": email_pending,
        "telegram_pending": telegram_pending,
        "completion": completion,
        "linked_count": linked_count,
        "member_days": member_days(user.get("created_at")),
        "created_display": format_date(user.get("created_at")),
        "last_login_display": format_datetime(user.get("last_login_at")) or "—",
        "login_count": user.get("login_count") or 0,
        "has_bio": bool((user.get("bio") or "").strip()),
    }
