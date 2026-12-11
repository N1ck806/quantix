from datetime import UTC, datetime, timedelta

from app.db import connect as db_connect


def _db():
    return db_connect()


def due_cards(user_id, limit=20):
    conn = _db()
    try:
        today = datetime.now(UTC).date().isoformat()
        return conn.execute(
            "SELECT * FROM srs_cards WHERE user_id = ? AND next_review <= ? ORDER BY next_review LIMIT ?",
            (user_id, today, limit),
        ).fetchall()
    finally:
        conn.close()


def seed_cards(user_id):
    conn0 = _db()
    try:
        n = conn0.execute("SELECT COUNT(*) AS c FROM srs_cards WHERE user_id=?", (user_id,)).fetchone()
        if n and n["c"]:
            return
    except Exception:
        pass
    finally:
        conn0.close()
    # seed from library formulas (simple)
    try:
        from app.library import FORMULA_GROUPS
    except Exception:
        FORMULA_GROUPS = []
    conn = _db()
    try:
        for group in FORMULA_GROUPS:
            items = group.get("items", []) if isinstance(group, dict) else getattr(group, "formulas", [])
            for f in items:
                if isinstance(f, dict):
                    def _v(v):
                        return v.get("ru") if isinstance(v, dict) else v
                    key = f.get("id") or _v(f.get("name")) or str(f)
                    front = _v(f.get("name")) or str(f)
                    back = _v(f.get("expr")) or ""
                else:
                    key = getattr(f, "id", None) or getattr(f, "name", str(f))
                    front = getattr(f, "name", str(f))
                    back = getattr(f, "expr", "")
                try:
                    conn.execute(
                        "INSERT OR IGNORE INTO srs_cards (user_id, item_key, front, back, next_review) VALUES (?,?,?,?,?)",
                        (user_id, str(key), str(front), str(back), datetime.now(UTC).date().isoformat()),
                    )
                except Exception:
                    pass
        conn.commit()
    finally:
        conn.close()


def review(user_id, card_id, correct):
    conn = _db()
    try:
        card = conn.execute("SELECT * FROM srs_cards WHERE id = ? AND user_id = ?", (card_id, user_id)).fetchone()
        if not card:
            return
        interval = card["interval"] or 1
        ease = card["ease"] or 2.5
        if correct:
            interval = round(interval * ease)
            ease = min(3.0, ease + 0.1)
        else:
            interval = 1
            ease = max(1.3, ease - 0.2)
        nxt = (datetime.now(UTC).date() + timedelta(days=interval)).isoformat()
        conn.execute(
            "UPDATE srs_cards SET interval = ?, ease = ?, next_review = ?, last_review = ? WHERE id = ?",
            (interval, ease, nxt, datetime.now(UTC).isoformat(), card_id),
        )
        conn.commit()
    finally:
        conn.close()
