from app.db import connect as db_connect


def _db():
    return db_connect()


def get(user_id):
    conn = _db()
    try:
        r = conn.execute("SELECT points FROM user_reputation WHERE user_id = ?", (user_id,)).fetchone()
        return r["points"] if r else 0
    finally:
        conn.close()


def top(limit=20):
    conn = _db()
    try:
        return conn.execute(
            """SELECT u.id, u.first_name, u.last_name, COALESCE(r.points,0) AS points
               FROM users u LEFT JOIN user_reputation r ON r.user_id=u.id
               ORDER BY points DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    finally:
        conn.close()
