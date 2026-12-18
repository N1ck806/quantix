"""Admin panel for admin/coder roles."""
import csv
import io
import json
import os
import re
import secrets
import sqlite3
import time
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)

from app.db import connect as db_connect
from app.db import get_db_path, is_postgres
from app.models.user import User, normalize_phone, valid_phone
from app.services.uploads import delete_material_upload

bp = Blueprint("admin", __name__, url_prefix="/admin")

ALLOWED_ROLES = {"student", "teacher", "admin", "coder"}
ADMIN_ROLES = {"admin", "coder"}
ROLE_ORDER = ["student", "teacher", "admin", "coder"]

USER_EXPORT_COLUMNS = [
    "id", "first_name", "last_name", "phone", "email",
    "role", "certified_at", "created_at",
]
ATTEMPT_EXPORT_COLUMNS = [
    "user_id", "last_name", "first_name", "role", "test",
    "score", "max_score", "passed", "started_at",
]

USER_SORTS = {
    "new": "u.id DESC",
    "old": "u.id ASC",
    "name": "u.last_name COLLATE NOCASE ASC, u.first_name COLLATE NOCASE ASC",
    "role": "u.role ASC, u.last_name COLLATE NOCASE ASC",
    "login": "COALESCE(u.last_login_at, '') DESC",
    "certified": "COALESCE(u.certified_at, '') DESC",
}
USER_STATUSES = {
    "": "",
    "certified": "u.certified_at IS NOT NULL",
    "uncertified": "u.certified_at IS NULL",
    "telegram": "u.telegram_chat_id IS NOT NULL",
    "no2fa": "COALESCE(u.totp_enabled, 0) = 0",
    "email": "u.email IS NOT NULL",
    "banned": "COALESCE(u.is_banned, 0) = 1",
    "active": "COALESCE(u.is_banned, 0) = 0",
}

PER_PAGE = 20
AUDIT_PER_PAGE = 50
BACKUP_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+\.(?:db|json)$")

_STARTED_AT = time.time()


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user = g.get("user")
        if not user or user.get("role") not in ADMIN_ROLES:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


def _scalar(conn, sql, params=()):
    row = conn.execute(sql, params).fetchone()
    return row[0] if row else 0


def _rows(conn, sql, params=()):
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def _human_size(size):
    size = float(size or 0)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if size < 1024 or unit == "ГБ":
            return f"{size:.0f} {unit}" if unit == "Б" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} ГБ"


def _root_dir():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def _dir_stats(path):
    total = 0
    files = 0
    for root, _dirs, names in os.walk(path):
        for name in names:
            try:
                total += os.path.getsize(os.path.join(root, name))
                files += 1
            except OSError:
                continue
    return {"bytes": total, "files": files, "human": _human_size(total)}


def _backup_dir():
    path = os.path.join(os.path.dirname(get_db_path()), "backups")
    os.makedirs(path, exist_ok=True)
    return path


def _attempt_series(conn, days=7):
    """Attempts per day for the last ``days`` days, ready for a bar chart."""
    cutoff = (datetime.now().date() - timedelta(days=days - 1)).isoformat()
    rows = conn.execute(
        """SELECT date(started_at) AS day, COUNT(*) AS total,
                  SUM(CASE WHEN passed = 1 THEN 1 ELSE 0 END) AS passed
           FROM learning_attempts
           WHERE date(started_at) >= date(?)
           GROUP BY day""",
        (cutoff,),
    ).fetchall()
    data = {row["day"]: (row["total"], row["passed"] or 0) for row in rows}
    today = datetime.now().date()
    series = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        total, passed = data.get(day.isoformat(), (0, 0))
        series.append({"day": day.strftime("%d.%m"), "total": total, "passed": passed})
    peak = max([item["total"] for item in series] + [1])
    for item in series:
        item["height"] = round(item["total"] * 100 / peak)
    return series


