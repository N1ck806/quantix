from datetime import UTC, datetime

from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from app.db import connect as db_connect

bp = Blueprint("lms", __name__, url_prefix="/lms")


def _db():
    return db_connect()


def _require_login():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    return None


def _is_teacher(user):
    return bool(user) and user.get("role") in ("admin", "coder", "teacher")


def _is_admin(user):
    return bool(user) and user.get("role") in ("admin", "coder")


def _can_manage_course(conn, course_id, user):
    """Course owners and admins may change a course's contents.

    Checking only ``_is_teacher`` let any teacher add modules, assignments and
    certificates to somebody else's course.
    """
    if not user:
        return False
    if _is_admin(user):
        return True
    row = conn.execute("SELECT teacher_id FROM lms_courses WHERE id=?", (course_id,)).fetchone()
    return bool(row) and row["teacher_id"] == user.get("id")


def _can_view_course(conn, course, user):
    """Read access: public course, enrolled student, author, teacher/admin."""
    if not user or not course:
        return False
    if _is_admin(user) or _can_manage_course(conn, course["id"], user):
        return True
    if course["is_public"] == 1:
        return True
    return bool(conn.execute(
        "SELECT 1 FROM lms_enrollments WHERE course_id=? AND user_id=?",
        (course["id"], user.get("id")),
    ).fetchone())


def _course_of_module(conn, module_id):
    row = conn.execute("SELECT course_id FROM lms_modules WHERE id=?", (module_id,)).fetchone()
    return row["course_id"] if row else None


def _course_of_assignment(conn, assignment_id):
    row = conn.execute(
        "SELECT course_id FROM lms_assignments WHERE id=?", (assignment_id,)
    ).fetchone()
    return row["course_id"] if row else None


def _positive_int(raw, default=None, maximum=10**9):
    """Parse a form integer without turning bad input into a 500."""
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return default
    return value if 0 <= value <= maximum else default


@bp.route("/")
def index():
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    q = (request.args.get("q") or "").strip()
    scope = (request.args.get("scope") or "all").strip()
    if scope not in ("all", "mine", "available"):
        scope = "all"
    conn = _db()
    try:
        base = """
            SELECT c.*, u.first_name AS teacher_first, u.last_name AS teacher_last,
                   (SELECT COUNT(*) FROM lms_enrollments e WHERE e.course_id=c.id) AS students,
                   (SELECT COUNT(*) FROM lms_modules m WHERE m.course_id=c.id) AS modules,
                   (SELECT COUNT(*) FROM lms_assignments a WHERE a.course_id=c.id) AS assignments
            FROM lms_courses c LEFT JOIN users u ON u.id=c.teacher_id
            WHERE (c.is_public=1 OR c.teacher_id=? OR c.id IN (SELECT course_id FROM lms_enrollments WHERE user_id=?))
        """
        params = [uid, uid]
        if scope == "mine":
            base += " AND c.id IN (SELECT course_id FROM lms_enrollments WHERE user_id=?)"
            params.append(uid)
        elif scope == "available":
            base += " AND c.is_public=1 AND c.id NOT IN (SELECT course_id FROM lms_enrollments WHERE user_id=?)"
            params.append(uid)
        base += " ORDER BY c.created_at DESC"
        rows = conn.execute(base, params).fetchall()
        enrolled_ids = {
            r["id"] for r in conn.execute(
                "SELECT course_id AS id FROM lms_enrollments WHERE user_id=?", (uid,)
            ).fetchall()
        }
    finally:
        conn.close()
    if q:
        # SQLite LIKE is ASCII-only, so filter in Python for Cyrillic text.
        needle = q.casefold()
        rows = [
            r for r in rows
            if needle in (r["title"] or "").casefold() or needle in (r["description"] or "").casefold()
        ]
    enrolled = [r for r in rows if r["id"] in enrolled_ids]
    available = [r for r in rows if r["id"] not in enrolled_ids]
    if scope == "mine":
        available = []
    elif scope == "available":
        enrolled = []
    return render_template("lms/index.html", enrolled=enrolled, available=available, q=q, scope=scope)


