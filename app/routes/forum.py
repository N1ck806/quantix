from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.db import connect as db_connect

bp = Blueprint("forum", __name__, url_prefix="/forum")


def _db():
    return db_connect()


def _require_login():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    return None


@bp.route("/")
def index():
    q = (request.args.get("q") or "").strip()
    sort = (request.args.get("sort") or "new").strip()
    if sort not in ("new", "active", "popular"):
        sort = "new"
    order = {
        "new": "t.is_pinned DESC, t.created_at DESC",
        "active": "t.is_pinned DESC, last_activity DESC",
        "popular": "t.is_pinned DESC, replies DESC, t.created_at DESC",
    }[sort]
    conn = _db()
    try:
        topics = conn.execute(
            f"""SELECT t.*, u.first_name, u.last_name,
                      (SELECT COUNT(*) FROM forum_posts p WHERE p.topic_id=t.id) AS replies,
                      COALESCE((SELECT MAX(p.created_at) FROM forum_posts p WHERE p.topic_id=t.id), t.created_at) AS last_activity
               FROM forum_topics t JOIN users u ON u.id=t.user_id ORDER BY {order}""",
        ).fetchall()
    finally:
        conn.close()
    if q:
        needle = q.casefold()
        topics = [
            t for t in topics
            if needle in (t["title"] or "").casefold() or needle in (t["body"] or "").casefold()
        ]
    return render_template("forum/index.html", topics=topics, q=q, sort=sort)


@bp.route("/topic/<int:tid>")
def topic(tid):
    conn = _db()
    try:
        t = conn.execute(
            "SELECT t.*, u.first_name, u.last_name FROM forum_topics t JOIN users u ON u.id=t.user_id WHERE t.id = ?",
            (tid,),
        ).fetchone()
        if not t:
            flash("Тема не найдена", "error")
            return redirect(url_for("forum.index"))
        posts = conn.execute(
            "SELECT p.*, u.first_name, u.last_name, COALESCE((SELECT SUM(value) FROM forum_votes v WHERE v.post_id=p.id),0) AS score FROM forum_posts p JOIN users u ON u.id=p.user_id WHERE p.topic_id = ? ORDER BY p.created_at",
            (tid,),
        ).fetchall()
    finally:
        conn.close()
    return render_template("forum/topic.html", topic=t, posts=posts)


@bp.route("/topic/create", methods=["POST"])
def create_topic():
    redir = _require_login()
    if redir:
        return redir
    title = (request.form.get("title") or "").strip()
    body = (request.form.get("body") or "").strip()
    try:
        from app.schemas import ForumTopicSchema
        ForumTopicSchema(title=title, body=body)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("forum.index"))
    if not title or not body:
        flash("Заполните заголовок и текст", "error")
        return redirect(url_for("forum.index"))
    conn = _db()
    try:
        cur = conn.execute("INSERT INTO forum_topics (user_id, title, body) VALUES (?,?,?)",
                          (session.get("user_id"), title, body))
        tid = cur.lastrowid
        conn.execute("INSERT INTO user_reputation (user_id, points) VALUES (?,5) ON CONFLICT(user_id) DO UPDATE SET points=points+5",
                    (session.get("user_id"),))
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for("forum.topic", tid=tid))


@bp.route("/topic/<int:tid>/delete", methods=["POST"])
def delete_topic(tid):
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    from app.models.user import User
    u = User.get_by_id(session.get("user_id"))
    is_admin = u and u.role in ("admin", "coder")
    conn = _db()
    try:
        topic = conn.execute("SELECT * FROM forum_topics WHERE id = ?", (tid,)).fetchone()
        if not topic:
            flash("Тема не найдена", "error")
            return redirect(url_for("forum.index"))
        if not (is_admin or topic["user_id"] == session.get("user_id")):
            flash("Нет прав", "error")
            return redirect(url_for("forum.index"))
        conn.execute("DELETE FROM forum_posts WHERE topic_id = ?", (tid,))
        conn.execute("DELETE FROM forum_topics WHERE id = ?", (tid,))
        conn.execute("INSERT INTO user_reputation (user_id, points) VALUES (?,0) ON CONFLICT(user_id) DO UPDATE SET points=MAX(0,points-5)",
                    (topic["user_id"],))
        conn.commit()
    finally:
        conn.close()
    flash("Тема удалена", "success")
    return redirect(url_for("forum.index"))