def _paginate(total, page, per_page):
    pages = max(1, (total + per_page - 1) // per_page)
    page = min(max(1, page), pages)
    return {
        "page": page,
        "pages": pages,
        "per_page": per_page,
        "total": total,
        "has_prev": page > 1,
        "has_next": page < pages,
        "from": (page - 1) * per_page + 1 if total else 0,
        "to": min(page * per_page, total),
    }


def _q_int(name, default=1):
    try:
        return int(request.args.get(name, default))
    except (TypeError, ValueError):
        return default


def _users_rows(conn):
    columns = ", ".join(USER_EXPORT_COLUMNS)
    return conn.execute(f"SELECT {columns} FROM users ORDER BY id").fetchall()


def _attempts_rows(conn):
    return conn.execute(
        """SELECT u.id AS user_id, u.last_name, u.first_name, u.role,
                  t.title AS test, a.score, a.max_score, a.passed, a.started_at
           FROM learning_attempts a
           JOIN users u ON u.id = a.user_id
           JOIN learning_tests t ON t.id = a.test_id
           ORDER BY a.started_at DESC"""
    ).fetchall()


def _csv_response(rows, columns, filename):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([row[key] for key in columns])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _xlsx_response(rows, columns, sheet_title, filename):
    # openpyxl is a declared dependency (requirements.txt); the import stays
    # local so the rest of the admin panel works without it.
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = sheet_title
    sheet.append(columns)
    for row in rows:
        sheet.append([row[key] for key in columns])
    buf = io.BytesIO()
    workbook.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        as_attachment=True,
        download_name=filename,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@bp.route("/")
@bp.route("")
@admin_required
def index():
    conn = db_connect()
    try:
        # One round-trip for every role count instead of one per role.
        role_rows = conn.execute(
            "SELECT role, COUNT(*) AS c FROM users GROUP BY role"
        ).fetchall()
        role_counts = {r["role"]: r["c"] for r in role_rows}
        counts = {role: role_counts.get(role, 0) for role in ROLE_ORDER}
        # One round-trip for all dashboard counters instead of ~20.
        cutoff = (datetime.now().date() - timedelta(days=7)).isoformat()
        row = conn.execute(
            """SELECT
                   (SELECT COUNT(*) FROM users) AS users,
                   (SELECT COUNT(*) FROM users WHERE date(created_at) >= date(?)) AS new_users,
                   (SELECT COUNT(*) FROM users WHERE certified_at IS NOT NULL) AS certified,
                   (SELECT COUNT(*) FROM learning_materials) AS materials,
                   (SELECT COUNT(*) FROM learning_tests) AS tests,
                   (SELECT COUNT(*) FROM learning_groups) AS groups,
                   (SELECT COUNT(*) FROM learning_attempts) AS attempts,
                   (SELECT COUNT(*) FROM learning_attempts WHERE passed = 1) AS passed,
                   (SELECT COUNT(*) FROM forum_topics) AS forum_topics,
                   (SELECT COUNT(*) FROM forum_posts) AS forum_posts,
                   (SELECT COUNT(*) FROM learning_comments) AS comments,
                   (SELECT COUNT(*) FROM bookmarks) AS bookmarks,
                   (SELECT COUNT(*) FROM users WHERE COALESCE(is_banned, 0) = 1) AS banned,
                   (SELECT COUNT(*) FROM users WHERE subscription_until IS NOT NULL) AS subscribers
            """,
            (cutoff,),
        ).fetchone()
        attempts = row["attempts"] or 0
        passed = row["passed"] or 0
        stats = {
            "users": row["users"] or 0,
            "new_users": row["new_users"] or 0,
            "certified": row["certified"] or 0,
            "materials": row["materials"] or 0,
            "tests": row["tests"] or 0,
            "groups": row["groups"] or 0,
            "attempts": attempts,
            "passed": passed,
            "failed": max(attempts - passed, 0),
            "pass_rate": round(passed * 100 / attempts) if attempts else 0,
            "forum_topics": row["forum_topics"] or 0,
            "forum_posts": row["forum_posts"] or 0,
            "comments": row["comments"] or 0,
            "bookmarks": row["bookmarks"] or 0,
            "banned": row["banned"] or 0,
            "subscribers": row["subscribers"] or 0,
        }
        total = stats["users"]
        recent_users = _rows(
            conn,
            """SELECT id, first_name, last_name, patronymic, phone, email, role,
                      created_at, last_login_at, certified_at, avatar,
                      COALESCE(is_banned, 0) AS is_banned
               FROM users ORDER BY id DESC LIMIT 6""",
        )
        top_tests = _rows(
            conn,
            """SELECT t.id, t.title,
                      COUNT(a.id) AS attempts,
                      SUM(CASE WHEN a.passed = 1 THEN 1 ELSE 0 END) AS passed
               FROM learning_tests t
               LEFT JOIN learning_attempts a ON a.test_id = t.id
               GROUP BY t.id
               ORDER BY attempts DESC, t.title
               LIMIT 5""",
        )
        for test in top_tests:
            test["pass_rate"] = (
                round((test["passed"] or 0) * 100 / test["attempts"]) if test["attempts"] else 0
            )
        audit = _rows(
            conn,
            """SELECT l.id, l.action, l.target, l.created_at,
                      u.first_name, u.last_name, u.role
               FROM audit_log l LEFT JOIN users u ON u.id = l.user_id
               ORDER BY l.id DESC LIMIT 8""",
        )
        series = _attempt_series(conn, 7)
        recent_materials = _rows(
            conn,
            """SELECT m.id, m.title, m.created_at, m.is_public,
                      u.first_name, u.last_name
               FROM learning_materials m
               LEFT JOIN users u ON u.id = m.created_by
               ORDER BY m.id DESC LIMIT 4""",
        )
    finally:
        conn.close()
    return render_template(
        "admin/index.html",
        counts=counts,
        total=total,
        stats=stats,
        recent_users=recent_users,
        top_tests=top_tests,
        audit=audit,
        series=series,
        recent_materials=recent_materials,
        role_order=ROLE_ORDER,
    )


@bp.route("/users")
@admin_required
def users():
    q = (request.args.get("q") or "").strip()
    role = (request.args.get("role") or "").strip()
    status = (request.args.get("status") or "").strip()
    sort = (request.args.get("sort") or "new").strip()
    if role not in ALLOWED_ROLES:
        role = ""
    if status not in USER_STATUSES:
        status = ""
    if sort not in USER_SORTS:
        sort = "new"

    where = []
    params = []
    if role:
        where.append("u.role = ?")
        params.append(role)
    if USER_STATUSES[status]:
        where.append(USER_STATUSES[status])
    if q:
        like = f"%{q.lower()}%"
        where.append(
            "(LOWER(u.first_name) LIKE ? OR LOWER(u.last_name) LIKE ? "
            "OR LOWER(COALESCE(u.patronymic, '')) LIKE ? OR LOWER(u.phone) LIKE ? "
            "OR LOWER(COALESCE(u.email, '')) LIKE ? OR LOWER(COALESCE(u.city, '')) LIKE ?)"
        )
        params.extend([like] * 6)
    clause = (" WHERE " + " AND ".join(where)) if where else ""

    conn = db_connect()
    try:
        total = _scalar(conn, f"SELECT COUNT(*) FROM users u{clause}", params)
        pager = _paginate(total, _q_int("page", 1), PER_PAGE)
        rows = _rows(
            conn,
            f"""SELECT u.id, u.first_name, u.last_name, u.patronymic, u.phone, u.email,
                       u.role, u.city, u.created_at, u.last_login_at, u.login_count,
                       u.certified_at, u.telegram_chat_id, u.avatar, COALESCE(u.is_banned, 0) AS is_banned,
                       COALESCE(u.totp_enabled, 0) AS totp_enabled,
                       u.subscription_until
                FROM users u{clause}
                ORDER BY {USER_SORTS[sort]}
                LIMIT ? OFFSET ?""",
            params + [PER_PAGE, (pager["page"] - 1) * PER_PAGE],
        )
        _rc = {r["role"]: r["c"] for r in conn.execute(
            "SELECT role, COUNT(*) AS c FROM users GROUP BY role"
        ).fetchall()}
        role_counts = {r: _rc.get(r, 0) for r in ROLE_ORDER}
    finally:
        conn.close()
    return render_template(
        "admin/users.html",
        users=rows,
        q=q,
        role=role,
        status=status,
        sort=sort,
        roles=ROLE_ORDER,
        statuses=list(USER_STATUSES.keys())[1:],
        pager=pager,
        role_counts=role_counts,
        total_all=sum(role_counts.values()),
        now=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    )


@bp.route("/users/<int:user_id>")
@bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_user(user_id):
    target = User.get_by_id(user_id)
    if not target:
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))

    if request.method == "POST":
        first_name = (request.form.get("first_name") or "").strip()
        last_name = (request.form.get("last_name") or "").strip()
        patronymic = (request.form.get("patronymic") or "").strip() or None
        phone = normalize_phone(request.form.get("phone") or "")
        city = (request.form.get("city") or "").strip() or None
        birth_date = (request.form.get("birth_date") or "").strip() or None
        bio = (request.form.get("bio") or "").strip() or None
        email = (request.form.get("email") or "").strip() or None
        role = (request.form.get("role") or target.role).strip()

        def back():
            return redirect(url_for("admin.edit_user", user_id=user_id))

        if not first_name or not last_name:
            flash("Заполните обязательные поля", "error")
            return back()
        if not valid_phone(request.form.get("phone") or ""):
            flash("Некорректный номер телефона", "error")
            return back()
        if role not in ALLOWED_ROLES:
            flash("Некорректная роль", "error")
            return back()
        if g.user["id"] == user_id and role not in ADMIN_ROLES:
            flash("Нельзя снять собственные права администратора", "error")
            return back()
        if User.get_by_phone(phone) and target.phone != phone:
            flash("Пользователь с таким телефоном уже существует", "error")
            return back()
        if email and User.email_in_use(email, exclude_id=user_id):
            flash("Этот email уже используется", "error")
            return back()
        try:
            target.update_profile(first_name, last_name, patronymic, phone, city, birth_date, bio)
            target.set_role(role)
            if email != target.email:
                conn = db_connect()
                try:
                    conn.execute(
                        "UPDATE users SET email = ?, email_verified_at = NULL WHERE id = ?",
                        (email, user_id),
                    )
                    conn.commit()
                finally:
                    conn.close()
        except Exception:
            current_app.logger.exception("admin edit_user failed for id=%s", user_id)
            flash("Не удалось сохранить изменения", "error")
            return back()
        _audit("edit_user", str(user_id))
        flash("Профиль обновлён", "success")
        return redirect(url_for("admin.users"))

    conn = db_connect()
    try:
        meta = conn.execute(
            """SELECT email, email_verified_at, telegram_username, telegram_chat_id,
                      telegram_linked_at, telegram_phone_verified_at,
                      password_set, last_login_at, login_count,
                      COALESCE(totp_enabled, 0) AS totp_enabled,
                      certified_at, created_at, role, COALESCE(is_banned, 0) AS is_banned
               FROM users WHERE id = ?""",
            (user_id,),
        ).fetchone()
        meta = dict(meta) if meta else {}
        meta.setdefault("totp_enabled", 0)
        attempts = _scalar(
            conn, "SELECT COUNT(*) FROM learning_attempts WHERE user_id = ?", (user_id,)
        )
        passed = _scalar(
            conn,
            "SELECT COUNT(*) FROM learning_attempts WHERE user_id = ? AND passed = 1",
            (user_id,),
        )
        avg_row = conn.execute(
            "SELECT AVG(CASE WHEN max_score > 0 THEN score * 100.0 / max_score END), "
            "MAX(CASE WHEN max_score > 0 THEN score * 100.0 / max_score END) "
            "FROM learning_attempts WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        stats = {
            "attempts": attempts,
            "passed": passed,
            "failed": max(attempts - passed, 0),
            "pass_rate": round(passed * 100 / attempts) if attempts else 0,
            "avg_score": round(avg_row[0]) if avg_row and avg_row[0] is not None else None,
            "best_score": round(avg_row[1]) if avg_row and avg_row[1] is not None else None,
            "materials": _scalar(
                conn, "SELECT COUNT(*) FROM learning_materials WHERE created_by = ?", (user_id,)
            ),
            "comments": _scalar(
                conn, "SELECT COUNT(*) FROM learning_comments WHERE user_id = ?", (user_id,)
            ),
            "forum_posts": _scalar(
                conn, "SELECT COUNT(*) FROM forum_posts WHERE user_id = ?", (user_id,)
            ),
            "groups": _scalar(
                conn, "SELECT COUNT(*) FROM learning_group_members WHERE user_id = ?", (user_id,)
            ),
        }
        recent_attempts = _rows(
            conn,
            """SELECT a.id, a.score, a.max_score, a.passed, a.started_at, a.finished_at,
                      t.title, t.id AS test_id
               FROM learning_attempts a
               LEFT JOIN learning_tests t ON t.id = a.test_id
               WHERE a.user_id = ?
               ORDER BY a.id DESC LIMIT 6""",
            (user_id,),
        )
        groups = _rows(
            conn,
            """SELECT g.id, g.name FROM learning_groups g
               JOIN learning_group_members m ON m.group_id = g.id
               WHERE m.user_id = ? ORDER BY g.name""",
            (user_id,),
        )
    finally:
        conn.close()
    return render_template(
        "admin/user_edit.html",
        user=target,
        meta=meta,
        stats=stats,
        recent_attempts=recent_attempts,
        groups=groups,
        roles=ROLE_ORDER,
    )


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def set_role(user_id):
    new_role = (request.form.get("role") or "").strip()
    if new_role not in ALLOWED_ROLES:
        flash("Некорректная роль", "error")
        return redirect(url_for("admin.users"))
    target = User.get_by_id(user_id)
    if not target:
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    if g.user["id"] == user_id and new_role not in ADMIN_ROLES:
        flash("Нельзя снять собственные права администратора", "error")
        return redirect(url_for("admin.users"))
    target.set_role(new_role)
    _audit("change_role", f"{user_id}:{new_role}")
    flash("Роль обновлена", "success")
    return redirect(request.form.get("next") or url_for("admin.users"))