@bp.route("/schedule/create", methods=["POST"])
def create_schedule():
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.schedule"))
    cid = _positive_int(request.form.get("course_id"))
    title = (request.form.get("title") or "").strip()
    starts = (request.form.get("starts_at") or "").strip()
    ends = (request.form.get("ends_at") or "").strip() or None
    location = (request.form.get("location") or "").strip() or None
    if not cid or not title or not starts:
        flash("Укажите курс, название и начало занятия", "error")
        return redirect(url_for("lms.schedule"))
    conn = _db()
    try:
        if not _can_manage_course(conn, cid, g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.schedule"))
        conn.execute(
            "INSERT INTO lms_schedule (course_id, title, starts_at, ends_at, location) VALUES (?,?,?,?,?)",
            (cid, title, starts, ends, location),
        )
        conn.commit()
    finally:
        conn.close()
    flash("Событие добавлено в расписание", "success")
    return redirect(url_for("lms.schedule"))


@bp.route("/schedule/<int:sid>/delete", methods=["POST"])
def delete_schedule(sid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.schedule"))
    conn = _db()
    try:
        row = conn.execute("SELECT course_id FROM lms_schedule WHERE id=?", (sid,)).fetchone()
        if not row:
            flash("Событие не найдено", "error")
            return redirect(url_for("lms.schedule"))
        if not _can_manage_course(conn, row["course_id"], g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.schedule"))
        conn.execute("DELETE FROM lms_schedule WHERE id=?", (sid,))
        conn.commit()
    finally:
        conn.close()
    flash("Событие удалено", "success")
    return redirect(url_for("lms.schedule"))


@bp.route("/course/<int:cid>")
def course(cid):
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    conn = _db()
    try:
        c = conn.execute("SELECT * FROM lms_courses WHERE id=?", (cid,)).fetchone()
        if not c:
            flash("Курс не найден", "error")
            return redirect(url_for("lms.index"))
        if not _can_view_course(conn, c, g.get("user")):
            flash("Курс недоступен", "error")
            return redirect(url_for("lms.index"))
        modules = conn.execute("SELECT * FROM lms_modules WHERE course_id=? ORDER BY position", (cid,)).fetchall()
        lessons_map = {}
        for m in modules:
            lessons_map[m["id"]] = conn.execute("SELECT * FROM lms_lessons WHERE module_id=? ORDER BY position", (m["id"],)).fetchall()
        assignments = conn.execute("SELECT * FROM lms_assignments WHERE course_id=? ORDER BY due_date", (cid,)).fetchall()
        enrolled = conn.execute("SELECT 1 FROM lms_enrollments WHERE course_id=? AND user_id=?", (cid, uid)).fetchone()
        cert = conn.execute("SELECT 1 FROM lms_certificates WHERE course_id=? AND user_id=?", (cid, uid)).fetchone()
        enrolled_users = conn.execute("SELECT u.id, u.first_name, u.last_name FROM users u JOIN lms_enrollments e ON e.user_id=u.id WHERE e.course_id=?", (cid,)).fetchall()
    finally:
        conn.close()
    return render_template("lms/course.html", course=c, modules=modules, lessons_map=lessons_map, assignments=assignments, enrolled=bool(enrolled), certified=bool(cert), enrolled_users=enrolled_users)


@bp.route("/course/create", methods=["POST"])
def create_course():
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.index"))
    title = (request.form.get("title") or "").strip()
    desc = (request.form.get("description") or "").strip()
    is_public = 1 if request.form.get("is_public") else 0
    if not title:
        flash("Название обязательно", "error")
        return redirect(url_for("lms.index"))
    conn = _db()
    try:
        cur = conn.execute("INSERT INTO lms_courses (title, description, teacher_id, is_public) VALUES (?,?,?,?)",
                          (title, desc, session.get("user_id"), is_public))
        cid = cur.lastrowid
        conn.commit()
    finally:
        conn.close()
    flash("Курс создан", "success")
    return redirect(url_for("lms.course", cid=cid))


@bp.route("/course/<int:cid>/enroll", methods=["POST"])
def enroll(cid):
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    conn = _db()
    try:
        course = conn.execute("SELECT * FROM lms_courses WHERE id=?", (cid,)).fetchone()
        if not course:
            flash("Курс не найден", "error")
            return redirect(url_for("lms.index"))
        if course["is_public"] != 1 and not _can_view_course(conn, course, g.get("user")):
            flash("Курс недоступен", "error")
            return redirect(url_for("lms.index"))
        conn.execute("INSERT OR IGNORE INTO lms_enrollments (course_id, user_id) VALUES (?,?)", (cid, uid))
        conn.commit()
    finally:
        conn.close()
    flash("Вы записаны на курс", "success")
    return redirect(url_for("lms.course", cid=cid))


@bp.route("/course/<int:cid>/module/create", methods=["POST"])
def create_module(cid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.course", cid=cid))
    title = (request.form.get("title") or "").strip()
    if not title:
        flash("Название обязательно", "error")
        return redirect(url_for("lms.course", cid=cid))
    conn = _db()
    try:
        if not _can_manage_course(conn, cid, g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.course", cid=cid))
        pos = conn.execute("SELECT COALESCE(MAX(position),0)+1 FROM lms_modules WHERE course_id=?", (cid,)).fetchone()[0]
        conn.execute("INSERT INTO lms_modules (course_id, title, position) VALUES (?,?,?)", (cid, title, pos))
        conn.commit()
    finally:
        conn.close()
    flash("Модуль добавлен", "success")
    return redirect(url_for("lms.course", cid=cid))


@bp.route("/module/<int:mid>/lesson/create", methods=["POST"])
def create_lesson(mid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.index"))
    title = (request.form.get("title") or "").strip()
    content = (request.form.get("content") or "").strip()
    try:
        from app.schemas import SubmissionSchema
        SubmissionSchema(content=content)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("lms.index"))
    if not title:
        flash("Название обязательно", "error")
        return redirect(url_for("lms.index"))
    conn = _db()
    try:
        mod = conn.execute("SELECT course_id FROM lms_modules WHERE id=?", (mid,)).fetchone()
        cid = mod["course_id"] if mod else None
        if cid is None or not _can_manage_course(conn, cid, g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.index"))
        pos = conn.execute("SELECT COALESCE(MAX(position),0)+1 FROM lms_lessons WHERE module_id=?", (mid,)).fetchone()[0]
        conn.execute("INSERT INTO lms_lessons (module_id, title, content, position) VALUES (?,?,?,?)", (mid, title, content, pos))
        conn.commit()
    finally:
        conn.close()
    flash("Урок добавлен", "success")
    return redirect(url_for("lms.course", cid=cid) if cid else url_for("lms.index"))


@bp.route("/course/<int:cid>/assignment/create", methods=["POST"])
def create_assignment(cid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.course", cid=cid))
    title = (request.form.get("title") or "").strip()
    desc = (request.form.get("description") or "").strip()
    due = (request.form.get("due_date") or "").strip() or None
    max_score = _positive_int(request.form.get("max_score"), default=100)
    try:
        from app.schemas import AssignmentSchema
        AssignmentSchema(title=title, description=desc, max_score=max_score, due_date=due or "")
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("lms.course", cid=cid))
    if not title:
        flash("Название обязательно", "error")
        return redirect(url_for("lms.course", cid=cid))
    conn = _db()
    try:
        if not _can_manage_course(conn, cid, g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.course", cid=cid))
        conn.execute("INSERT INTO lms_assignments (course_id, title, description, due_date, max_score, created_by) VALUES (?,?,?,?,?,?)",
                    (cid, title, desc, due, max_score, session.get("user_id")))
        conn.commit()
    finally:
        conn.close()
    flash("Задание создано", "success")
    return redirect(url_for("lms.course", cid=cid))


@bp.route("/assignment/<int:aid>")
def assignment(aid):
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    conn = _db()
    try:
        a = conn.execute("SELECT a.*, c.title AS course_title FROM lms_assignments a JOIN lms_courses c ON c.id=a.course_id WHERE a.id=?", (aid,)).fetchone()
        if not a:
            flash("Задание не найдено", "error")
            return redirect(url_for("lms.index"))
        course = conn.execute("SELECT * FROM lms_courses WHERE id=?", (a["course_id"],)).fetchone()
        if not _can_view_course(conn, course, g.get("user")):
            flash("Задание недоступно", "error")
            return redirect(url_for("lms.index"))
        sub = conn.execute("SELECT * FROM lms_submissions WHERE assignment_id=? AND user_id=?", (aid, uid)).fetchone()
        all_subs = []
        if _is_teacher(g.user):
            all_subs = conn.execute(
                "SELECT s.*, u.first_name, u.last_name FROM lms_submissions s JOIN users u ON u.id=s.user_id WHERE s.assignment_id=?",
                (aid,),
            ).fetchall()
    finally:
        conn.close()
    return render_template("lms/assignment.html", assignment=a, submission=sub, all_submissions=all_subs)


@bp.route("/assignment/<int:aid>/submit", methods=["POST"])
def submit_assignment(aid):
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    content = (request.form.get("content") or "").strip()
    try:
        from app.schemas import SubmissionSchema
        SubmissionSchema(content=content)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("lms.assignment", aid=aid))
    conn = _db()
    try:
        course_id = _course_of_assignment(conn, aid)
        if course_id is None:
            flash("Задание не найдено", "error")
            return redirect(url_for("lms.index"))
        course = conn.execute("SELECT * FROM lms_courses WHERE id=?", (course_id,)).fetchone()
        if not _can_view_course(conn, course, g.get("user")) or not conn.execute(
            "SELECT 1 FROM lms_enrollments WHERE course_id=? AND user_id=?", (course_id, uid)
        ).fetchone() and not _can_manage_course(conn, course_id, g.get("user")):
            flash("Нет прав", "error")
            return redirect(url_for("lms.index"))
        conn.execute(
            "INSERT INTO lms_submissions (assignment_id, user_id, content) VALUES (?,?,?) ON CONFLICT(assignment_id, user_id) DO UPDATE SET content=excluded.content, submitted_at=CURRENT_TIMESTAMP",
            (aid, uid, content),
        )
        conn.commit()
    finally:
        conn.close()
    flash("Работа сдана", "success")
    return redirect(url_for("lms.assignment", aid=aid))


@bp.route("/assignment/<int:aid>/grade/<int:uid>", methods=["POST"])
def grade_assignment(aid, uid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.assignment", aid=aid))
    score = _positive_int(request.form.get("score"), default=0)
    feedback = (request.form.get("feedback") or "").strip()
    conn = _db()
    try:
        course_id = _course_of_assignment(conn, aid)
        if course_id is None or not _can_manage_course(conn, course_id, g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.assignment", aid=aid))
        conn.execute(
            "UPDATE lms_submissions SET score=?, feedback=?, graded_at=? WHERE assignment_id=? AND user_id=?",
            (score, feedback, datetime.now(UTC).isoformat(), aid, uid),
        )
        conn.commit()
    finally:
        conn.close()
    flash("Оценка выставлена", "success")
    return redirect(url_for("lms.assignment", aid=aid))


@bp.route("/course/<int:cid>/certificate", methods=["POST"])
def issue_certificate(cid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.user):
        flash("Нет прав", "error")
        return redirect(url_for("lms.course", cid=cid))
    uid = _positive_int(request.form.get("user_id"))
    if not uid:
        flash("Укажите студента", "error")
        return redirect(url_for("lms.course", cid=cid))
    conn = _db()
    try:
        if not _can_manage_course(conn, cid, g.user):
            flash("Нет прав", "error")
            return redirect(url_for("lms.course", cid=cid))
        if not conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
            flash("Студент не найден", "error")
            return redirect(url_for("lms.course", cid=cid))
        conn.execute("INSERT OR IGNORE INTO lms_certificates (course_id, user_id) VALUES (?,?)", (cid, uid))
        conn.commit()
    finally:
        conn.close()
    flash("Сертификат выдан", "success")
    return redirect(url_for("lms.course", cid=cid))


@bp.route("/schedule")
def schedule():
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    conn = _db()
    try:
        rows = conn.execute(
            """SELECT s.*, c.title AS course_title FROM lms_schedule s
               JOIN lms_courses c ON c.id=s.course_id
               WHERE c.teacher_id=? OR c.id IN (SELECT course_id FROM lms_enrollments WHERE user_id=?)
               ORDER BY s.starts_at""",
            (uid, uid),
        ).fetchall()
        teachable = []
        if _is_teacher(g.user):
            teachable = conn.execute("SELECT * FROM lms_courses ORDER BY title").fetchall()
    finally:
        conn.close()
    return render_template("lms/schedule.html", schedule=rows, teachable=teachable, can_manage=_is_teacher(g.user))
