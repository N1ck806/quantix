import json
import math
import os
import random
import secrets
from datetime import UTC, datetime

from flask import (
    Blueprint,
    abort,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from app.db import connect as db_connect
from app.services import generated_tests as gtests
from app.services import learning_path as lp
from app.services.uploads import (
    MAX_MATERIAL_FILES,
    UploadError,
    delete_material_upload,
    save_material_cover,
    save_material_upload,
    save_material_uploads,
)

bp = Blueprint("learning", __name__, url_prefix="/learning")


def _learning_access(user):
    """Whether ``user`` may open the learning section."""
    if not user:
        return False
    if user.get("role") in ("admin", "coder", "teacher"):
        return True
    until = user.get("subscription_until")
    if not until:
        return False
    try:
        from datetime import datetime

        dt = datetime.fromisoformat(str(until).replace(" ", "T"))
        return dt >= datetime.now()
    except Exception:
        return bool(until)


@bp.before_request
def _require_learning_access():
    if not g.get("user"):
        return redirect(url_for("auth.login"))
    if not _learning_access(g.get("user")):
        flash("Для доступа к разделу обучения необходима подписка", "error")
        return redirect(url_for("main.subscription"))


def _user_difficulty(conn, user_id):
    try:
        rows = conn.execute("SELECT score, max_score FROM learning_attempts WHERE user_id = ?", (user_id,)).fetchall()
    except Exception:
        return "easy"
    total_score = sum((r["score"] or 0) for r in rows)
    total_max = sum((r["max_score"] or 0) for r in rows)
    if total_max <= 0:
        return "easy"
    pct = total_score / total_max * 100.0
    if pct >= 80:
        return "hard"
    if pct >= 50:
        return "medium"
    return "easy"


def _make_options(correct):
    correct = str(correct)
    opts = {correct}
    # numeric distractors
    try:
        cval = int(float(correct))
        numeric = True
    except Exception:
        numeric = False
    attempts = 0
    while len(opts) < 4 and attempts < 50:
        attempts += 1
        if numeric:
            delta = random.choice([-5, -3, -2, -1, 1, 2, 3, 5, 7])
            cand = cval + delta
            if cand != cval:
                opts.add(str(cand))
        else:
            opts.add(correct + " ")
    opts = [o.strip() for o in opts]
    # pad if needed
    while len(opts) < 4:
        opts.append(correct)
    random.shuffle(opts)
    return opts[:4]


def _gen_one(difficulty, gen_min=1, gen_max=20, gen_ops="+,-"):
    # returns (text, answer); gen_* bound the arithmetic kinds when set
    if difficulty == "easy":
        kind = random.choice(["arith", "linear", "distance", "deriv_simple"])
    elif difficulty == "medium":
        kind = random.choice(["matrix2", "integral", "combination", "discriminant", "arith_hard"])
    else:
        kind = random.choice(["matrix3", "integral_cubic", "deriv_point", "probability", "system"])

    if kind == "arith":
        lo = int(gen_min) if gen_min is not None else 1
        hi = int(gen_max) if gen_max is not None else 20
        if hi < lo:
            lo, hi = hi, lo
        ops = [o.strip() for o in str(gen_ops or "+,-").split(",") if o.strip() in ("+", "-", "*")]
        a = random.randint(lo, hi)
        b = random.randint(lo, hi)
        op = random.choice(ops) if ops else random.choice(["+", "-", "*"])
        if op == "+":
            return f"{a} + {b} = ?", a + b
        if op == "-":
            if a < b:
                a, b = b, a
            return f"{a} - {b} = ?", a - b
        return f"{a} * {b} = ?", a * b

    if kind == "arith_hard":
        a = random.randint(10, 50)
        b = random.randint(10, 50)
        op = random.choice(["+", "-", "*"])
        if op == "+":
            return f"{a} + {b} = ?", a + b
        if op == "-":
            if a < b:
                a, b = b, a
            return f"{a} - {b} = ?", a - b
        return f"{a} * {b} = ?", a * b

    if kind == "linear":
        a = random.randint(2, 9)
        b = random.randint(-9, 9)
        c = random.randint(-20, 20)
        # a*x + b = c
        x = (c - b) / a if (c - b) % a == 0 else None
        if x is None:
            c = b + a * random.randint(-5, 5)
            x = (c - b) // a
        return f"{a}*x + {b} = {c}  =>  x = ?", x

    if kind == "distance":
        triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)]
        dx, dy, d = random.choice(triples)
        x1, y1 = 0, 0
        x2, y2 = dx, dy
        return f"Расстояние между ({x1}, {y1}) и ({x2}, {y2}) = ?", d

    if kind == "deriv_simple":
        n = random.randint(2, 5)
        a = random.randint(1, 6)
        x = random.randint(1, 4)
        # f(x)=a*x^n, f'(x)=a*n*x^(n-1)
        ans = a * n * (x ** (n - 1))
        return f"f(x) = {a}*x^{n},  f'({x}) = ?", ans

    if kind == "matrix2":
        a = random.randint(-5, 5)
        b = random.randint(-5, 5)
        c = random.randint(-5, 5)
        d = random.randint(-5, 5)
        det = a * d - b * c
        return f"det[[{a}, {b}], [{c}, {d}]] = ?", det

    if kind == "matrix3":
        # simple diagonal-ish matrix to keep det manageable
        a = random.randint(1, 4)
        b = random.randint(1, 4)
        c = random.randint(1, 4)
        d = random.randint(-3, 3)
        e = random.randint(-3, 3)
        f = random.randint(-3, 3)
        g = random.randint(-3, 3)
        h = random.randint(-3, 3)
        i = random.randint(-3, 3)
        det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
        return f"det 3x3 = ?\n[[{a},{b},{c}],[{d},{e},{f}],[{g},{h},{i}]]", det

    if kind == "integral":
        # ∫_0^1 (a x^2 + b x) dx = a/3 + b/2  -> choose a multiple of 3, b even
        a = random.choice([3, 6, 9])
        b = random.choice([2, 4, 6])
        ans = a // 3 + b // 2
        return f"∫_0^1 ({a}*x^2 + {b}*x) dx = ?", ans

    if kind == "integral_cubic":
        a = random.choice([4, 8, 12])
        # ∫_0^1 a*x^3 dx = a/4
        ans = a // 4
        return f"∫_0^1 {a}*x^3 dx = ?", ans

    if kind == "combination":
        n = random.randint(5, 8)
        k = random.randint(1, n - 1)
        return f"C({n}, {k}) = ?", math.comb(n, k)

    if kind == "discriminant":
        a = random.randint(1, 5)
        b = random.randint(-9, 9)
        c = random.randint(-9, 9)
        D = b * b - 4 * a * c
        return f"D = b^2 - 4ac для a={a}, b={b}, c={c} = ?", D

    if kind == "deriv_point":
        # f(x)=a*x^2 + b*x + c, f'(x)=2a*x+b
        a = random.randint(1, 5)
        b = random.randint(-5, 5)
        c = random.randint(-5, 5)
        x = random.randint(1, 4)
        ans = 2 * a * x + b
        return f"f(x)={a}*x^2+{b}*x+{c},  f'({x}) = ?", ans

    if kind == "probability":
        n = random.randint(2, 6)
        k = random.randint(0, n)
        prob_pct = round(math.comb(n, k) / (2 ** n) * 100)
        return f"Монета подброшена {n} раз. P({k} орлов) ≈ ? %", prob_pct

    if kind == "system":
        # 2x2 system: a x + b y = e; c x + d y = f
        a, b, c, d = 2, 1, 1, 3
        x = random.randint(-3, 3)
        y = random.randint(-3, 3)
        e = a * x + b * y
        f = c * x + d * y
        return f"Система: {a}x+{b}y={e}; {c}x+{d}y={f}. x = ?", x

    # fallback
    a = random.randint(1, 10)
    b = random.randint(1, 10)
    return f"{a} + {b} = ?", a + b