@bp.route("/topic/<int:tid>/<action>", methods=["POST"])
def moderate_topic(tid, action):
    if action not in ("lock", "pin"):
        return redirect(url_for("forum.topic", tid=tid))
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    from app.models.user import User
    u = User.get_by_id(session.get("user_id"))
    is_admin = u and u.role in ("admin", "coder")
    if not is_admin:
        flash("Нет прав", "error")
        return redirect(url_for("forum.topic", tid=tid))
    col = "is_locked" if action == "lock" else "is_pinned"
    conn = _db()
    try:
        topic = conn.execute("SELECT id FROM forum_topics WHERE id = ?", (tid,)).fetchone()
        if not topic:
            flash("Тема не найдена", "error")
            return redirect(url_for("forum.index"))
        conn.execute(
            f"UPDATE forum_topics SET {col} = CASE WHEN {col} = 1 THEN 0 ELSE 1 END WHERE id = ?", (tid,)
        )
        conn.commit()
    finally:
        conn.close()
    flash("Статус темы изменён", "success")
    return redirect(url_for("forum.topic", tid=tid))


@bp.route("/post/<int:pid>/delete", methods=["POST"])
def delete_post(pid):
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    from app.models.user import User
    u = User.get_by_id(session.get("user_id"))
    is_admin = u and u.role in ("admin", "coder")
    conn = _db()
    try:
        post = conn.execute("SELECT * FROM forum_posts WHERE id = ?", (pid,)).fetchone()
        if not post:
            flash("Пост не найден", "error")
            return redirect(url_for("forum.index"))
        if not (is_admin or post["user_id"] == session.get("user_id")):
            flash("Нет прав", "error")
            return redirect(url_for("forum.topic", tid=post["topic_id"]))
        tid = post["topic_id"]
        conn.execute("DELETE FROM forum_posts WHERE id = ?", (pid,))
        conn.execute("INSERT INTO user_reputation (user_id, points) VALUES (?,0) ON CONFLICT(user_id) DO UPDATE SET points=MAX(0,points-2)",
                    (post["user_id"],))
        conn.commit()
    finally:
        conn.close()
    flash("Пост удалён", "success")
    return redirect(url_for("forum.topic", tid=tid))

@bp.route("/post/<int:pid>/vote", methods=["POST"])
def vote_post(pid):
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    val = int(request.form.get("value", "0"))
    if val not in (1, -1):
        return redirect(request.referrer or url_for("forum.index"))
    conn = _db()
    try:
        post = conn.execute("SELECT * FROM forum_posts WHERE id = ?", (pid,)).fetchone()
        if not post:
            flash("Пост не найден", "error")
            return redirect(url_for("forum.index"))
        if post["user_id"] == session.get("user_id"):
            flash("Нельзя голосовать за свой пост", "error")
            return redirect(request.referrer or url_for("forum.index"))
        existing = conn.execute("SELECT value FROM forum_votes WHERE post_id=? AND user_id=?", (pid, session.get("user_id"))).fetchone()
        if existing:
            if existing["value"] == val:
                conn.execute("DELETE FROM forum_votes WHERE post_id=? AND user_id=?", (pid, session.get("user_id")))
            else:
                conn.execute("UPDATE forum_votes SET value=? WHERE post_id=? AND user_id=?", (val, pid, session.get("user_id")))
        else:
            conn.execute("INSERT INTO forum_votes (post_id, user_id, value) VALUES (?,?,?)", (pid, session.get("user_id"), val))
        conn.commit()
    finally:
        conn.close()
    return redirect(request.referrer or url_for("forum.index"))

@bp.route("/topic/<int:tid>/post", methods=["POST"])
def add_post(tid):
    redir = _require_login()
    if redir:
        return redir
    conn = _db()
    try:
        topic = conn.execute("SELECT * FROM forum_topics WHERE id = ?", (tid,)).fetchone()
        if not topic:
            flash("Тема не найдена", "error")
            return redirect(url_for("forum.index"))
        if topic["is_locked"]:
            flash("Тема закрыта", "error")
            return redirect(url_for("forum.topic", tid=tid))
    finally:
        conn.close()
    body = (request.form.get("body") or "").strip()
    try:
        from app.schemas import ForumPostSchema
        ForumPostSchema(body=body)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("forum.topic", tid=tid))
    if not body:
        flash("Текст обязателен", "error")
        return redirect(url_for("forum.topic", tid=tid))
    conn = _db()
    try:
        conn.execute("INSERT INTO forum_posts (topic_id, user_id, body) VALUES (?,?,?)",
                    (tid, session.get("user_id"), body))
        conn.execute("INSERT INTO user_reputation (user_id, points) VALUES (?,2) ON CONFLICT(user_id) DO UPDATE SET points=points+2",
                    (session.get("user_id"),))
        conn.commit()
    finally:
        conn.close()
    return redirect(url_for("forum.topic", tid=tid))
