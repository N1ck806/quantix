import datetime
import io
import random

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)

from app.services.pdf_report import build_report

from app.db import connect as db_connect
from app.library import SECTIONS
from app.services.account import build_profile_view
from app.models.user import User

bp = Blueprint("main", __name__)

# Maximum number of search hits per source, so one table cannot flood the page.
SEARCH_LIMIT_PER_KIND = 20


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/report/quantix.pdf")
def pdf_report():
    """Personal PDF report. Only signed-in users get it, with their real data."""
    user = g.get("user")
    if not user:
        flash("Войдите или зарегистрируйтесь, чтобы скачать персональный PDF.", "error")
        return redirect(url_for("auth.login", next=url_for("main.pdf_report")))
    from app.services import learning_path

    conn = db_connect()
    try:
        learning = learning_path.report_data(conn, int(user["id"]))
    finally:
        conn.close()
    payload = build_report(user, learning)
    account = (user.get("last_name") or user.get("first_name") or "quantix").strip()
    account = "".join(ch for ch in account.lower() if ch.isalnum()) or "quantix"
    filename = "quantix-%s-%s.pdf" % (account, datetime.date.today().isoformat())
    return send_file(
        io.BytesIO(payload),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
        max_age=0,
    )


@bp.route("/search")
def search():
    q = (request.args.get("q") or "").strip()
    results = []
    if not q:
        return render_template("search.html", q=q, results=results)

    needle = q.casefold()
    for sec in SECTIONS:
        title = getattr(sec, "title", None)
        title_ru = title.ru if hasattr(title, "ru") else str(title)
        summary = getattr(sec, "summary", None)
        summary_ru = summary.ru if hasattr(summary, "ru") else str(summary)
        if needle in (title_ru + " " + summary_ru).casefold():
            results.append({
                "kind": "section",
                "title": title_ru,
                "url": "/library/section/" + sec.slug,
                "snippet": summary_ru[:120],
            })

    uid = session.get("user_id")
    conn = db_connect()
    # SQLite LIKE is ASCII-only, so Cyrillic queries filter visible rows in
    # Python after the visibility check; the SQL below only scopes access.
    try:
        # Same visibility rule as the learning pages: public, own, group member
        # or granted access. Anonymous search must never leak private rows;
        # uid=None simply matches nothing in the OR branches below.
        for row in conn.execute(
            """SELECT id,title,content FROM learning_materials
               WHERE (is_public = 1 OR created_by = ?
                      OR group_id IN (SELECT group_id FROM learning_group_members WHERE user_id = ?)
                      OR id IN (SELECT material_id FROM learning_material_access WHERE user_id = ?)) LIMIT ?""",
            (uid, uid, uid, SEARCH_LIMIT_PER_KIND),
        ):
            if needle not in ((row["title"] or "") + " " + (row["content"] or "")).casefold():
                continue
            results.append({
                "kind": "material",
                "title": row["title"],
                "url": "/learning/material/" + str(row["id"]),
                "snippet": (row["content"] or "")[:120],
            })
        for row in conn.execute(
            """SELECT id,title,description FROM learning_tests
               WHERE (is_public = 1 OR created_by = ?
                      OR group_id IN (SELECT group_id FROM learning_group_members WHERE user_id = ?)) LIMIT ?""",
            (uid, uid, SEARCH_LIMIT_PER_KIND),
        ):
            if needle not in ((row["title"] or "") + " " + (row["description"] or "")).casefold():
                continue
            results.append({
                "kind": "test",
                "title": row["title"],
                "url": "/learning/test/" + str(row["id"]),
                "snippet": (row["description"] or "")[:120],
            })
        # Formulas and tools from the static library (no DB rows involved).
        from app.library import FORMULA_GROUPS

        def _ru(value):
            if isinstance(value, dict):
                return str(value.get("ru") or "")
            return str(value or "")

        for group in FORMULA_GROUPS:
            for item in group.get("items", []):
                name = _ru(item.get("name"))
                expr = _ru(item.get("expr"))
                if needle in (name + " " + expr).casefold():
                    results.append({"kind": "formula", "title": name,
                                    "url": "/library/formulas", "snippet": expr[:120]})
        for sec in SECTIONS:
            for tool in sec.get("tools", []):
                label = _ru(tool.get("label"))
                desc = _ru(tool.get("desc"))
                if needle in (label + " " + desc).casefold():
                    results.append({"kind": "tool", "title": label,
                                    "url": "/laboratory/#" + str(tool.get("id", "")),
                                    "snippet": desc[:120]})
        # Forum topics (public by design) and LMS courses (public or enrolled/own).
        for row in conn.execute(
            "SELECT id,title,body FROM forum_topics LIMIT ?",
            (SEARCH_LIMIT_PER_KIND,),
        ):
            if needle not in ((row["title"] or "") + " " + (row["body"] or "")).casefold():
                continue
            results.append({"kind": "forum", "title": row["title"],
                            "url": "/forum/topic/" + str(row["id"]),
                            "snippet": (row["body"] or "")[:120]})
        for row in conn.execute(
            """SELECT id,title,description FROM lms_courses
               WHERE (is_public = 1 OR teacher_id = ?
                      OR id IN (SELECT course_id FROM lms_enrollments WHERE user_id = ?)) LIMIT ?""",
            (uid, uid, SEARCH_LIMIT_PER_KIND),
        ):
            if needle not in ((row["title"] or "") + " " + (row["description"] or "")).casefold():
                continue
            results.append({"kind": "course", "title": row["title"],
                            "url": "/lms/course/" + str(row["id"]),
                            "snippet": (row["description"] or "")[:120]})
    finally:
        conn.close()
    return render_template("search.html", q=q, results=results)