def _gen_questions(test, difficulty="easy"):
    count = test["gen_count"] or 5
    qs = []
    for i in range(count):
        text, ans = _gen_one(difficulty, test["gen_min"], test["gen_max"], test["gen_ops"])
        qs.append({"idx": i, "text": text, "answer": str(ans), "options": _make_options(ans), "points": 1})
    return qs



def _db():
    return db_connect()


def _is_admin(user):
    return bool(user) and user.get("role") in ("admin", "coder")


TEACHER_ROLES = ("teacher", "admin", "coder")


def _is_teacher(user):
    """Teachers may publish learning materials; admins and coders can too."""
    return bool(user) and user.get("role") in TEACHER_ROLES


def _upload_error_message(error):
    code = str(error)
    if code == "file_too_large":
        return "Файл слишком большой (максимум 2 МБ)"
    if code == "too_many_files":
        return (
            "Слишком много файлов: к одному материалу можно прикрепить "
            f"не больше {MAX_MATERIAL_FILES}"
        )
    return "Недопустимый тип файла"


def _discard_new_files(paths):
    """Roll back uploads written for a submission that was not stored."""
    for path in paths:
        delete_material_upload(path)


def _cleanup_replaced_files(data):
    """Delete removed/replaced files only after the row was written."""
    for path in (data or {}).get("cleanup") or []:
        delete_material_upload(path)


def _can_manage_material(conn, user, row):
    """Admins manage every material, teachers only the ones they authored."""
    if not user or not row:
        return False
    if _is_admin(user):
        return True
    return user.get("role") == "teacher" and row["created_by"] == user.get("id")


def _material_dict(row):
    """Row -> dict with a parsed ``attachments`` list for the templates."""
    material = dict(row)
    items = []
    raw = material.get("attachments_json")
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                items = [i for i in parsed if isinstance(i, dict) and i.get("path")]
        except (TypeError, ValueError):
            items = []
    legacy = material.get("file_path")
    if legacy and not any(i.get("path") == legacy for i in items):
        items.append({"name": os.path.basename(legacy), "path": legacy})
    material["attachments"] = items
    return material


def _material_files_from_form():
    files = [f for f in request.files.getlist("files") if f and f.filename]
    if not files:
        legacy = request.files.get("file")
        if legacy and legacy.filename:
            files = [legacy]
    return files


def _store_material_form(existing=None):
    """Validate the studio form and persist its uploads.

    Returns ``(data, error)``; ``data`` is ``None`` when ``error`` is set. New
    files are saved only after the text fields validate, and a rejected file
    rolls back the siblings already written.
    """
    title = (request.form.get("title") or "").strip()
    content = (request.form.get("content") or "").strip()
    link_url = (request.form.get("link_url") or "").strip() or None
    group_id = request.form.get("group_id") or None
    is_public = 1 if request.form.get("is_public") else 0

    if not title:
        return None, "Укажите название материала"
    if len(title) > 120:
        return None, "Название не длиннее 120 символов"
    if len(content) > 20000:
        return None, "Текст материала не длиннее 20000 символов"

    old_attachments = list((existing or {}).get("attachments") or [])
    remove = {p for p in request.form.getlist("remove_attachment") if p}
    files = _material_files_from_form()

    if not content and not files and not link_url and not remove and not existing:
        return None, "Добавьте текст, файл или ссылку"

    kept = [a for a in old_attachments if a.get("path") not in remove]
    if len(kept) + len(files) > MAX_MATERIAL_FILES:
        return None, _upload_error_message("too_many_files")

    cover_upload = None
    new_attachments = []
    try:
        if request.files.get("cover") and request.files.get("cover").filename:
            cover_upload = save_material_cover(request.files.get("cover"))
        new_attachments = save_material_uploads(files)
    except UploadError as error:
        _discard_new_files([cover_upload] + [a["path"] for a in new_attachments])
        return None, _upload_error_message(error)

    new_paths = [a["path"] for a in new_attachments]
    if cover_upload:
        new_paths.append(cover_upload)

    attachments = kept + new_attachments
    if not content and not attachments and not link_url:
        _discard_new_files(new_paths)
        return None, "Добавьте текст, файл или ссылку"

    # Removed files stay on disk until the UPDATE succeeds; deleting them here
    # would lose files the material still points at if the save fails.
    cleanup = [a.get("path") for a in old_attachments if a.get("path") in remove]

    cover_path = (existing or {}).get("cover_path")
    if request.form.get("remove_cover") and cover_path:
        cleanup.append(cover_path)
        cover_path = None
    if cover_upload:
        if cover_path:
            cleanup.append(cover_path)
        cover_path = cover_upload

    return {
        "title": title,
        "content": content,
        "link_url": link_url,
        "group_id": int(group_id) if group_id and str(group_id).isdigit() else None,
        "is_public": is_public,
        "cover_path": cover_path,
        "attachments": attachments,
        "cleanup": [p for p in cleanup if p],
        "new_paths": new_paths,
    }, None


def _can_access(conn, row, user):
    """Visibility rule shared by tests and materials.

    Public items are open to everyone. Otherwise access is limited to the
    author, an admin, and members of the assigned group. An item that is not
    public *and* has no group belongs to its author only — it used to fall
    through to "group_id is None" and open up to every signed-in user.
    """
    if row["is_public"] == 1:
        return True
    user_id = (user or {}).get("id")
    if user_id and row["created_by"] == user_id:
        return True
    if _is_admin(user):
        return True
    if row["group_id"] is None or not user_id:
        return False
    return bool(conn.execute(
        "SELECT 1 FROM learning_group_members WHERE group_id = ? AND user_id = ?",
        (row["group_id"], user_id),
    ).fetchone())


def _user_id():
    return session.get("user_id")


def _require_login():
    if not _user_id():
        return redirect(url_for("auth.login"))
    return None


