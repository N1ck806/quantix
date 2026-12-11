from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from app.db import connect as db_connect

bp = Blueprint("bookmarks", __name__, url_prefix="/bookmarks")


def _db():
    return db_connect()


def _require_login():
    if not session.get("user_id"):
        return redirect(url_for("auth.login"))
    return None


@bp.route("/")
def index():
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    q = (request.args.get("q") or "").strip()
    conn = _db()
    try:
        rows = conn.execute(
            "SELECT * FROM bookmarks WHERE user_id = ? ORDER BY created_at DESC", (uid,)
        ).fetchall()
    finally:
        conn.close()
    if q:
        # SQLite LIKE is ASCII-only, so filter in Python for Cyrillic text.
        needle = q.casefold()
        rows = [
            r for r in rows
            if needle in (r["title"] or "").casefold() or needle in (r["url"] or "").casefold()
        ]
    return render_template("bookmarks/index.html", bookmarks=rows, q=q)


@bp.route("/add", methods=["POST"])
def add():
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    url = (request.form.get("url") or "").strip()
    title = (request.form.get("title") or "").strip()
    try:
        from app.schemas import BookmarkSchema
        BookmarkSchema(url=url, title=title)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(request.referrer or url_for("bookmarks.index"))
    if not url:
        flash("URL required", "error")
        return redirect(request.referrer or url_for("bookmarks.index"))
    conn = _db()
    try:
        conn.execute("INSERT INTO bookmarks (user_id, url, title) VALUES (?,?,?)", (uid, url, title or url))
        conn.commit()
    finally:
        conn.close()
    flash("Bookmark added", "success")
    return redirect(request.referrer or url_for("bookmarks.index"))


@bp.route("/remove/<int:bid>", methods=["POST"])
def remove(bid):
    redir = _require_login()
    if redir:
        return redir
    uid = session.get("user_id")
    conn = _db()
    try:
        conn.execute("DELETE FROM bookmarks WHERE id = ? AND user_id = ?", (bid, uid))
        conn.commit()
    finally:
        conn.close()
    flash("Bookmark removed", "success")
    return redirect(url_for("bookmarks.index"))