def _today_challenge(conn, today):
    """Return today's challenge row, creating it on first request of the day."""
    row = conn.execute("SELECT * FROM daily_challenges WHERE day = ?", (today,)).fetchone()
    if row:
        return row
    a = random.randint(1, 20)
    b = random.randint(1, 20)
    op = random.choice(["+", "-", "*"])
    if op == "-":
        if a < b:
            a, b = b, a
        expr, ans = f"{a} - {b}", a - b
    elif op == "*":
        a = random.randint(2, 12)
        b = random.randint(2, 12)
        expr, ans = f"{a} * {b}", a * b
    else:
        expr, ans = f"{a} + {b}", a + b
    conn.execute(
        "INSERT INTO daily_challenges (day, expression, answer) VALUES (?,?,?)",
        (today, expr, str(ans)),
    )
    conn.commit()
    return conn.execute("SELECT * FROM daily_challenges WHERE day = ?", (today,)).fetchone()


def _current_streak(conn, uid):
    """Count consecutive correct days ending today."""
    streak = 0
    expected = datetime.date.today()
    rows = conn.execute(
        "SELECT day FROM daily_attempts WHERE user_id = ? AND is_correct = 1 ORDER BY day DESC",
        (uid,),
    ).fetchall()
    for row in rows:
        if row["day"] != expected.isoformat():
            break
        streak += 1
        expected -= datetime.timedelta(days=1)
    return streak


@bp.route("/daily", methods=["GET", "POST"])
def daily():
    # Canonical daily task lives in the trainer (/learning/daily).
    # Keep this URL as a redirect so old links/bookmarks still work.
    if request.method == "POST":
        return redirect(url_for("learning.daily"))
    return redirect(url_for("learning.daily"))


def _award_daily_awards(conn, uid):
    try:
        from app.services.achievements import award

        award(uid, "daily_first")
        streak = _current_streak(conn, uid)
        if streak >= 3:
            award(uid, "streak_3")
        if streak >= 7:
            award(uid, "streak_7")
    except Exception:
        bp.logger.debug("daily achievements failed for user %s", uid, exc_info=True)


@bp.route("/achievements")
def achievements():
    uid = session.get("user_id")
    if not uid:
        return redirect(url_for("auth.login"))
    from app.services.achievements import list_for_user

    return render_template("learning/achievements.html", achievements=list_for_user(uid))