def _award_path(conn, user_id, progress):
    """Достижения за реальные действия в тренажёре."""
    try:
        from app.services.achievements import award
        solved = conn.execute(
            "SELECT COUNT(*) FROM learn_task_log WHERE user_id = ? AND is_correct = 1", (user_id,)
        ).fetchone()[0]
        if solved:
            award(user_id, "path_first")
        if solved >= 10:
            award(user_id, "path_ten")
        if (progress or {}).get("level", 1) >= 3:
            award(user_id, "path_level_3")
        if (progress or {}).get("mastery", 0) >= 80:
            award(user_id, "path_topic_80")
        _r = conn.execute("SELECT topic_slug FROM learn_task_log WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,)).fetchone()
        slug = (_r["topic_slug"] if _r else None) or (progress or {}).get("slug")
        mastery = (progress or {}).get("mastery", 0)
        if mastery >= 50:
            if slug == "matrices":
                award(user_id, "matrix_master")
            elif slug in ("derivatives", "integrals"):
                award(user_id, "calculus_wiz")
            elif slug == "probability":
                award(user_id, "probability_ace")
            elif slug == "vectors":
                award(user_id, "geometry_pro")
            elif slug == "statistics":
                award(user_id, "numerical_ninja")
        if solved >= 3:
            award(user_id, "speedster")
        streak = lp.overall_streak(conn, user_id)
        if streak >= 3:
            award(user_id, "streak_3")
        if streak >= 7:
            award(user_id, "streak_7")
    except Exception:
        pass


def _certified_row():
    """certified_at is already on the user load_user fetched for this
    request (g.user); a per-route SELECT of the same column is a wasted
    round-trip to Supabase on every learning page."""
    user = g.get("user") or {}
    return {"certified_at": user.get("certified_at")}


@bp.route("/path")
def path():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        progress = lp.all_progress(conn, user_id)
        daily = lp.daily_summary(conn, user_id, progress)
        streak = lp.overall_streak(conn, user_id)
        due_cards = lp.due_review_count(conn, user_id)
        recent = lp.recent_tasks(conn, user_id)
        certified = _certified_row()
    finally:
        conn.close()
    overall = round(sum(p["mastery"] for p in progress.values()) / len(progress)) if progress else 0
    topics = [{**t, "progress": progress[t["slug"]]} for t in lp.TOPICS]
    return render_template(
        "learning/path.html", topics=topics, overall=overall, daily=daily, streak=streak,
        due_cards=due_cards, recent=recent, certified=certified, active="path",
    )



def _related_tools(topic_slug):
    """Map trainer topic -> library/laboratory tools by section slug."""
    mapping = {
        "matrices": ["linear-algebra"],
        "systems": ["linear-algebra"],
        "vectors": ["linear-algebra", "geometry"],
        "derivatives": ["calculus"],
        "integrals": ["calculus", "numerical-methods"],
        "probability": ["probability"],
        "statistics": ["regression", "probability"],
    }
    try:
        from app.library import SECTION_MAP
    except Exception:
        return []
    out = []
    for sec_slug in mapping.get(topic_slug, []):
        sec = SECTION_MAP.get(sec_slug)
        if not sec:
            continue
        for tool in sec.get("tools", []):
            label = tool.get("label")
            label = label.get("ru") if isinstance(label, dict) else label
            out.append({"id": tool.get("id"), "label": label, "section": sec_slug})
    return out

@bp.route("/topic/<slug>")
def topic(slug):
    redir = _require_login()
    if redir:
        return redir
    topic_data = lp.TOPIC_MAP.get(slug)
    if not topic_data:
        abort(404)
    user_id = _user_id()
    conn = _db()
    try:
        progress = lp.get_topic_progress(conn, user_id, slug)
        stats = lp.topic_stats(conn, user_id, slug)
        daily = lp.daily_summary(conn, user_id)
    finally:
        conn.close()
    related = _related_tools(slug)
    return render_template(
        "learning/topic.html", topic=topic_data, progress=progress, stats=stats,
        daily=daily, active="path", related=related,
    )


@bp.route("/train/<slug>", methods=["GET", "POST"])
def train(slug):
    redir = _require_login()
    if redir:
        return redir
    topic_data = lp.TOPIC_MAP.get(slug)
    if not topic_data:
        abort(404)
    user_id = _user_id()
    conn = _db()
    try:
        review = None
        token = ""
        if request.method == "POST":
            token = (request.form.get("token") or "").strip()
            row = conn.execute(
                "SELECT * FROM learn_pending WHERE token = ? AND user_id = ?", (token, user_id)
            ).fetchone()
            if not row:
                flash("Задание устарело — начните новое", "error")
                return redirect(url_for("learning.train", slug=slug))
            task = json.loads(row["payload_json"])
            conn.execute("DELETE FROM learn_pending WHERE token = ?", (token,))
            given = lp.extract_answer(task["kind"], task["spec"], request.form)
            task["given_answer"] = given
            is_correct = lp.check_answer(task, given)
            progress = lp.record_task_result(conn, user_id, task, is_correct)
            if is_correct:
                _award_path(conn, user_id, progress)
            else:
                lp.ensure_review_card(conn, user_id, task)
            review_token = secrets.token_hex(12)
            conn.execute(
                "INSERT INTO learn_pending (token, user_id, topic_slug, payload_json) VALUES (?,?,?,?)",
                (review_token, user_id, slug, json.dumps(
                    {"task": task, "given": given, "correct": is_correct, "progress": progress},
                    ensure_ascii=False,
                )),
            )
            conn.commit()
            return redirect(url_for("learning.train", slug=slug, review=review_token))

        progress = lp.get_topic_progress(conn, user_id, slug)
        review_token = (request.args.get("review") or "").strip()
        if review_token:
            row = conn.execute(
                "SELECT * FROM learn_pending WHERE token = ? AND user_id = ?", (review_token, user_id)
            ).fetchone()
            if row:
                conn.execute("DELETE FROM learn_pending WHERE token = ?", (review_token,))
                conn.commit()
                review = json.loads(row["payload_json"])
                task = review["task"]
                progress = review["progress"]
            else:
                task = None
        else:
            task = None

        if task is None:
            # Не даём таблице временных заданий расти бесконечно.
            # Порог считаем в Python: datetime('now',...) — SQLite-диалект,
            # адаптер для PostgreSQL такой DELETE не переводит.
            from datetime import timedelta
            cutoff = (datetime.now(UTC) - timedelta(days=1)).replace(tzinfo=None).isoformat()
            conn.execute(
                "DELETE FROM learn_pending WHERE created_at < ?", (cutoff,)
            )
            requested = (request.args.get("level") or "").strip()
            difficulty = int(requested) if requested.isdigit() else progress["level"]
            task = lp.generate_task(
                slug, difficulty, seed=f"{user_id}-{datetime.now().timestamp()}"
            )
            token = secrets.token_hex(12)
            conn.execute(
                "INSERT INTO learn_pending (token, user_id, topic_slug, payload_json) VALUES (?,?,?,?)",
                (token, user_id, slug, json.dumps(task, ensure_ascii=False)),
            )
            conn.commit()
        daily = lp.daily_summary(conn, user_id)
    finally:
        conn.close()
    return render_template(
        "learning/task.html", topic=topic_data, task=task, token=token, review=review,
        progress=progress, daily=daily, active="path",
    )


@bp.route("/daily")
def daily():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        progress = lp.all_progress(conn, user_id)
        plan = lp.get_daily(conn, user_id, progress=progress)
    finally:
        conn.close()
    done = sum(1 for t in plan["tasks"] if t.get("done"))
    return render_template(
        "learning/daily.html", plan=plan, progress=progress, done=done,
        total=len(plan["tasks"]), active="daily",
        just_done=(request.args.get("done") or ""),
    )


@bp.route("/daily/submit", methods=["POST"])
def daily_submit():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    try:
        idx = int(request.form.get("idx") or -1)
    except ValueError:
        idx = -1
    conn = _db()
    try:
        plan = lp.get_daily(conn, user_id)
        tasks = plan.get("tasks", [])
        if 0 <= idx < len(tasks) and not tasks[idx].get("done"):
            task = tasks[idx]
            given = lp.extract_answer(task["kind"], task["spec"], request.form)
            task["given_answer"] = given
            is_correct = lp.check_answer(task, given)
            task["done"] = True
            task["correct"] = is_correct
            progress = lp.record_task_result(conn, user_id, task, is_correct)
            if is_correct:
                _award_path(conn, user_id, progress)
            else:
                lp.ensure_review_card(conn, user_id, task)
            lp.save_daily(conn, user_id, plan["day"], plan)
    finally:
        conn.close()
    return redirect(url_for("learning.daily", done=idx))


@bp.route("/")
def index():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        groups = conn.execute(
            """SELECT g.* FROM learning_groups g JOIN learning_group_members m ON m.group_id = g.id WHERE m.user_id = ?""",
            (user_id,),
        ).fetchall()
        tests = conn.execute(
            """SELECT t.* FROM learning_tests t WHERE t.is_public = 1 OR t.group_id IN
               (SELECT group_id FROM learning_group_members WHERE user_id = ?) ORDER BY t.created_at DESC""",
            (user_id,),
        ).fetchall()
        materials = conn.execute(
            """SELECT m.*, u.first_name AS author_first, u.last_name AS author_last,
                      g.name AS group_name
               FROM learning_materials m
               LEFT JOIN users u ON u.id = m.created_by
               LEFT JOIN learning_groups g ON g.id = m.group_id
               WHERE m.is_public = 1 OR m.group_id IN
               (SELECT group_id FROM learning_group_members WHERE user_id = ?)
               OR m.id IN (SELECT material_id FROM learning_material_access WHERE user_id = ?)
               OR m.created_by = ?
               ORDER BY m.created_at DESC""",
            (user_id, user_id, user_id),
        ).fetchall()
        attempts = conn.execute(
            """SELECT a.*, t.title FROM learning_attempts a JOIN learning_tests t ON t.id = a.test_id
               WHERE a.user_id = ? ORDER BY a.started_at DESC LIMIT 10""",
            (user_id,),
        ).fetchall()
        certified = _certified_row()
        path_progress = lp.all_progress(conn, user_id)
        daily = lp.daily_summary(conn, user_id, path_progress)
    finally:
        conn.close()
    overall = round(sum(p["mastery"] for p in path_progress.values()) / len(path_progress)) if path_progress else 0
    return render_template(
        "learning/index.html",
        groups=groups,
        tests=tests,
        materials=[_material_dict(row) for row in materials],
        attempts=attempts,
        certified=certified,
        daily=daily,
        overall=overall,
        can_publish=_is_teacher(g.get("user")),
    )


@bp.route("/tests")
def tests():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        tests = conn.execute(
            """SELECT t.* FROM learning_tests t WHERE t.is_public = 1 OR t.group_id IN
               (SELECT group_id FROM learning_group_members WHERE user_id = ?) ORDER BY t.created_at DESC""",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    return render_template(
        "learning/tests.html", tests=tests, gen_topics=gtests.TOPICS, gen_groups=gtests.grouped_topics(), levels=gtests.LEVELS
    )


@bp.route("/tests/generated/<slug>")
def generated_topic(slug):
    redir = _require_login()
    if redir:
        return redir
    topic = gtests.TOPIC_BY_SLUG.get(slug)
    if not topic:
        abort(404)
    return render_template(
        "learning/generated_topic.html", topic=topic, levels=gtests.LEVELS
    )


def _gen_test_id(conn, slug, level):
    """Find or create backing row for a generated topic+level test, so
    attempts plug into the existing tests/history/progress machinery."""
    title = f"Автоген: {gtests.TOPIC_BY_SLUG[slug]['title']} — {level}"
    row = conn.execute(
        "SELECT id FROM learning_tests WHERE title = ?", (title,)
    ).fetchone()
    if row:
        return row[0]
    cur = conn.execute(
        "INSERT INTO learning_tests (title, description, pass_score, is_public, test_type, gen_count) VALUES (?,?,?,?,?,?)",
        (title, f"Автоматически сгенерированный тест: {slug} / {level}", 60, 1, "generated", 8),
    )
    conn.commit()
    return cur.lastrowid


@bp.route("/tests/generated/<slug>/<level>", methods=["GET", "POST"])
def generated_take(slug, level):
    redir = _require_login()
    if redir:
        return redir
    if slug not in gtests.TOPIC_BY_SLUG or level not in gtests.LEVELS:
        abort(404)
    user_id = _user_id()
    conn = _db()
    try:
        test_id = _gen_test_id(conn, slug, level)
        sess_key = f"genauto_{slug}_{level}"
        if request.method == "POST":
            qs = session.get(sess_key) or gtests.generate(slug, level, count=8)
            score = 0
            answers = []
            for q in qs:
                ans = request.form.get("q_" + str(q.get("idx", qs.index(q))), "").strip()
                correct = ans == q["answer"]
                pts = q["points"] if correct else 0
                score += pts
                answers.append((ans, 1 if correct else 0, pts, q["text"], q["answer"]))
            now = datetime.now(UTC).isoformat()
            cur = conn.execute(
                "INSERT INTO learning_attempts (test_id, user_id, score, max_score, passed, started_at, finished_at) VALUES (?,?,?,?,?,?,?)",
                (test_id, user_id, score, len(qs), 1 if qs and score * 100 >= 60 * len(qs) / 100.0 else 0, now, now),
            )
            attempt_id = cur.lastrowid
            for ans, ok, pts, qtext, correct in answers:
                conn.execute(
                    "INSERT INTO learning_attempt_answers (attempt_id, question_id, answer, is_correct, points, question_text, correct_answer) VALUES (?,?,?,?,?,?,?)",
                    (attempt_id, None, ans, ok, pts, qtext, correct),
                )
            conn.commit()
            session.pop(sess_key, None)
            return redirect(url_for("learning.test_result", test_id=test_id, attempt_id=attempt_id))
        qs = gtests.generate(slug, level, count=8)
        for i, q in enumerate(qs):
            q["idx"] = i
        session[sess_key] = qs
        test = {"title": f"{gtests.TOPIC_BY_SLUG[slug]['title']} — {level}", "description": gtests.TOPIC_BY_SLUG[slug]["desc"]}
        return render_template(
            "learning/generated_take.html",
            topic=gtests.TOPIC_BY_SLUG[slug], level=level, questions=qs, test=test,
        )
    finally:
        conn.close()


@bp.route("/test/<int:test_id>", methods=["GET", "POST"])
def take_test(test_id):
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        test = conn.execute("SELECT * FROM learning_tests WHERE id = ?", (test_id,)).fetchone()
        if not test:
            flash("Test not found", "error")
            return redirect(url_for("learning.tests"))
        access = _can_access(conn, test, g.get("user"))
        if not access:
            flash("Access denied", "error")
            return redirect(url_for("learning.tests"))
        is_gen = (test["test_type"] or "static") == "generated"
        sess_key = f"gen_questions_{test_id}"
        if is_gen:
            if request.method == "GET":
                difficulty = _user_difficulty(conn, user_id)
                session[f"difficulty_{test_id}"] = difficulty
                qs = _gen_questions(test, difficulty)
                session[sess_key] = qs
            else:
                difficulty = session.get(f"difficulty_{test_id}", _user_difficulty(conn, user_id))
                qs = session.get(sess_key) or _gen_questions(test, difficulty)
            questions = qs
        else:
            questions = conn.execute(
                "SELECT * FROM learning_questions WHERE test_id = ? ORDER BY id", (test_id,)
            ).fetchall()

        if request.method == "POST":
            score = 0
            max_score = 0
            answers = []
            if is_gen:
                qs = session.get(sess_key) or questions
                for q in qs:
                    ans = request.form.get("q_{}".format(q["idx"]), "").strip()
                    correct = (ans == q["answer"])
                    pts = q["points"] if correct else 0
                    used = int(request.form.get("hints_{}".format(q["idx"]), "0") or 0)
                    if correct and used > 0:
                        penalty = round(pts * (0.25 * used))
                        pts = max(0, pts - penalty)
                    score += pts
                    max_score += q["points"]
                    answers.append((None, ans, 1 if correct else 0, pts, q["text"], used, q["answer"]))
            else:
                for q in questions:
                    ans = request.form.get("q_{}".format(q["id"]), "").strip()
                    correct = (ans == (q["correct_answer"] or "").strip())
                    pts = q["points"] if correct else 0
                    used = int(request.form.get("hints_{}".format(q["id"]), "0") or 0)
                    if correct and used > 0:
                        penalty = round(pts * (0.25 * used))
                        pts = max(0, pts - penalty)
                    score += pts
                    max_score += q["points"]
                    answers.append((q["id"], ans, 1 if correct else 0, pts, q["text"], used, q["correct_answer"] or ""))
            now = datetime.now(UTC).isoformat()
            cur = conn.execute(
                "INSERT INTO learning_attempts (test_id, user_id, score, max_score, passed, started_at, finished_at) VALUES (?,?,?,?,?,?,?)",
                (test_id, user_id, score, max_score, 1 if max_score and score * 100 >= test["pass_score"] * max_score / 100.0 else 0, now, now),
            )
            attempt_id = cur.lastrowid
            for qid, ans, ok, pts, qtext, used, correct in answers:
                conn.execute(
                    "INSERT INTO learning_attempt_answers (attempt_id, question_id, answer, is_correct, points, question_text, used_hints, correct_answer) VALUES (?,?,?,?,?,?,?,?)",
                    (attempt_id, qid, ans, ok, pts, qtext, used, correct),
                )
            conn.commit()
            passed = bool(max_score and score * 100 >= test["pass_score"] * max_score / 100.0)
            if passed:
                try:
                    from app.services.achievements import award
                    award(user_id, "first_pass")
                    if score == max_score:
                        award(user_id, "perfect_score")
                    if not any(u > 0 for (_, _, _, _, _, u, _) in answers):
                        award(user_id, "no_hints")
                    diff = session.get(f"difficulty_{test_id}", "easy")
                    if diff == "hard":
                        award(user_id, "hard_solver")
                    _title = (test["title"] or "").lower()
                    if any(w in _title for w in ("матриц", "линейн", "matrix")):
                        award(user_id, "matrix_master")
                    if any(w in _title for w in ("производн", "интеграл", "анализ", "calculus", "deriv")):
                        award(user_id, "calculus_wiz")
                    if any(w in _title for w in ("геометр", "вектор", "geometry", "vector")):
                        award(user_id, "geometry_pro")
                    if any(w in _title for w in ("вероятност", "probability")):
                        award(user_id, "probability_ace")
                    if any(w in _title for w in ("численн", "numerical")):
                        award(user_id, "numerical_ninja")
                    # master counts
                    try:
                        cnt = conn.execute("SELECT COUNT(*) FROM learning_attempts WHERE user_id = ? AND passed = 1", (user_id,)).fetchone()[0]
                        if cnt >= 5:
                            award(user_id, "test_master_5")
                        if cnt >= 10:
                            award(user_id, "test_master_10")
                    except Exception:
                        pass
                except Exception:
                    pass
            # clear session questions
            session.pop(sess_key, None)
            return redirect(url_for("learning.test_result", test_id=test_id, attempt_id=attempt_id))
    finally:
        conn.close()
    return render_template("learning/take_test.html", test=test, questions=questions, is_gen=is_gen)


@bp.route("/test/<int:test_id>/result/<int:attempt_id>")
def test_result(test_id, attempt_id):
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        attempt = conn.execute(
            "SELECT a.*, t.title, t.pass_score FROM learning_attempts a JOIN learning_tests t ON t.id = a.test_id WHERE a.id = ? AND a.user_id = ?",
            (attempt_id, user_id),
        ).fetchone()
        if not attempt:
            flash("Result not found", "error")
            return redirect(url_for("learning.tests"))
        answers = conn.execute(
            """SELECT aa.* FROM learning_attempt_answers aa WHERE aa.attempt_id = ?""",
            (attempt_id,),
        ).fetchall()
    finally:
        conn.close()
    return render_template("learning/test_result.html", attempt=attempt, answers=answers)


@bp.route("/history")
def history():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        attempts = conn.execute(
            """SELECT a.*, t.title FROM learning_attempts a JOIN learning_tests t ON t.id = a.test_id
               WHERE a.user_id = ? ORDER BY a.started_at DESC""",
            (user_id,),
        ).fetchall()
        tasks = lp.recent_tasks(conn, user_id, 30)
    finally:
        conn.close()
    return render_template("learning/history.html", attempts=attempts, tasks=tasks)


@bp.route("/progress")
def progress():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        stats = conn.execute(
            """SELECT t.id, t.title, COUNT(a.id) AS attempts, COALESCE(MAX(a.score),0) AS best_score,
                      COALESCE(MAX(a.max_score),0) AS max_score, SUM(a.passed) AS passed_count
               FROM learning_tests t
               LEFT JOIN learning_attempts a ON a.test_id = t.id AND a.user_id = ?
               WHERE t.is_public = 1 OR t.group_id IN (SELECT group_id FROM learning_group_members WHERE user_id = ?)
               GROUP BY t.id ORDER BY t.title""",
            (user_id, user_id),
        ).fetchall()
        certified = _certified_row()
        path_progress = lp.all_progress(conn, user_id)
        solved_tasks = conn.execute(
            "SELECT COUNT(*) FROM learn_task_log WHERE user_id = ? AND is_correct = 1", (user_id,)
        ).fetchone()[0]
    finally:
        conn.close()
    topics = [
        {"title": topic["title"], "mastery": path_progress[topic["slug"]]["mastery"],
         "level": path_progress[topic["slug"]]["level_label"],
         "solved": path_progress[topic["slug"]]["solved"],
         "attempts": path_progress[topic["slug"]]["attempts"]}
        for topic in lp.TOPICS
    ]
    overall = round(sum(t["mastery"] for t in topics) / len(topics)) if topics else 0
    return render_template(
        "learning/progress.html", stats=stats, certified=certified, topics=topics,
        overall=overall, solved_tasks=solved_tasks or 0,
    )


@bp.route("/materials")
def materials():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    query = (request.args.get("q") or "").strip()
    mine = request.args.get("mine") == "1" and _is_teacher(g.get("user"))
    where = """(m.is_public = 1
               OR m.group_id IN (SELECT group_id FROM learning_group_members WHERE user_id = ?)
               OR m.id IN (SELECT material_id FROM learning_material_access WHERE user_id = ?)
               OR m.created_by = ?)"""
    params = [user_id, user_id, user_id]
    if mine:
        where += " AND m.created_by = ?"
        params.append(user_id)
    if query:
        where += " AND (m.title LIKE ? OR m.content LIKE ?)"
        params.extend([f"%{query}%", f"%{query}%"])
    conn = _db()
    try:
        rows = conn.execute(
            f"""SELECT m.*, u.first_name AS author_first, u.last_name AS author_last,
                       u.role AS author_role, g.name AS group_name
                FROM learning_materials m
                LEFT JOIN users u ON u.id = m.created_by
                LEFT JOIN learning_groups g ON g.id = m.group_id
                WHERE {where}
                ORDER BY m.created_at DESC""",
            params,
        ).fetchall()
    finally:
        conn.close()
    mats = [_material_dict(row) for row in rows]
    return render_template(
        "learning/materials_list.html",
        materials=mats,
        query=query,
        mine=mine,
        can_publish=_is_teacher(g.get("user")),
        active="materials",
    )


@bp.route("/material/<int:mid>")
def material(mid):
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        row = conn.execute(
            """SELECT m.*, u.first_name AS author_first, u.last_name AS author_last,
                      u.role AS author_role, g.name AS group_name
               FROM learning_materials m
               LEFT JOIN users u ON u.id = m.created_by
               LEFT JOIN learning_groups g ON g.id = m.group_id
               WHERE m.id = ?""",
            (mid,),
        ).fetchone()
        if not row:
            flash("Material not found", "error")
            return redirect(url_for("learning.materials"))
        access = _can_access(conn, row, g.get("user")) or conn.execute(
            "SELECT 1 FROM learning_material_access WHERE material_id = ? AND user_id = ?", (mid, user_id)
        ).fetchone()
        if not access:
            flash("Access denied", "error")
            return redirect(url_for("learning.materials"))
        try:
            from app.services.achievements import award
            award(user_id, "first_material")
        except Exception:
            pass
        comments = conn.execute(
            """SELECT c.*, u.first_name, u.last_name FROM learning_comments c
               JOIN users u ON u.id = c.user_id WHERE c.material_id = ? ORDER BY c.created_at DESC""",
            (mid,),
        ).fetchall()
        can_manage = _can_manage_material(conn, g.get("user"), row)
    finally:
        conn.close()
    return render_template(
        "learning/material.html",
        material=_material_dict(row),
        comments=comments,
        can_manage=can_manage,
        active="materials",
    )


@bp.route("/studio")
def studio():
    """Teacher workspace for publishing new learning materials."""
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.get("user")):
        flash("Доступ только для преподавателей", "error")
        return redirect(url_for("learning.materials"))
    conn = _db()
    try:
        groups = conn.execute("SELECT * FROM learning_groups ORDER BY name").fetchall()
        own = conn.execute(
            "SELECT m.*, g.name AS group_name FROM learning_materials m "
            "LEFT JOIN learning_groups g ON g.id = m.group_id "
            "WHERE m.created_by = ? ORDER BY m.created_at DESC",
            (_user_id(),),
        ).fetchall()
    finally:
        conn.close()
    return render_template(
        "learning/studio.html",
        material=None,
        attachments=[],
        groups=groups,
        own_materials=[_material_dict(r) for r in own],
        active="studio",
    )


@bp.route("/studio/create", methods=["POST"])
def studio_create():
    redir = _require_login()
    if redir:
        return redir
    if not _is_teacher(g.get("user")):
        flash("Доступ только для преподавателей", "error")
        return redirect(url_for("learning.materials"))
    data, error = _store_material_form()
    if error:
        flash(error, "error")
        return redirect(url_for("learning.studio"))
    conn = _db()
    try:
        cur = conn.execute(
            "INSERT INTO learning_materials "
            "(title, content, group_id, is_public, created_by, link_url, cover_path, attachments_json) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (
                data["title"], data["content"], data["group_id"], data["is_public"],
                _user_id(), data["link_url"], data["cover_path"],
                json.dumps(data["attachments"], ensure_ascii=False),
            ),
        )
        mid = cur.lastrowid
        conn.commit()
    except Exception:
        conn.rollback()
        _discard_new_files(data.get("new_paths") or [])
        raise
    finally:
        conn.close()
    _cleanup_replaced_files(data)
    try:
        from app.services.audit import log
        log(_user_id(), "create_material", data["title"])
    except Exception:
        pass
    flash("Материал опубликован", "success")
    return redirect(url_for("learning.material", mid=mid))