@bp.route("/users/<int:user_id>/reset-password", methods=["POST"])
@admin_required
def reset_password(user_id):
    target = User.get_by_id(user_id)
    if not target:
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    alphabet = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    temporary = "".join(secrets.choice(alphabet) for _ in range(10))
    target.set_password(temporary)
    _audit("reset_password", str(user_id))
    flash(f"Новый временный пароль: {temporary} — передайте его пользователю.", "success")
    return redirect(url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/two-factor/reset", methods=["POST"])
@admin_required
def reset_two_factor(user_id):
    if not User.get_by_id(user_id):
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    conn = db_connect()
    try:
        conn.execute(
            "UPDATE users SET totp_secret = NULL, totp_enabled = 0 WHERE id = ?", (user_id,)
        )
        conn.execute("DELETE FROM totp_backup_codes WHERE user_id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()
    _audit("reset_two_factor", str(user_id))
    flash("Двухфакторная защита сброшена", "success")
    return redirect(url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/telegram/unlink", methods=["POST"])
@admin_required
def unlink_telegram(user_id):
    if not User.get_by_id(user_id):
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    conn = db_connect()
    try:
        conn.execute(
            """UPDATE users SET telegram_chat_id = NULL, telegram_username = NULL,
                      telegram_linked_at = NULL, telegram_phone_verified_at = NULL
               WHERE id = ?""",
            (user_id,),
        )
        conn.commit()
    finally:
        conn.close()
    _audit("unlink_telegram", str(user_id))
    flash("Telegram отвязан от аккаунта", "success")
    return redirect(url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/subscription/grant", methods=["POST"])
@admin_required
def grant_subscription(user_id):
    target = User.get_by_id(user_id)
    if not target:
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    days = 30
    try:
        days = int(request.form.get("days") or 30)
    except (TypeError, ValueError):
        days = 30
    if days < 1:
        days = 30
    target.grant_subscription(days)
    _audit("grant_subscription", f"{user_id}:{days}")
    flash(f"Подписка выдана на {days} дней", "success")
    nxt = request.form.get("next") or ""
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/subscription/revoke", methods=["POST"])
@admin_required
def revoke_subscription(user_id):
    target = User.get_by_id(user_id)
    if not target:
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    conn = db_connect()
    try:
        conn.execute("UPDATE users SET subscription_until = NULL WHERE id = ?", (user_id,))
        conn.commit()
    finally:
        conn.close()
    _audit("revoke_subscription", str(user_id))
    flash("Подписка отозвана", "success")
    nxt = request.form.get("next") or ""
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/certify", methods=["POST"])
@admin_required
def set_certified(user_id):
    if not User.get_by_id(user_id):
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    action = (request.form.get("action") or "certify").strip()
    conn = db_connect()
    try:
        if action == "revoke":
            conn.execute(
                "UPDATE users SET certified_at = NULL, certified_by = NULL WHERE id = ?",
                (user_id,),
            )
        else:
            conn.execute(
                "UPDATE users SET certified_at = ?, certified_by = ? WHERE id = ?",
                (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), g.user["id"], user_id),
            )
        conn.commit()
    finally:
        conn.close()
    _audit("certify" if action != "revoke" else "uncertify", str(user_id))
    flash(
        "Сертификат выдан" if action != "revoke" else "Сертификат отозван",
        "success",
    )
    return redirect(url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/ban", methods=["POST"])
@admin_required
def toggle_ban(user_id):
    if g.user["id"] == user_id:
        flash("Нельзя заблокировать собственный аккаунт", "error")
        return redirect(url_for("admin.edit_user", user_id=user_id))
    target = User.get_by_id(user_id)
    if not target:
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    banned = not getattr(target, "is_banned", False)
    target.set_banned(banned)
    _audit("ban_user" if banned else "unban_user", str(user_id))
    flash(
        "Аккаунт заблокирован: вход запрещён" if banned else "Аккаунт разблокирован",
        "success",
    )
    nxt = request.form.get("next") or ""
    return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("admin.edit_user", user_id=user_id))


@bp.route("/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    if g.user["id"] == user_id:
        flash("Нельзя удалить собственный аккаунт", "error")
        return redirect(url_for("admin.users"))
    if not User.get_by_id(user_id):
        flash("Пользователь не найден", "error")
        return redirect(url_for("admin.users"))
    User.delete(user_id)
    _audit("delete_user", str(user_id))
    flash("Пользователь удалён", "success")
    return redirect(url_for("admin.users"))


def _audit(action, target=None):
    try:
        from app.services.audit import log

        log(g.user["id"], action, target)
    except Exception:
        current_app.logger.debug("admin audit %s failed", action, exc_info=True)


@bp.route("/analytics")
@admin_required
def analytics():
    conn = db_connect()
    try:
        attempts = _scalar(conn, "SELECT COUNT(*) FROM learning_attempts")
        passed = _scalar(conn, "SELECT COUNT(*) FROM learning_attempts WHERE passed = 1")
        stats = {
            "users": _scalar(conn, "SELECT COUNT(*) FROM users"),
            "tests": _scalar(conn, "SELECT COUNT(*) FROM learning_tests"),
            "attempts": attempts,
            "passed": passed,
            "pass_rate": round(passed * 100 / attempts) if attempts else 0,
            "materials": _scalar(conn, "SELECT COUNT(*) FROM learning_materials"),
            "groups": _scalar(conn, "SELECT COUNT(*) FROM learning_groups"),
            "certified": _scalar(
                conn, "SELECT COUNT(*) FROM users WHERE certified_at IS NOT NULL"
            ),
            "bookmarks": _scalar(conn, "SELECT COUNT(*) FROM bookmarks"),
            "comments": _scalar(conn, "SELECT COUNT(*) FROM learning_comments"),
            "forum_posts": _scalar(conn, "SELECT COUNT(*) FROM forum_posts"),
            "banned": _scalar(conn, "SELECT COUNT(*) FROM users WHERE COALESCE(is_banned, 0) = 1"),
            "subscribers": _scalar(conn, "SELECT COUNT(*) FROM users WHERE subscription_until IS NOT NULL"),
        }
        _role_counts = {r["role"]: r["c"] for r in conn.execute(
            "SELECT role, COUNT(*) AS c FROM users GROUP BY role"
        ).fetchall()}
        roles = [
            {"role": role, "count": _role_counts.get(role, 0)}
            for role in ROLE_ORDER
        ]
        role_total = max(sum(item["count"] for item in roles), 1)
        for item in roles:
            item["percent"] = round(item["count"] * 100 / role_total)

        top_tests = _rows(
            conn,
            """SELECT t.id, t.title, t.pass_score,
                      COUNT(a.id) AS attempts,
                      SUM(CASE WHEN a.passed = 1 THEN 1 ELSE 0 END) AS passed,
                      ROUND(AVG(CASE WHEN a.max_score > 0 THEN a.score * 100.0 / a.max_score END)) AS avg
               FROM learning_tests t
               LEFT JOIN learning_attempts a ON a.test_id = t.id
               GROUP BY t.id
               ORDER BY attempts DESC, t.title
               LIMIT 10""",
        )
        for test in top_tests:
            test["pass_rate"] = (
                round((test["passed"] or 0) * 100 / test["attempts"]) if test["attempts"] else 0
            )
            test["avg"] = test["avg"] or 0

        top_students = _rows(
            conn,
            """SELECT u.id, u.first_name, u.last_name, u.role,
                      COUNT(a.id) AS attempts,
                      SUM(CASE WHEN a.passed = 1 THEN 1 ELSE 0 END) AS passed
               FROM users u JOIN learning_attempts a ON a.user_id = u.id
               GROUP BY u.id HAVING attempts > 0
               ORDER BY passed DESC, attempts DESC LIMIT 8""",
        )
        groups = _rows(
            conn,
            """SELECT g.id, g.name,
                      (SELECT COUNT(*) FROM learning_group_members m WHERE m.group_id = g.id) AS members,
                      (SELECT COUNT(*) FROM learning_materials x WHERE x.group_id = g.id) AS materials,
                      (SELECT COUNT(*) FROM learning_tests x WHERE x.group_id = g.id) AS tests
               FROM learning_groups g ORDER BY g.name LIMIT 10""",
        )
        series = _attempt_series(conn, 14)
    finally:
        conn.close()
    return render_template(
        "admin/analytics.html",
        stats=stats,
        roles=roles,
        top_tests=top_tests,
        top_students=top_students,
        groups=groups,
        series=series,
    )


@bp.route("/content")
@admin_required
def content():
    conn = db_connect()
    try:
        materials = _rows(
            conn,
            """SELECT m.id, m.title, m.created_at, m.is_public, m.group_id,
                      m.cover_path, m.attachments_json, m.link_url,
                      g.name AS group_name, u.first_name, u.last_name,
                      (SELECT COUNT(*) FROM learning_comments c WHERE c.material_id = m.id) AS comments
               FROM learning_materials m
               LEFT JOIN learning_groups g ON g.id = m.group_id
               LEFT JOIN users u ON u.id = m.created_by
               ORDER BY m.id DESC LIMIT 30""",
        )
        for material in materials:
            try:
                files = json.loads(material.get("attachments_json") or "[]")
            except ValueError:
                files = []
            material["files_count"] = len(files) if isinstance(files, list) else 0
        tests = _rows(
            conn,
            """SELECT t.id, t.title, t.pass_score, t.is_public, t.test_type,
                      g.name AS group_name,
                      (SELECT COUNT(*) FROM learning_questions q WHERE q.test_id = t.id) AS questions,
                      (SELECT COUNT(*) FROM learning_attempts a WHERE a.test_id = t.id) AS attempts
               FROM learning_tests t
               LEFT JOIN learning_groups g ON g.id = t.group_id
               ORDER BY t.id DESC LIMIT 30""",
        )
        groups = _rows(
            conn,
            """SELECT g.id, g.name, g.description, g.created_at,
                      (SELECT COUNT(*) FROM learning_group_members m WHERE m.group_id = g.id) AS members,
                      (SELECT COUNT(*) FROM learning_materials x WHERE x.group_id = g.id) AS materials,
                      (SELECT COUNT(*) FROM learning_tests x WHERE x.group_id = g.id) AS tests
               FROM learning_groups g ORDER BY g.name""",
        )
        topics = _rows(
            conn,
            """SELECT t.id, t.title, t.created_at, t.is_locked, t.is_pinned,
                      u.first_name, u.last_name,
                      (SELECT COUNT(*) FROM forum_posts p WHERE p.topic_id = t.id) AS replies
               FROM forum_topics t
               LEFT JOIN users u ON u.id = t.user_id
               ORDER BY t.id DESC LIMIT 30""",
        )
        comments = _rows(
            conn,
            """SELECT c.id, c.text, c.created_at, c.material_id,
                      m.title AS material_title, u.first_name, u.last_name
               FROM learning_comments c
               LEFT JOIN learning_materials m ON m.id = c.material_id
               LEFT JOIN users u ON u.id = c.user_id
               ORDER BY c.id DESC LIMIT 15""",
        )
    finally:
        conn.close()
    return render_template(
        "admin/content.html",
        materials=materials,
        tests=tests,
        groups=groups,
        topics=topics,
        comments=comments,
    )


@bp.route("/content/material/<int:mid>/delete", methods=["POST"])
@admin_required
def delete_material(mid):
    conn = db_connect()
    try:
        row = conn.execute(
            "SELECT id, title, cover_path, file_path, attachments_json "
            "FROM learning_materials WHERE id = ?",
            (mid,),
        ).fetchone()
        if not row:
            flash("Материал не найден", "error")
            return redirect(url_for("admin.content"))
        doomed = [row["cover_path"], row["file_path"]]
        try:
            attachments = json.loads(row["attachments_json"] or "[]")
        except ValueError:
            attachments = []
        if isinstance(attachments, list):
            doomed.extend(
                item.get("path") for item in attachments if isinstance(item, dict)
            )
        conn.execute("DELETE FROM learning_material_access WHERE material_id = ?", (mid,))
        conn.execute("DELETE FROM learning_comments WHERE material_id = ?", (mid,))
        conn.execute("DELETE FROM learning_materials WHERE id = ?", (mid,))
        conn.commit()
    finally:
        conn.close()
    for path in {path for path in doomed if path}:
        delete_material_upload(path)
    _audit("delete_material", str(mid))
    flash("Материал удалён", "success")
    return redirect(url_for("admin.content") + "#materials")


@bp.route("/content/test/<int:tid>/delete", methods=["POST"])
@admin_required
def delete_test(tid):
    conn = db_connect()
    try:
        if not conn.execute("SELECT id FROM learning_tests WHERE id = ?", (tid,)).fetchone():
            flash("Тест не найден", "error")
            return redirect(url_for("admin.content"))
        conn.execute(
            "DELETE FROM learning_attempt_answers WHERE attempt_id IN "
            "(SELECT id FROM learning_attempts WHERE test_id = ?)",
            (tid,),
        )
        conn.execute("DELETE FROM learning_attempts WHERE test_id = ?", (tid,))
        conn.execute("DELETE FROM learning_questions WHERE test_id = ?", (tid,))
        conn.execute("DELETE FROM learning_tests WHERE id = ?", (tid,))
        conn.commit()
    finally:
        conn.close()
    _audit("delete_test", str(tid))
    flash("Тест удалён", "success")
    return redirect(url_for("admin.content") + "#tests")


@bp.route("/content/group/<int:gid>/delete", methods=["POST"])
@admin_required
def delete_group(gid):
    conn = db_connect()
    try:
        if not conn.execute("SELECT id FROM learning_groups WHERE id = ?", (gid,)).fetchone():
            flash("Группа не найдена", "error")
            return redirect(url_for("admin.content"))
        conn.execute("UPDATE learning_tests SET group_id = NULL WHERE group_id = ?", (gid,))
        conn.execute("UPDATE learning_materials SET group_id = NULL WHERE group_id = ?", (gid,))
        conn.execute("DELETE FROM learning_group_members WHERE group_id = ?", (gid,))
        conn.execute("DELETE FROM learning_groups WHERE id = ?", (gid,))
        conn.commit()
    finally:
        conn.close()
    _audit("delete_group", str(gid))
    flash("Группа удалена, материалы и тесты остались без группы", "success")
    return redirect(url_for("admin.content") + "#groups")


@bp.route("/content/forum/<int:tid>/moderate", methods=["POST"])
@admin_required
def moderate_topic(tid):
    action = (request.form.get("action") or "").strip()
    conn = db_connect()
    try:
        topic = conn.execute(
            "SELECT id, title, is_locked, is_pinned FROM forum_topics WHERE id = ?", (tid,)
        ).fetchone()
        if not topic:
            flash("Тема не найдена", "error")
            return redirect(url_for("admin.content"))
        if action in {"lock", "unlock"}:
            conn.execute(
                "UPDATE forum_topics SET is_locked = ? WHERE id = ?",
                (1 if action == "lock" else 0, tid),
            )
        elif action in {"pin", "unpin"}:
            conn.execute(
                "UPDATE forum_topics SET is_pinned = ? WHERE id = ?",
                (1 if action == "pin" else 0, tid),
            )
        elif action == "delete":
            conn.execute(
                "DELETE FROM forum_votes WHERE post_id IN "
                "(SELECT id FROM forum_posts WHERE topic_id = ?)",
                (tid,),
            )
            conn.execute("DELETE FROM forum_posts WHERE topic_id = ?", (tid,))
            conn.execute("DELETE FROM forum_topics WHERE id = ?", (tid,))
        else:
            flash("Неизвестное действие", "error")
            return redirect(url_for("admin.content"))
        conn.commit()
    finally:
        conn.close()
    labels = {
        "lock": "Тема закрыта",
        "unlock": "Тема открыта",
        "pin": "Тема закреплена",
        "unpin": "Тема откреплена",
        "delete": "Тема удалена",
    }
    _audit(f"forum_{action}", str(tid))
    flash(labels[action], "success")
    return redirect(url_for("admin.content") + "#forum")


@bp.route("/content/comment/<int:cid>/delete", methods=["POST"])
@admin_required
def delete_comment(cid):
    conn = db_connect()
    try:
        conn.execute("DELETE FROM learning_comments WHERE id = ?", (cid,))
        conn.commit()
    finally:
        conn.close()
    _audit("delete_comment", str(cid))
    flash("Комментарий удалён", "success")
    return redirect(url_for("admin.content") + "#comments")


@bp.route("/audit")
@admin_required
def audit_log():
    q = (request.args.get("q") or "").strip()
    action = (request.args.get("action") or "").strip()
    clauses = []
    params = []
    if action:
        clauses.append("l.action = ?")
        params.append(action)
    if q:
        like = f"%{q.lower()}%"
        clauses.append(
            "(LOWER(l.action) LIKE ? OR LOWER(COALESCE(l.target, '')) LIKE ? "
            "OR LOWER(COALESCE(u.first_name, '')) LIKE ? OR LOWER(COALESCE(u.last_name, '')) LIKE ?)"
        )
        params.extend([like] * 4)
    clause = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    conn = db_connect()
    try:
        total = _scalar(
            conn,
            f"SELECT COUNT(*) FROM audit_log l LEFT JOIN users u ON u.id = l.user_id{clause}",
            params,
        )
        pager = _paginate(total, _q_int("page", 1), AUDIT_PER_PAGE)
        logs = _rows(
            conn,
            f"""SELECT l.id, l.action, l.target, l.created_at,
                       u.first_name, u.last_name, u.role
                FROM audit_log l LEFT JOIN users u ON u.id = l.user_id{clause}
                ORDER BY l.id DESC LIMIT ? OFFSET ?""",
            params + [AUDIT_PER_PAGE, (pager["page"] - 1) * AUDIT_PER_PAGE],
        )
        actions = [
            row[0]
            for row in conn.execute(
                "SELECT DISTINCT action FROM audit_log ORDER BY action"
            ).fetchall()
        ]
    finally:
        conn.close()
    return render_template(
        "admin/audit.html", logs=logs, q=q, action=action, actions=actions, pager=pager
    )


BACKUP_EXCLUDED_COLUMNS = {"password_hash", "totp_secret", "code_hash", "email_code_hash", "telegram_link_code_hash"}


def _dump_postgres_json(conn):
    """Snapshot of every table as JSON (PostgreSQL has no file to copy)."""
    dump = {"dumped_at": datetime.now().isoformat(), "engine": "postgres", "tables": {}}
    rows = conn.execute(
        "SELECT table_name FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY table_name"
    ).fetchall()
    for row in rows:
        name = row["table_name"]
        try:
            data = conn.execute(f'SELECT * FROM "{name}"').fetchall()
        except Exception:
            continue
        dump["tables"][name] = [
            {k: (v.isoformat() if hasattr(v, "isoformat") else v)
             for k, v in dict(r).items() if k not in BACKUP_EXCLUDED_COLUMNS}
            for r in data
        ]
    return json.dumps(dump, ensure_ascii=False, default=str).encode("utf-8")


def _sqlite_backup_bytes():
    source = db_connect(row_factory=False)
    sink = sqlite3.connect(":memory:")
    try:
        source.backup(sink)
        return sink.serialize()
    finally:
        sink.close()
        source.close()


@bp.route("/backup")
@admin_required
def backup():
    """Download a consistent snapshot of the database.

    On SQLite a plain file copy would miss everything still sitting in the
    WAL sidecar files, so the sqlite backup API is used instead. On
    PostgreSQL (Supabase) there is no file to copy, so every table is
    dumped to JSON.
    """
    if is_postgres():
        conn = db_connect()
        try:
            payload = io.BytesIO(_dump_postgres_json(conn))
        finally:
            conn.close()
        payload.seek(0)
        return send_file(
            payload,
            as_attachment=True,
            download_name="quantix_backup.json",
            mimetype="application/json",
        )
    payload = io.BytesIO(_sqlite_backup_bytes())
    payload.seek(0)
    return send_file(
        payload,
        as_attachment=True,
        download_name="quantix_backup.db",
        mimetype="application/vnd.sqlite3",
    )


def _backup_files():
    backup_dir = _backup_dir()
    files = []
    for name in os.listdir(backup_dir):
        if not (name.endswith(".db") or name.endswith(".json")) or not BACKUP_NAME_RE.match(name):
            continue
        path = os.path.join(backup_dir, name)
        try:
            stat = os.stat(path)
        except OSError:
            continue
        files.append(
            {
                "name": name,
                "size": stat.st_size,
                "size_human": _human_size(stat.st_size),
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%d.%m.%Y %H:%M"),
            }
        )
    files.sort(key=lambda item: item["name"], reverse=True)
    return files


def _safe_backup_path(name):
    if not BACKUP_NAME_RE.match(name or ""):
        return None
    backup_dir = os.path.realpath(_backup_dir())
    path = os.path.realpath(os.path.join(backup_dir, name))
    if os.path.dirname(path) != backup_dir:
        return None
    return path


@bp.route("/backups")
@admin_required
def backups():
    files = _backup_files()
    total_size = sum(item["size"] for item in files)
    return render_template(
        "admin/backups.html",
        files=files,
        total_size=total_size,
        total_size_human=_human_size(total_size),
    )


@bp.route("/backups/create", methods=["POST"])
@admin_required
def create_backup():
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    if is_postgres():
        name = f"quantix_{stamp}.json"
        conn = db_connect()
        try:
            payload = _dump_postgres_json(conn)
        finally:
            conn.close()
        with open(os.path.join(_backup_dir(), name), "wb") as fh:
            fh.write(payload)
        _audit("create_backup", name)
        flash(f"Резервная копия создана: {name}", "success")
        return redirect(url_for("admin.backups"))
    name = f"quantix_{stamp}.db"
    path = os.path.join(_backup_dir(), name)
    source = db_connect(row_factory=False)
    sink = sqlite3.connect(path)
    try:
        source.backup(sink)
    finally:
        sink.close()
        source.close()
    _audit("create_backup", name)
    flash(f"Резервная копия создана: {name}", "success")
    return redirect(url_for("admin.backups"))


@bp.route("/backups/<path:name>/download")
@admin_required
def download_backup(name):
    path = _safe_backup_path(name)
    if not path or not os.path.isfile(path):
        abort(404)
    return send_file(path, as_attachment=True, download_name=os.path.basename(path))


@bp.route("/backups/<path:name>/delete", methods=["POST"])
@admin_required
def delete_backup(name):
    path = _safe_backup_path(name)
    if not path or not os.path.isfile(path):
        flash("Файл резервной копии не найден", "error")
        return redirect(url_for("admin.backups"))
    try:
        os.remove(path)
    except OSError:
        flash("Не удалось удалить файл", "error")
        return redirect(url_for("admin.backups"))
    _audit("delete_backup", name)
    flash("Резервная копия удалена", "success")
    return redirect(url_for("admin.backups"))


@bp.route("/export/attempts.csv")
@admin_required
def export_attempts():
    conn = db_connect()
    try:
        rows = _attempts_rows(conn)
    finally:
        conn.close()
    return _csv_response(rows, ATTEMPT_EXPORT_COLUMNS, "attempts.csv")


@bp.route("/export/users.csv")
@admin_required
def export_users():
    conn = db_connect()
    try:
        rows = _users_rows(conn)
    finally:
        conn.close()
    return _csv_response(rows, USER_EXPORT_COLUMNS, "users.csv")


@bp.route("/export/attempts.xlsx")
@admin_required
def export_attempts_xlsx():
    conn = db_connect()
    try:
        rows = _attempts_rows(conn)
    finally:
        conn.close()
    return _xlsx_response(rows, ATTEMPT_EXPORT_COLUMNS, "Attempts", "attempts.xlsx")


@bp.route("/export/users.xlsx")
@admin_required
def export_users_xlsx():
    conn = db_connect()
    try:
        rows = _users_rows(conn)
    finally:
        conn.close()
    return _xlsx_response(rows, USER_EXPORT_COLUMNS, "Users", "users.xlsx")


@bp.route("/system")
@admin_required
def system():
    import platform

    from app.config import Config
    from app.services.mailer import mail_is_configured

    conn = db_connect()
    try:
        if is_postgres():
            names = conn.execute(
                "SELECT table_name AS name FROM information_schema.tables "
                "WHERE table_schema = 'public' AND table_type = 'BASE TABLE' "
                "ORDER BY table_name"
            ).fetchall()
            meta = {
                "db_path": "Supabase (PostgreSQL)",
                "db_size": 0,
                "db_size_human": "—",
                "journal_mode": "postgres",
                "page_size": 0,
                "page_count": 0,
            }
            tables = []
            for row in names:
                name = row["name"]
                try:
                    count = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
                except Exception:
                    continue
                tables.append({"name": name, "count": count})
            tables.sort(key=lambda item: (-item["count"], item["name"]))
            busy_tables = sum(1 for item in tables if item["count"])
        else:
            db_path = get_db_path()
            db_size = os.path.getsize(db_path) if os.path.exists(db_path) else 0
            tables = []
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall():
                name = row["name"]
                try:
                    count = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
                except sqlite3.Error:
                    continue
                tables.append({"name": name, "count": count})
            tables.sort(key=lambda item: (-item["count"], item["name"]))
            busy_tables = sum(1 for item in tables if item["count"])
            meta = {
                "db_path": db_path,
                "db_size": db_size,
                "db_size_human": _human_size(db_size),
                "journal_mode": conn.execute("PRAGMA journal_mode").fetchone()[0],
                "page_size": conn.execute("PRAGMA page_size").fetchone()[0],
                "page_count": conn.execute("PRAGMA page_count").fetchone()[0],
            }
    finally:
        conn.close()
    uploads = _dir_stats(os.path.join(_root_dir(), "static", "uploads"))
    backup_files = _backup_files()
    cfg = {
        "mail_configured": mail_is_configured(),
        "debug": bool(Config.DEBUG),
        "tables": tables,
        "tables_used": busy_tables,
        "uploads": uploads,
        "backups": {
            "count": len(backup_files),
            "human": _human_size(sum(item["size"] for item in backup_files)),
        },
        "python": platform.python_version(),
        "flask": _flask_version(),
        "platform": f"{platform.system()} {platform.release()}",
        "uptime": _human_duration(int(time.time() - _STARTED_AT)),
        "started": datetime.fromtimestamp(_STARTED_AT).strftime("%d.%m.%Y %H:%M"),
        "app_version": getattr(Config, "APP_VERSION", "1.0"),
        "max_upload": _human_size(current_app.config.get("MAX_CONTENT_LENGTH", 0)),
        "env": current_app.config.get("ENV") or "production",
        "db_meta": meta,
        "integrity": None,
    }
    return render_template("admin/system.html", cfg=cfg)


@bp.route("/system/check", methods=["POST"])
@admin_required
def system_check():
    conn = db_connect()
    try:
        if is_postgres():
            conn.execute("SELECT 1").fetchone()
            result = "ok"
            fk_ok = True
        else:
            result = conn.execute("PRAGMA integrity_check").fetchone()[0]
            fk_ok = not conn.execute("PRAGMA foreign_key_check").fetchall()
    except Exception as error:
        result = f"ошибка проверки: {error}"
        fk_ok = False
    finally:
        conn.close()
    _audit("integrity_check", str(result)[:120])
    if result == "ok" and fk_ok:
        flash("Проверка целостности БД: всё в порядке", "success")
    else:
        flash(f"Проверка целостности БД: {result}", "error")
    return redirect(url_for("admin.system"))


def _flask_version():
    try:
        from importlib.metadata import version

        return version("flask")
    except Exception:
        return "—"


def _human_duration(seconds):
    seconds = max(int(seconds), 0)
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes = rest // 60
    if days:
        return f"{days} д {hours} ч"
    if hours:
        return f"{hours} ч {minutes} мин"
    return f"{minutes} мин"


@bp.route("/groups")
@admin_required
def groups():
    return redirect(url_for("learning.admin_index"))