@bp.route("/leaderboard")
def leaderboard():
    conn = db_connect()
    try:
        rows = conn.execute(
            """SELECT u.id, u.first_name, u.last_name, u.certified_at,
                      COUNT(a.id) AS attempts, COALESCE(SUM(a.passed),0) AS passed,
                      COALESCE(SUM(a.score),0) AS total_score,
                      COALESCE((SELECT points FROM user_reputation r WHERE r.user_id=u.id),0) AS reputation
               FROM users u
               LEFT JOIN learning_attempts a ON a.user_id = u.id
               GROUP BY u.id
               ORDER BY passed DESC, total_score DESC, attempts DESC
               LIMIT 30"""
        ).fetchall()
    finally:
        conn.close()
    return render_template("learning/leaderboard.html", rows=rows)


@bp.route("/srs", methods=["GET"])
def srs():
    uid = session.get("user_id")
    if not uid:
        return redirect(url_for("auth.login"))
    from app.services.srs import due_cards, seed_cards

    seed_cards(uid)
    return render_template("learning/srs.html", cards=due_cards(uid))


@bp.route("/srs/review/<int:card_id>", methods=["POST"])
def srs_review(card_id):
    uid = session.get("user_id")
    if not uid:
        return redirect(url_for("auth.login"))
    correct = request.form.get("result") == "correct"
    from app.services.srs import review

    review(uid, card_id, correct)
    return redirect(url_for("main.srs"))


@bp.route("/lab3d")
def lab3d():
    return render_template("lab3d.html")


@bp.route("/history/views")
def view_history():
    uid = session.get("user_id")
    if not uid:
        return redirect(url_for("auth.login"))
    conn = db_connect()
    try:
        rows = conn.execute(
            "SELECT * FROM view_history WHERE user_id = ? ORDER BY viewed_at DESC LIMIT 100",
            (uid,),
        ).fetchall()
    finally:
        conn.close()
    return render_template("view_history.html", rows=rows)


@bp.route("/history/views/clear", methods=["POST"])
def clear_view_history():
    uid = session.get("user_id")
    if not uid:
        return redirect(url_for("auth.login"))
    conn = db_connect(row_factory=False)
    try:
        conn.execute("DELETE FROM view_history WHERE user_id = ?", (uid,))
        conn.commit()
    finally:
        conn.close()
    flash("История просмотров очищена", "success")
    return redirect(url_for("main.view_history"))


@bp.route("/subscription")
@bp.route("/subscriptions")
def subscription():
    if not g.get("user"):
        flash("Требуется вход в систему", "error")
        return redirect(url_for("auth.login"))
    user = User.get_by_id(g.user["id"])
    has_subscription = bool(user and user.has_learning_access())
    # admin/coder always have built-in access
    built_in = bool(user and user.role in ("admin", "coder", "teacher"))
    return render_template(
        "subscription/index.html",
        user=g.user,
        has_subscription=has_subscription,
        built_in=built_in,
        subscription_until=(user.subscription_until if user else None),
    )


@bp.route("/subscription/activate", methods=["POST"])
def subscription_activate():
    if not g.get("user"):
        flash("Требуется вход в систему", "error")
        return redirect(url_for("auth.login"))
    from app.services.security import validate_csrf

    try:
        validate_csrf()
    except Exception:
        flash("Сессия истекла. Попробуйте ещё раз.", "error")
        return redirect(url_for("main.subscription"))
    user = User.get_by_id(g.user["id"])
    if user:
        user.grant_subscription(30)
    flash("Подписка активирована. Доступ к разделу обучения открыт.", "success")
    return redirect(url_for("main.subscription"))


@bp.route("/settings")
def settings():
    account = build_profile_view(g.user) if g.user else None
    return render_template(
        "settings/index.html",
        account=account,
        telegram_code=session.pop("telegram_code_preview", None),
        email_code=session.pop("email_code_preview", None),
        telegram_bot_username=current_app.config.get("TELEGRAM_BOT_USERNAME", ""),
    )