@bp.route("/studio/<int:mid>/edit", methods=["GET", "POST"])
def studio_edit(mid):
    redir = _require_login()
    if redir:
        return redir
    conn = _db()
    try:
        row = conn.execute("SELECT * FROM learning_materials WHERE id = ?", (mid,)).fetchone()
        if not row:
            flash("Material not found", "error")
            return redirect(url_for("learning.materials"))
        if not _can_manage_material(conn, g.get("user"), row):
            flash("Доступ только для автора материала", "error")
            return redirect(url_for("learning.material", mid=mid))
        if request.method == "POST":
            existing = _material_dict(row)
            data, error = _store_material_form(existing)
            if error:
                flash(error, "error")
                return redirect(url_for("learning.studio_edit", mid=mid))
            conn.execute(
                "UPDATE learning_materials SET title = ?, content = ?, group_id = ?, is_public = ?, "
                "link_url = ?, cover_path = ?, attachments_json = ? WHERE id = ?",
                (
                    data["title"], data["content"], data["group_id"], data["is_public"],
                    data["link_url"], data["cover_path"],
                    json.dumps(data["attachments"], ensure_ascii=False), mid,
                ),
            )
            conn.commit()
            _cleanup_replaced_files(data)
            try:
                from app.services.audit import log
                log(_user_id(), "edit_material", str(mid))
            except Exception:
                pass
            flash("Материал обновлён", "success")
            return redirect(url_for("learning.material", mid=mid))
        groups = conn.execute("SELECT * FROM learning_groups ORDER BY name").fetchall()
        material = _material_dict(row)
        attachments = material["attachments"]
    finally:
        conn.close()
    return render_template(
        "learning/studio.html",
        material=material,
        attachments=attachments,
        groups=groups,
        own_materials=[],
        active="studio",
    )


