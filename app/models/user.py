"""User model and database helpers for authentication and the account cabinet."""
import re
from datetime import datetime, timedelta

from werkzeug.security import check_password_hash, generate_password_hash

from app.db import connect as db_connect
from app.db import get_db_path  # noqa: F401  (re-exported for existing callers)

PHONE_RE = re.compile(r"^\+?998\s?\d{2}\s?\d{3}\s?\d{2}\s?\d{2}$")


def normalize_phone(phone):
    """Normalize an Uzbek phone number to +998 XX XXX XX XX format."""
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("998") and len(digits) == 12:
        return f"+998 {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}"
    if digits.startswith("7") and len(digits) == 11:
        digits = digits[1:]
        if digits.startswith("998") and len(digits) == 12:
            return f"+998 {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}"
    return None


def valid_phone(phone):
    return normalize_phone(phone) is not None


def get_db():
    # The Flask site and the Telegram bot are separate processes sharing this
    # SQLite file. A busy timeout avoids spurious "database is locked" errors
    # when both write at the same time.
    return db_connect()


def now_string():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def expires_string(minutes=15):
    return (datetime.now() + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")


def _row_value(row, key, default=None):
    try:
        return row[key]
    except (IndexError, KeyError):
        return default


class User:
    """Wrapper around the users table."""

    def __init__(self, row):
        self.id = row["id"]
        self.first_name = row["first_name"]
        self.last_name = row["last_name"]
        self.patronymic = row["patronymic"]
        self.phone = row["phone"]
        self.password_hash = row["password_hash"]
        self.created_at = row["created_at"]
        self.email = _row_value(row, "email")
        self.email_verified_at = _row_value(row, "email_verified_at")
        self.pending_email = _row_value(row, "pending_email")
        self.email_code_hash = _row_value(row, "email_code_hash")
        self.email_code_expires_at = _row_value(row, "email_code_expires_at")
        self.telegram_chat_id = _row_value(row, "telegram_chat_id")
        self.telegram_username = _row_value(row, "telegram_username")
        self.telegram_linked_at = _row_value(row, "telegram_linked_at")
        self.telegram_link_code_hash = _row_value(row, "telegram_link_code_hash")
        self.telegram_link_expires_at = _row_value(row, "telegram_link_expires_at")
        self.bio = _row_value(row, "bio")
        self.city = _row_value(row, "city")
        self.birth_date = _row_value(row, "birth_date")
        self.last_login_at = _row_value(row, "last_login_at")
        self.login_count = _row_value(row, "login_count", 0) or 0
        password_set = _row_value(row, "password_set", 1)
        self.password_set = 1 if password_set is None else int(password_set)
        self.telegram_phone_verified_at = _row_value(row, "telegram_phone_verified_at")
        self.role = _row_value(row, "role", "student") or "student"
        self.avatar = _row_value(row, "avatar")
        self.certified_at = _row_value(row, "certified_at")
        self.certified_by = _row_value(row, "certified_by")
        _banned = _row_value(row, "is_banned", 0)
        self.is_banned = bool(_banned)
        self.subscription_until = _row_value(row, "subscription_until")

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return not getattr(self, "is_banned", False)

    @property
    def is_anonymous(self):
        return False

    def get_id(self):
        return str(self.id)

    def full_name(self):
        parts = [self.first_name, self.last_name]
        if self.patronymic:
            parts.append(self.patronymic)
        return " ".join(parts)

    def to_dict(self):
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "patronymic": self.patronymic,
            "phone": self.phone,
            "created_at": self.created_at,
            "email": self.email,
            "email_verified_at": self.email_verified_at,
            "email_verified": bool(self.email and self.email_verified_at),
            "pending_email": self.pending_email,
            "email_code_expires_at": self.email_code_expires_at,
            "telegram_chat_id": self.telegram_chat_id,
            "telegram_username": self.telegram_username,
            "telegram_linked_at": self.telegram_linked_at,
            "telegram_linked": bool(self.telegram_chat_id),
            "telegram_link_expires_at": self.telegram_link_expires_at,
            "bio": self.bio,
            "city": self.city,
            "birth_date": self.birth_date,
            "last_login_at": self.last_login_at,
            "login_count": self.login_count,
            "password_set": bool(self.password_set),
            "telegram_phone_verified_at": self.telegram_phone_verified_at,
            "role": self.role,
            "avatar": self.avatar,
            "certified_at": self.certified_at,
            "certified_by": self.certified_by,
            "is_banned": bool(self.is_banned),
            "subscription_until": self.subscription_until,
        }

    def to_public_dict(self):
        return {
            "id": self.id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "patronymic": self.patronymic,
            "phone": self.phone,
            "created_at": self.created_at,
            "city": self.city,
            "bio": self.bio,
            "role": self.role,
            "avatar": self.avatar,
            "certified_at": self.certified_at,
            "certified_by": self.certified_by,
            "is_banned": bool(self.is_banned),
            "subscription_until": self.subscription_until,
        }

    def set_role(self, role):
        if role not in {"student", "teacher", "admin", "coder"}:
            return False
        conn = get_db()
        try:
            conn.execute("UPDATE users SET role = ? WHERE id = ?", (role, self.id))
            conn.commit()
        finally:
            conn.close()
        self.role = role
        return True

    def set_banned(self, banned):
        conn = get_db()
        try:
            conn.execute("UPDATE users SET is_banned = ? WHERE id = ?", (1 if banned else 0, self.id))
            conn.commit()
        finally:
            conn.close()
        self.is_banned = bool(banned)
        return True

    def has_learning_access(self):
        """Admins and coders always have access; others need an active subscription."""
        if self.role in ("admin", "coder", "teacher"):
            return True
        until = self.subscription_until
        if not until:
            return False
        try:
            from datetime import datetime

            dt = datetime.fromisoformat(str(until).replace(" ", "T"))
            return dt >= datetime.now()
        except Exception:
            return bool(until)

    def grant_subscription(self, days=30):
        """Grant (or extend) a subscription for ``days`` days and record it."""
        from datetime import datetime, timedelta

        until = (datetime.now() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        conn = get_db()
        try:
            conn.execute("UPDATE users SET subscription_until = ? WHERE id = ?", (until, self.id))
            conn.commit()
        finally:
            conn.close()
        self.subscription_until = until
        try:
            conn = get_db()
            try:
                conn.execute(
                    "INSERT INTO subscriptions (user_id, plan, status, started_at, expires_at) "
                    "VALUES (?,?,?,?,?)",
                    (self.id, "basic", "active",
                     datetime.now().strftime("%Y-%m-%d %H:%M:%S"), until),
                )
                conn.commit()
            finally:
                conn.close()
        except Exception:
            pass
        return until

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def record_login(self):
        stamp = now_string()
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET last_login_at = ?, login_count = COALESCE(login_count, 0) + 1 "
                "WHERE id = ?",
                (stamp, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.last_login_at = stamp
        self.login_count = (self.login_count or 0) + 1

    def update_profile(self, first_name, last_name, patronymic, phone, city, birth_date, bio):
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET first_name = ?, last_name = ?, patronymic = ?, phone = ?, "
                "city = ?, birth_date = ?, bio = ? WHERE id = ?",
                (first_name, last_name, patronymic, phone, city, birth_date, bio, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.first_name = first_name
        self.last_name = last_name
        self.patronymic = patronymic
        self.phone = phone
        self.city = city
        self.birth_date = birth_date
        self.bio = bio

    def update_avatar(self, avatar_url):
        conn = get_db()
        try:
            conn.execute("UPDATE users SET avatar = ? WHERE id = ?", (avatar_url, self.id))
            conn.commit()
        finally:
            conn.close()
        self.avatar = avatar_url

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET password_hash = ?, password_set = 1 WHERE id = ?",
                (self.password_hash, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.password_set = 1

    def set_pending_email(self, email, code_hash, expires_at):
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET pending_email = ?, email_code_hash = ?, email_code_expires_at = ? "
                "WHERE id = ?",
                (email, code_hash, expires_at, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.pending_email = email
        self.email_code_hash = code_hash
        self.email_code_expires_at = expires_at

    def clear_pending_email(self):
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET pending_email = NULL, email_code_hash = NULL, "
                "email_code_expires_at = NULL WHERE id = ?",
                (self.id,),
            )
            conn.commit()
        finally:
            conn.close()
        self.pending_email = None
        self.email_code_hash = None
        self.email_code_expires_at = None

    def confirm_email(self, email):
        stamp = now_string()
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET email = ?, email_verified_at = ?, pending_email = NULL, "
                "email_code_hash = NULL, email_code_expires_at = NULL WHERE id = ?",
                (email, stamp, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.email = email
        self.email_verified_at = stamp
        self.pending_email = None
        self.email_code_hash = None
        self.email_code_expires_at = None

    def unlink_email(self):
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET email = NULL, email_verified_at = NULL, pending_email = NULL, "
                "email_code_hash = NULL, email_code_expires_at = NULL WHERE id = ?",
                (self.id,),
            )
            conn.commit()
        finally:
            conn.close()
        self.email = None
        self.email_verified_at = None
        self.pending_email = None
        self.email_code_hash = None
        self.email_code_expires_at = None

    def set_telegram_code(self, code_hash, expires_at):
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET telegram_link_code_hash = ?, telegram_link_expires_at = ? "
                "WHERE id = ?",
                (code_hash, expires_at, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.telegram_link_code_hash = code_hash
        self.telegram_link_expires_at = expires_at

    def link_telegram(self, chat_id, username, phone_verified=False):
        stamp = now_string()
        verified_at = stamp if phone_verified else self.telegram_phone_verified_at
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET telegram_chat_id = ?, telegram_username = ?, "
                "telegram_linked_at = ?, telegram_phone_verified_at = ?, "
                "telegram_link_code_hash = NULL, "
                "telegram_link_expires_at = NULL WHERE id = ?",
                (str(chat_id), username or None, stamp, verified_at, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.telegram_chat_id = str(chat_id)
        self.telegram_username = username or None
        self.telegram_linked_at = stamp
        self.telegram_phone_verified_at = verified_at
        self.telegram_link_code_hash = None
        self.telegram_link_expires_at = None

    def mark_telegram_phone_verified(self):
        stamp = now_string()
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET telegram_phone_verified_at = ? WHERE id = ?",
                (stamp, self.id),
            )
            conn.commit()
        finally:
            conn.close()
        self.telegram_phone_verified_at = stamp

    def unlink_telegram(self):
        conn = get_db()
        try:
            conn.execute(
                "UPDATE users SET telegram_chat_id = NULL, telegram_username = NULL, "
                "telegram_linked_at = NULL, telegram_link_code_hash = NULL, "
                "telegram_link_expires_at = NULL WHERE id = ?",
                (self.id,),
            )
            conn.commit()
        finally:
            conn.close()
        self.telegram_chat_id = None
        self.telegram_username = None
        self.telegram_linked_at = None
        self.telegram_link_code_hash = None
        self.telegram_link_expires_at = None
        self.telegram_phone_verified_at = None

    @classmethod
    def get_by_id(cls, user_id):
        conn = get_db()
        try:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        finally:
            conn.close()
        return cls(row) if row else None

    @classmethod
    def get_by_phone(cls, phone):
        conn = get_db()
        try:
            row = conn.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
        finally:
            conn.close()
        return cls(row) if row else None

    @classmethod
    def email_in_use(cls, email, exclude_id=None):
        conn = get_db()
        try:
            row = conn.execute(
                "SELECT id FROM users WHERE id != ? AND "
                "(LOWER(COALESCE(email, '')) = ? OR LOWER(COALESCE(pending_email, '')) = ?) "
                "LIMIT 1",
                (exclude_id or 0, (email or "").lower(), (email or "").lower()),
            ).fetchone()
        finally:
            conn.close()
        return row is not None

    @classmethod
    def telegram_chat_in_use(cls, chat_id, exclude_id=None):
        conn = get_db()
        try:
            row = conn.execute(
                "SELECT id FROM users WHERE id != ? AND telegram_chat_id = ? LIMIT 1",
                (exclude_id or 0, str(chat_id)),
            ).fetchone()
        finally:
            conn.close()
        return row is not None

    @classmethod
    def get_by_telegram_chat(cls, chat_id):
        conn = get_db()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_chat_id = ? LIMIT 1",
                (str(chat_id),),
            ).fetchone()
        finally:
            conn.close()
        return cls(row) if row else None

    @classmethod
    def find_by_telegram_code(cls, code_hash):
        conn = get_db()
        try:
            row = conn.execute(
                "SELECT * FROM users WHERE telegram_link_code_hash = ? "
                "AND telegram_link_expires_at > ? LIMIT 1",
                (code_hash, now_string()),
            ).fetchone()
        finally:
            conn.close()
        return cls(row) if row else None

    @classmethod
    def create(cls, first_name, last_name, patronymic, phone, password, password_set=True):
        """Create a new user. Returns the User instance or None if phone exists."""
        if cls.get_by_phone(phone):
            return None
        pw_hash = generate_password_hash(password)
        conn = get_db()
        try:
            cur = conn.execute(
                "INSERT INTO users (first_name, last_name, patronymic, phone, password_hash, "
                "password_set, role) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (first_name, last_name, patronymic, phone, pw_hash, 1 if password_set else 0, "student"),
            )
            conn.commit()
            user_id = cur.lastrowid
        finally:
            conn.close()
        return cls.get_by_id(user_id)

    @classmethod
    def authenticate(cls, phone, password):
        user = cls.get_by_phone(phone)
        if user and not getattr(user, "is_banned", False) and user.check_password(password):
            return user
        return None

    @classmethod
    def delete(cls, user_id):
        conn = get_db()
        try:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
        finally:
            conn.close()

    @classmethod
    def all(cls):
        conn = get_db()
        try:
            rows = conn.execute(
                "SELECT id, first_name, last_name, patronymic, phone, created_at, role "
                "FROM users ORDER BY id DESC"
            ).fetchall()
        finally:
            conn.close()
        return [
            {
                "id": r["id"],
                "first_name": r["first_name"],
                "last_name": r["last_name"],
                "patronymic": r["patronymic"],
                "phone": r["phone"],
                "created_at": r["created_at"],
                "role": _row_value(r, "role", "student"),
            }
            for r in rows
        ]
