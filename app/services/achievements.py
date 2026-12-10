from datetime import UTC, datetime

from app.db import connect as db_connect


def _db():
    return db_connect()


def award(user_id, code):
    conn = _db()
    try:
        conn.execute("INSERT OR IGNORE INTO user_achievements (user_id, code, earned_at) VALUES (?,?,?)",
                    (user_id, code, datetime.now(UTC).isoformat()))
        conn.commit()
    finally:
        conn.close()


def list_for_user(user_id):
    conn = _db()
    try:
        rows = conn.execute(
            """SELECT a.code, a.title, a.description, ua.earned_at
               FROM achievements a LEFT JOIN user_achievements ua
               ON ua.code = a.code AND ua.user_id = ? ORDER BY a.code""",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    return rows