@bp.route("/studio/<int:mid>/delete", methods=["POST"])
def studio_delete(mid):
    redir = _require_login()
    if redir:
        return redir
    conn = _db()
    try:
        row = conn.execute("SELECT * FROM learning_materials WHERE id = ?", (mid,)).fetchone()
        if not row:
            flash("Material not found", "error")
            return redirect(url_for("learning.materials"))
        if not _can_manage_material(conn, g.get("user"), row):
            flash("Доступ только для автора материала", "error")
            return redirect(url_for("learning.material", mid=mid))
        material = _material_dict(row)
        for item in material["attachments"]:
            delete_material_upload(item.get("path"))
        if material.get("cover_path"):
            delete_material_upload(material["cover_path"])
        conn.execute("DELETE FROM learning_material_access WHERE material_id = ?", (mid,))
        conn.execute("DELETE FROM learning_comments WHERE material_id = ?", (mid,))
        conn.execute("DELETE FROM learning_materials WHERE id = ?", (mid,))
        conn.commit()
    finally:
        conn.close()
    flash("Материал удалён", "success")
    return redirect(url_for("learning.materials"))


@bp.route("/certificate")
def certificate():
    redir = _require_login()
    if redir:
        return redir
    user_id = _user_id()
    conn = _db()
    try:
        row = _certified_row()
        progress = lp.all_progress(conn, user_id)
        tests_passed = conn.execute(
            "SELECT COUNT(DISTINCT test_id) FROM learning_attempts WHERE user_id = ? AND passed = 1",
            (user_id,),
        ).fetchone()[0]
    finally:
        conn.close()
    overall = round(sum(p["mastery"] for p in progress.values()) / len(progress)) if progress else 0
    strong = sum(1 for p in progress.values() if p["mastery"] >= 70)
    topics = [
        {"title": topic["title"], "mastery": progress[topic["slug"]]["mastery"],
         "level": progress[topic["slug"]]["level_label"]}
        for topic in lp.TOPICS
    ]
    return render_template(
        "learning/certificate.html", certified=row, path_overall=overall,
        topics_strong=strong, topics_total=len(progress), tests_passed=tests_passed or 0,
        topics=topics,
    )


