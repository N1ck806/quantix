from datetime import UTC, datetime

from app.db import connect as db_connect


def _db():
    return db_connect()


def log(user_id, action, target=None):
    conn = _db()
    try:
        conn.execute("INSERT INTO audit_log (user_id, action, target, created_at) VALUES (?,?,?,?)",
                    (user_id, action, target, datetime.now(UTC).isoformat()))
        conn.commit()
    finally:
        conn.close()


def recent(limit=100):
    conn = _db()
    try:
        return conn.execute(
            """SELECT a.*, u.first_name, u.last_name FROM audit_log a
               LEFT JOIN users u ON u.id = a.user_id
               ORDER BY a.created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    finally:
        conn.close()