@bp.route("/material/<int:mid>/comment", methods=["POST"])
def add_comment(mid):
    redir = _require_login()
    if redir:
        return redir
    text = (request.form.get("text") or "").strip()
    try:
        from app.schemas import CommentSchema
        CommentSchema(text=text)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("learning.material", mid=mid))
    if not text:
        flash("Comment required", "error")
        return redirect(url_for("learning.material", mid=mid))
    conn = _db()
    try:
        conn.execute("INSERT INTO learning_comments (material_id, user_id, text) VALUES (?,?,?)",
                    (mid, _user_id(), text))
        conn.commit()
        try:
            from app.services.achievements import award
            award(_user_id(), "commenter")
        except Exception:
            pass
    finally:
        conn.close()
    return redirect(url_for("learning.material", mid=mid))

@bp.route("/admin")
def admin_index():
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        groups = conn.execute("SELECT * FROM learning_groups ORDER BY name").fetchall()
        tests = conn.execute("SELECT t.*, g.name AS group_name FROM learning_tests t LEFT JOIN learning_groups g ON g.id = t.group_id ORDER BY t.created_at DESC").fetchall()
        materials = conn.execute("SELECT m.*, g.name AS group_name FROM learning_materials m LEFT JOIN learning_groups g ON g.id = m.group_id ORDER BY m.created_at DESC").fetchall()
        users = conn.execute("SELECT id, first_name, last_name, role, certified_at FROM users ORDER BY last_name, first_name").fetchall()
        group_members = {}
        for grp in groups:
            members = conn.execute(
                """SELECT u.id, u.first_name, u.last_name FROM users u
                   JOIN learning_group_members m ON m.user_id = u.id WHERE m.group_id = ?""",
                (grp["id"],),
            ).fetchall()
            group_members[grp["id"]] = members
    finally:
        conn.close()
    return render_template("learning/admin.html", groups=groups, tests=tests, materials=materials, users=users, group_members=group_members)


@bp.route("/admin/group/create", methods=["POST"])
def admin_create_group():
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    name = (request.form.get("name") or "").strip()
    desc = (request.form.get("description") or "").strip()
    try:
        from app.schemas import GroupSchema
        GroupSchema(name=name, description=desc)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("learning.admin_index"))
    if not name:
        flash("Group name required", "error")
        return redirect(url_for("learning.admin_index"))
    conn = _db()
    try:
        conn.execute("INSERT INTO learning_groups (name, description, created_by) VALUES (?,?,?)",
                    (name, desc, _user_id()))
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "create_group", name)
    except Exception:
        pass
    flash("Group created", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/group/<int:gid>/member/add", methods=["POST"])
def admin_add_member(gid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    uid = request.form.get("user_id")
    if not uid:
        flash("User required", "error")
        return redirect(url_for("learning.admin_index"))
    conn = _db()
    try:
        conn.execute("INSERT OR IGNORE INTO learning_group_members (group_id, user_id) VALUES (?,?)", (gid, int(uid)))
        conn.commit()
    finally:
        conn.close()
    flash("Member added", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/test/create", methods=["POST"])
def admin_create_test():
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    title = (request.form.get("title") or "").strip()
    desc = (request.form.get("description") or "").strip()
    pass_score = int(request.form.get("pass_score") or 60)
    group_id = request.form.get("group_id") or None
    is_public = 1 if request.form.get("is_public") else 0
    test_type = request.form.get("test_type") or "static"
    gen_count = int(request.form.get("gen_count") or 5)
    gen_min = int(request.form.get("gen_min") or 1)
    gen_max = int(request.form.get("gen_max") or 20)
    gen_ops = (request.form.get("gen_ops") or "+,-").strip()
    try:
        from app.schemas import TestSchema
        TestSchema(title=title, description=desc, pass_score=pass_score, gen_count=gen_count, gen_min=gen_min, gen_max=gen_max)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("learning.admin_index"))
    if not title:
        flash("Title required", "error")
        return redirect(url_for("learning.admin_index"))
    conn = _db()
    try:
        cur = conn.execute(
            "INSERT INTO learning_tests (title, description, pass_score, group_id, is_public, created_by, test_type, gen_count, gen_min, gen_max, gen_ops) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (title, desc, pass_score, int(group_id) if group_id else None, is_public, _user_id(), test_type, gen_count, gen_min, gen_max, gen_ops),
        )
        test_id = cur.lastrowid
        texts = request.form.getlist("q_text")
        opts = request.form.getlist("q_options")
        corrs = request.form.getlist("q_correct")
        pts = request.form.getlist("q_points")
        hints = request.form.getlist("q_hints")
        for i, t in enumerate(texts):
            t = (t or "").strip()
            if not t:
                continue
            options = (opts[i] if i < len(opts) else "").strip()
            correct = (corrs[i] if i < len(corrs) else "").strip()
            point = int(pts[i]) if i < len(pts) and (pts[i] or "").strip().isdigit() else 1
            hint_raw = (hints[i] if i < len(hints) else "").strip()
            hint_json = None
            if hint_raw:
                hint_json = json.dumps([h.strip() for h in hint_raw.split("|") if h.strip()])
            conn.execute(
                "INSERT INTO learning_questions (test_id, text, qtype, options_json, correct_answer, points, hints_json) VALUES (?,?,?,?,?,?,?)",
                (test_id, t, "single", options, correct, point, hint_json),
            )
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "create_test", title)
    except Exception:
        pass
    flash("Test created", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/material/create", methods=["POST"])
def admin_create_material():
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    title = (request.form.get("title") or "").strip()
    content = (request.form.get("content") or "").strip()
    group_id = request.form.get("group_id") or None
    is_public = 1 if request.form.get("is_public") else 0
    link_url = (request.form.get("link_url") or "").strip() or None
    try:
        from app.schemas import MaterialSchema
        MaterialSchema(title=title, content=content)
    except Exception as e:
        msg = e.errors()[0].get("msg") if hasattr(e, "errors") else str(e)
        flash(msg, "error")
        return redirect(url_for("learning.admin_materials"))
    if not title or not content:
        flash("Title and content required", "error")
        return redirect(url_for("learning.admin_materials"))
    cover_path = None
    attachments = []
    try:
        if request.files.get("cover") and request.files.get("cover").filename:
            cover_path = save_material_cover(request.files.get("cover"))
        attachments = save_material_uploads(_material_files_from_form())
    except UploadError as error:
        if cover_path:
            delete_material_upload(cover_path)
        flash(_upload_error_message(error), "error")
        return redirect(url_for("learning.admin_materials"))
    file_path = attachments[0]["path"] if attachments else None
    conn = _db()
    try:
        conn.execute(
            "INSERT INTO learning_materials "
            "(title, content, group_id, is_public, created_by, link_url, file_path, cover_path, attachments_json) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (title, content, int(group_id) if group_id else None, is_public, _user_id(), link_url,
             file_path, cover_path, json.dumps(attachments, ensure_ascii=False)),
        )
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "create_material", title)
    except Exception:
        pass
    flash("Material created", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/certify/<int:uid>", methods=["POST"])
def admin_certify(uid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    action = request.form.get("action", "certify")
    conn = _db()
    try:
        if action == "revoke":
            conn.execute("UPDATE users SET certified_at = NULL, certified_by = NULL WHERE id = ?", (uid,))
        else:
            conn.execute("UPDATE users SET certified_at = ?, certified_by = ? WHERE id = ?",
                        (datetime.now(UTC).isoformat(), _user_id(), uid))
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "certify", str(uid))
    except Exception:
        pass
    flash("Certification updated", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/history/clear/<int:uid>", methods=["POST"])
def admin_clear_history(uid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        attempt_ids = [r["id"] for r in conn.execute("SELECT id FROM learning_attempts WHERE user_id = ?", (uid,)).fetchall()]
        for aid in attempt_ids:
            conn.execute("DELETE FROM learning_attempt_answers WHERE attempt_id = ?", (aid,))
        conn.execute("DELETE FROM learning_attempts WHERE user_id = ?", (uid,))
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "clear_history", str(uid))
    except Exception:
        pass
    flash("History cleared", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/material/<int:mid>/access", methods=["POST"])
def admin_grant_material(mid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    uid = request.form.get("user_id")
    if not uid:
        flash("User required", "error")
        return redirect(url_for("learning.admin_index"))
    conn = _db()
    try:
        conn.execute("INSERT OR IGNORE INTO learning_material_access (material_id, user_id) VALUES (?,?)", (mid, int(uid)))
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "grant_material", str(mid))
    except Exception:
        pass
    flash("Access granted", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/group/<int:gid>/edit", methods=["GET", "POST"])
@bp.route("/admin/group/<int:gid>/update", methods=["POST"])
def admin_edit_group(gid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        group = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (gid,)).fetchone()
        if not group:
            flash("Group not found", "error")
            return redirect(url_for("learning.admin_index"))
        if request.method == "POST":
            name = (request.form.get("name") or "").strip()
            desc = (request.form.get("description") or "").strip()
            if not name:
                flash("Group name required", "error")
                return redirect(url_for("learning.admin_index"))
            conn.execute("UPDATE learning_groups SET name = ?, description = ? WHERE id = ?", (name, desc, gid))
            conn.commit()
            try:
                from app.services.audit import log
                log(_user_id(), "edit_group", str(gid))
            except Exception:
                pass
            flash("Group updated", "success")
            return redirect(url_for("learning.admin_index"))
    finally:
        conn.close()
    return render_template("learning/group_edit.html", group=group)


@bp.route("/admin/group/<int:gid>/delete", methods=["POST"])
@bp.route("/admin/group/<int:gid>/remove", methods=["POST"])
def admin_delete_group(gid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        conn.execute("DELETE FROM learning_group_members WHERE group_id = ?", (gid,))
        conn.execute("UPDATE learning_tests SET group_id = NULL WHERE group_id = ?", (gid,))
        conn.execute("UPDATE learning_materials SET group_id = NULL WHERE group_id = ?", (gid,))
        conn.execute("DELETE FROM learning_groups WHERE id = ?", (gid,))
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "delete_group", str(gid))
    except Exception:
        pass
    flash("Group deleted", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/group/<int:gid>/member/remove", methods=["POST"])
@bp.route("/admin/group/<int:gid>/member/<int:uid>/remove", methods=["POST"])
@bp.route("/admin/group/<int:gid>/member/<int:uid>/delete", methods=["POST"])
def admin_remove_member(gid, uid=None):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    if uid is None:
        uid = request.form.get("user_id")
    if not uid:
        flash("User required", "error")
        return redirect(url_for("learning.admin_index"))
    conn = _db()
    try:
        conn.execute("DELETE FROM learning_group_members WHERE group_id = ? AND user_id = ?", (gid, int(uid)))
        conn.commit()
    finally:
        conn.close()
    try:
        from app.services.audit import log
        log(_user_id(), "remove_member", f"{gid}:{uid}")
    except Exception:
        pass
    flash("Member removed", "success")
    return redirect(url_for("learning.admin_index"))


@bp.route("/admin/groups")
def admin_groups():
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        groups = conn.execute("SELECT * FROM learning_groups ORDER BY name").fetchall()
        users = conn.execute("SELECT id, first_name, last_name, role, certified_at FROM users ORDER BY last_name, first_name").fetchall()
        group_members = {}
        for grp in groups:
            members = conn.execute(
                """SELECT u.id, u.first_name, u.last_name FROM users u
                   JOIN learning_group_members m ON m.user_id = u.id WHERE m.group_id = ?""",
                (grp["id"],),
            ).fetchall()
            group_members[grp["id"]] = members
    finally:
        conn.close()
    return render_template("learning/groups.html", groups=groups, users=users, group_members=group_members)


@bp.route("/admin/group/<int:gid>")
def admin_group_detail(gid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        group = conn.execute("SELECT * FROM learning_groups WHERE id = ?", (gid,)).fetchone()
        if not group:
            flash("Group not found", "error")
            return redirect(url_for("learning.admin_groups"))
        members = conn.execute(
            """SELECT u.id, u.first_name, u.last_name, u.role FROM users u
               JOIN learning_group_members m ON m.user_id = u.id WHERE m.group_id = ?""",
            (gid,),
        ).fetchall()
        tests = conn.execute("SELECT * FROM learning_tests WHERE group_id = ? ORDER BY title", (gid,)).fetchall()
        materials = conn.execute("SELECT * FROM learning_materials WHERE group_id = ? ORDER BY title", (gid,)).fetchall()
        all_tests = conn.execute("SELECT id, title FROM learning_tests WHERE group_id IS NULL OR group_id != ? ORDER BY title", (gid,)).fetchall()
        all_materials = conn.execute("SELECT id, title FROM learning_materials WHERE group_id IS NULL OR group_id != ? ORDER BY title", (gid,)).fetchall()
        users = conn.execute("SELECT id, first_name, last_name, role FROM users ORDER BY last_name, first_name").fetchall()
    finally:
        conn.close()
    return render_template("learning/group_detail.html", group=group, members=members, tests=tests,
                           materials=materials, all_tests=all_tests, all_materials=all_materials, users=users)


@bp.route("/admin/group/<int:gid>/test/attach", methods=["POST"])
def admin_group_attach_test(gid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    tid = request.form.get("test_id")
    if tid:
        conn = _db()
        try:
            conn.execute("UPDATE learning_tests SET group_id = ?, is_public = 0 WHERE id = ?", (gid, int(tid)))
            conn.commit()
        finally:
            conn.close()
    flash("Test attached", "success")
    return redirect(url_for("learning.admin_group_detail", gid=gid))


@bp.route("/admin/group/<int:gid>/test/<int:tid>/detach", methods=["POST"])
def admin_group_detach_test(gid, tid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        conn.execute("UPDATE learning_tests SET group_id = NULL WHERE id = ? AND group_id = ?", (tid, gid))
        conn.commit()
    finally:
        conn.close()
    flash("Test detached", "success")
    return redirect(url_for("learning.admin_group_detail", gid=gid))


@bp.route("/admin/group/<int:gid>/material/attach", methods=["POST"])
def admin_group_attach_material(gid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    mid = request.form.get("material_id")
    if mid:
        conn = _db()
        try:
            conn.execute("UPDATE learning_materials SET group_id = ?, is_public = 0 WHERE id = ?", (gid, int(mid)))
            conn.commit()
        finally:
            conn.close()
    flash("Material attached", "success")
    return redirect(url_for("learning.admin_group_detail", gid=gid))


@bp.route("/admin/group/<int:gid>/material/<int:mid>/detach", methods=["POST"])
def admin_group_detach_material(gid, mid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        conn.execute("UPDATE learning_materials SET group_id = NULL WHERE id = ? AND group_id = ?", (mid, gid))
        conn.commit()
    finally:
        conn.close()
    flash("Material detached", "success")
    return redirect(url_for("learning.admin_group_detail", gid=gid))


@bp.route("/admin/materials")
def admin_materials():
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        materials = conn.execute("SELECT m.*, g.name AS group_name FROM learning_materials m LEFT JOIN learning_groups g ON g.id = m.group_id ORDER BY m.created_at DESC").fetchall()
        groups = conn.execute("SELECT * FROM learning_groups ORDER BY name").fetchall()
        users = conn.execute("SELECT id, first_name, last_name, role FROM users ORDER BY last_name, first_name").fetchall()
    finally:
        conn.close()
    return render_template("learning/materials.html", materials=materials, groups=groups, users=users)


@bp.route("/admin/material/<int:mid>/edit", methods=["GET", "POST"])
def admin_edit_material(mid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        material = conn.execute("SELECT * FROM learning_materials WHERE id = ?", (mid,)).fetchone()
        if not material:
            flash("Material not found", "error")
            return redirect(url_for("learning.admin_materials"))
        groups = conn.execute("SELECT * FROM learning_groups ORDER BY name").fetchall()
        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            content = (request.form.get("content") or "").strip()
            group_id = request.form.get("group_id") or None
            is_public = 1 if request.form.get("is_public") else 0
            link_url = (request.form.get("link_url") or "").strip() or None
            remove_file = request.form.get("remove_file")
            # Validate before touching files: the old code deleted the current
            # attachment and only then rejected the form, losing the file.
            if not title or not content:
                flash("Title and content required", "error")
                return redirect(url_for("learning.admin_materials"))
            material_dict = _material_dict(material)
            attachments = list(material_dict["attachments"])
            file_path = material["file_path"]
            cleanup = []
            f = request.files.get("file")
            try:
                uploaded = save_material_upload(f)
            except UploadError as error:
                flash(_upload_error_message(error), "error")
                return redirect(url_for("learning.admin_edit_material", mid=mid))
            if uploaded:
                attachments.append({
                    "name": os.path.basename((f.filename or "").replace(os.sep, "/")),
                    "path": uploaded,
                })
                if not file_path:
                    file_path = uploaded
            if remove_file and file_path:
                cleanup.append(file_path)
                attachments = [a for a in attachments if a.get("path") != file_path]
                file_path = uploaded if uploaded else None
            conn.execute(
                "UPDATE learning_materials SET title = ?, content = ?, group_id = ?, is_public = ?, "
                "link_url = ?, file_path = ?, attachments_json = ? WHERE id = ?",
                (title, content, int(group_id) if group_id else None, is_public, link_url, file_path,
                 json.dumps(attachments, ensure_ascii=False), mid),
            )
            conn.commit()
            for path in cleanup:
                delete_material_upload(path)
            try:
                from app.services.audit import log
                log(_user_id(), "edit_material", str(mid))
            except Exception:
                pass
            flash("Material updated", "success")
            return redirect(url_for("learning.admin_materials"))
    finally:
        conn.close()
    return render_template("learning/material_edit.html", material=material, groups=groups)


@bp.route("/admin/material/<int:mid>/delete", methods=["POST"])
def admin_delete_material(mid):
    redir = _require_login()
    if redir:
        return redir
    if not _is_admin(g.user):
        flash("Access denied", "error")
        return redirect(url_for("learning.index"))
    conn = _db()
    try:
        row = conn.execute("SELECT * FROM learning_materials WHERE id = ?", (mid,)).fetchone()
        doomed = []
        if row:
            doomed = [a.get("path") for a in _material_dict(row)["attachments"]]
            doomed.append(row["cover_path"])
        conn.execute("DELETE FROM learning_material_access WHERE material_id = ?", (mid,))
        conn.execute("DELETE FROM learning_comments WHERE material_id = ?", (mid,))
        conn.execute("DELETE FROM learning_materials WHERE id = ?", (mid,))
        conn.commit()
    finally:
        conn.close()
    # Without this the rows disappeared but their files stayed in static/.
    _discard_new_files(doomed)
    try:
        from app.services.audit import log
        log(_user_id(), "delete_material", str(mid))
    except Exception:
        pass
    flash("Material deleted", "success")
    return redirect(url_for("learning.admin_materials"))
