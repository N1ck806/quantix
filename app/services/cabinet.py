"""Personal cabinet analytics.

The cabinet is the one place where a learner should see the whole picture:
how they are doing, what changed, what to open next, and what they have
already unlocked.  This module keeps that aggregation out of the route and
out of the template: it reads the learning tables once, normalises the
timestamps and returns plain dictionaries that Jinja can render.
"""

from __future__ import annotations

import re
from collections import Counter, OrderedDict
from datetime import date, datetime, timedelta

from flask import url_for

from app.db import connect as db_connect
from app.services.account import parse_db_datetime
from app.services.learning_path import TOPICS, TOPIC_MAP, all_progress

_ACHIEVEMENT_DEFS_CACHE = None


def _achievement_definitions(conn):
    """Cache the static achievement catalogue in memory (it never changes)."""
    global _ACHIEVEMENT_DEFS_CACHE
    if _ACHIEVEMENT_DEFS_CACHE is None:
        try:
            _ACHIEVEMENT_DEFS_CACHE = [
                dict(r) for r in conn.execute(
                    "SELECT code, title, description FROM achievements ORDER BY code"
                ).fetchall()
            ]
        except Exception:
            _ACHIEVEMENT_DEFS_CACHE = []
    return _ACHIEVEMENT_DEFS_CACHE


WEEKDAYS = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
WEEKDAYS_FULL = [
    "понедельник", "вторник", "среда", "четверг",
    "пятница", "суббота", "воскресенье",
]
MONTHS = [
    "янв.", "фев.", "мар.", "апр.", "мая", "июн.",
    "июл.", "авг.", "сен.", "окт.", "ноя.", "дек.",
]
MONTHS_GEN = [
    "января", "февраля", "марта", "апреля", "мая", "июня",
    "июля", "августа", "сентября", "октября", "ноября", "декабря",
]
MONTHS_SHORT = [
    "Янв", "Фев", "Мар", "Апр", "Май", "Июн",
    "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек",
]

ACHIEVEMENT_ICONS = {
    "first_pass": "🎯",
    "daily_first": "📅",
    "streak_3": "🔥",
    "streak_7": "⚡",
    "certified": "🏅",
    "perfect_score": "💯",
    "test_master_5": "🛡",
    "test_master_10": "👑",
    "first_material": "📖",
    "commenter": "💬",
    "matrix_master": "▦",
    "calculus_wiz": "∫",
    "geometry_pro": "△",
    "probability_ace": "🎲",
    "numerical_ninja": "∑",
    "hard_solver": "🧠",
    "no_hints": "🙈",
    "speedster": "🚀",
    "path_first": "🌱",
    "path_ten": "🌿",
    "path_level_3": "🧗",
    "path_topic_80": "🏆",
}

KIND_LABELS = {
    "test": "Тест",
    "practice": "Практика",
    "daily": "Ежедневная",
    "achievement": "Достижение",
    "assignment": "Работа",
}

KIND_ICONS = {
    "test": "✓",
    "practice": "∑",
    "daily": "◷",
    "achievement": "✦",
    "assignment": "▤",
}

PASSING_GRADES = {
    "excellent": ("Отлично", "5", "var(--success)"),
    "good": ("Хорошо", "4", "var(--accent)"),
    "satisfactory": ("Удовлетворительно", "3", "var(--warn)"),
    "retry": ("Нужно повторить", "2", "var(--danger)"),
}

LEVEL_LABELS = [
    (80, "Продвинутый"),
    (55, "Уверенный"),
    (25, "Базовый"),
    (0, "Старт"),
]


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------

def _query(conn, sql, params=()):
    """Run a read-only query and never take the cabinet down with it."""
    try:
        return conn.execute(sql, params).fetchall()
    except Exception:
        return []


def _scalar(conn, sql, params=(), default=0):
    try:
        row = conn.execute(sql, params).fetchone()
        return row[0] if row and row[0] is not None else default
    except Exception:
        return default


def _link(endpoint, **values):
    try:
        return url_for(endpoint, **values)
    except Exception:
        return ""


def _as_datetime(value):
    return parse_db_datetime(value)


def _date_parts(value):
    parsed = _as_datetime(value)
    if not parsed:
        return {
            "date": "",
            "date_label": "",
            "time_label": "",
            "sort": datetime.min,
            "month_label": "",
        }
    today = date.today()
    delta = (today - parsed.date()).days
    if delta == 0:
        label = "Сегодня"
    elif delta == 1:
        label = "Вчера"
    elif 2 <= delta <= 6:
        label = f"{delta} дн. назад"
    else:
        label = f"{parsed.day} {MONTHS[parsed.month - 1]}"
        if parsed.year != today.year:
            label += f" {parsed.year}"
    return {
        "date": parsed.date().isoformat(),
        "date_label": label,
        "time_label": parsed.strftime("%H:%M"),
        "sort": parsed.replace(tzinfo=None),
        "month_label": f"{MONTHS[parsed.month - 1]} {parsed.year}",
    }


def _pct(score, maximum):
    try:
        maximum = int(maximum or 0)
        score = int(score or 0)
    except (TypeError, ValueError):
        return 0
    if maximum <= 0:
        return 0
    return max(0, min(100, round(score / maximum * 100)))


def _plural(count, one, few, many):
    """Russian plural form for a small activity calendar."""
    count = abs(int(count or 0))
    if count % 10 == 1 and count % 100 != 11:
        return one
    if 2 <= count % 10 <= 4 and not 12 <= count % 100 <= 14:
        return few
    return many


def _grade(pct):
    if pct >= 90:
        return "excellent"
    if pct >= 75:
        return "good"
    if pct >= 60:
        return "satisfactory"
    return "retry"


def _plain(value, limit=150):
    text = re.sub(r"<[^>]+>", " ", str(value or ""))
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def _level_label(mastery):
    for threshold, label in LEVEL_LABELS:
        if mastery >= threshold:
            return label
    return "Старт"


def _streak(days):
    """Consecutive activity days ending today (or yesterday)."""
    if not days:
        return 0
    cursor = date.today()
    if cursor.isoformat() not in days:
        cursor -= timedelta(days=1)
    count = 0
    while cursor.isoformat() in days:
        count += 1
        cursor -= timedelta(days=1)
    return count


def _best_streak(days):
    if not days:
        return 0
    ordered = sorted(date.fromisoformat(day) for day in days)
    best = current = 1
    for previous, current_day in zip(ordered, ordered[1:]):
        if (current_day - previous).days == 1:
            current += 1
            best = max(best, current)
        else:
            current = 1
    return best


# ---------------------------------------------------------------------------
# Builders
# ---------------------------------------------------------------------------

def _build_attempts(rows):
    attempts = []
    for row in rows:
        pct = _pct(row["score"], row["max_score"])
        grade_key = _grade(pct)
        grade_label, grade_short, grade_color = PASSING_GRADES[grade_key]
        parts = _date_parts(row["finished_at"] or row["started_at"])
        attempts.append({
            "id": row["id"],
            "test_id": row["test_id"],
            "attempt_id": row["id"],
            "title": row["title"] or "Тест",
            "score": row["score"],
            "max_score": row["max_score"],
            "pct": pct,
            "passed": bool(row["passed"]),
            "grade": grade_key,
            "grade_label": grade_label,
            "grade_short": grade_short,
            "grade_color": grade_color,
            "date": parts["date"],
            "date_label": parts["date_label"],
            "time_label": parts["time_label"],
            "month_label": parts["month_label"],
            "sort": parts["sort"],
            "url": _link("learning.test_result", test_id=row["test_id"], attempt_id=row["id"]),
        })
    attempts.sort(key=lambda item: (item["sort"], item["id"]), reverse=True)
    return attempts


def _build_topics(progress):
    topics = []
    for index, topic in enumerate(TOPICS):
        item = progress.get(topic["slug"], {})
        mastery = int(item.get("mastery") or 0)
        attempts = int(item.get("attempts") or 0)
        solved = int(item.get("solved") or 0)
        level = int(item.get("level") or 1)
        topics.append({
            "slug": topic["slug"],
            "title": topic["title"],
            "group": topic["group"],
            "icon": topic["icon"],
            "summary": topic.get("summary", ""),
            "mastery": mastery,
            "attempts": attempts,
            "solved": solved,
            "accuracy": round(solved / attempts * 100) if attempts else 0,
            "level": level,
            "level_label": item.get("level_label") or "База",
            "streak": int(item.get("streak") or 0),
            "last_day": item.get("last_day"),
            "tone": index % 5,
            "url": _link("learning.topic", slug=topic["slug"]),
        })
    return topics


def _build_groups(topics):
    groups = OrderedDict()
    for topic in topics:
        group = groups.setdefault(topic["group"], {
            "name": topic["group"],
            "icon": topic["icon"],
            "topics": 0,
            "mastery_sum": 0,
            "solved": 0,
            "attempts": 0,
        })
        group["topics"] += 1
        group["mastery_sum"] += topic["mastery"]
        group["solved"] += topic["solved"]
        group["attempts"] += topic["attempts"]
    result = []
    for group in groups.values():
        result.append({
            "name": group["name"],
            "icon": group["icon"],
            "topics": group["topics"],
            "solved": group["solved"],
            "attempts": group["attempts"],
            "mastery": round(group["mastery_sum"] / group["topics"]) if group["topics"] else 0,
        })
    result.sort(key=lambda item: item["mastery"], reverse=True)
    return result


def _build_activity(task_rows, attempts, daily_rows):
    score = Counter()
    tasks = Counter()
    tests = Counter()
    daily = Counter()

    for row in task_rows:
        day = (row["day"] or "")[:10]
        if day:
            tasks[day] += 1
    for attempt in attempts:
        if attempt["date"]:
            tests[attempt["date"]] += 1
    for row in daily_rows:
        day = (row["day"] or "")[:10]
        if day:
            daily[day] += 1

    for day, count in tasks.items():
        score[day] += count
    for day, count in tests.items():
        score[day] += count * 2
    for day, count in daily.items():
        score[day] += count

    today = date.today()
    start = today - timedelta(days=today.weekday()) - timedelta(weeks=11)
    window_days = [start + timedelta(days=offset) for offset in range(84)]
    window_scores = [score.get(day.isoformat(), 0) for day in window_days]
    max_score = max(window_scores) if window_scores else 0

    def level_for(value):
        if value <= 0:
            return 0
        if max_score <= 4:
            return min(4, value)
        step = max_score / 4.0
        return min(4, 1 + int((value - 1) // step))

    best_date = None
    if max_score > 0:
        best_date = max(
            (day for day in window_days if day <= today),
            key=lambda day: (score.get(day.isoformat(), 0), day),
        )

    weeks = []
    for week_index in range(12):
        week = []
        for day_index in range(7):
            day = start + timedelta(days=week_index * 7 + day_index)
            key = day.isoformat()
            value = score.get(key, 0)
            task_count = tasks.get(key, 0)
            test_count = tests.get(key, 0)
            daily_count = daily.get(key, 0)
            action_count = task_count + test_count + daily_count
            is_future = day > today

            parts = []
            if task_count:
                parts.append(
                    f"{task_count} {_plural(task_count, 'задание', 'задания', 'заданий')}"
                )
            if test_count:
                parts.append(
                    f"{test_count} {_plural(test_count, 'тест', 'теста', 'тестов')}"
                )
            if daily_count:
                parts.append(
                    f"{daily_count} {_plural(daily_count, 'задача дня', 'задачи дня', 'задач дня')}"
                )

            if is_future:
                tip_sub = "Ещё впереди"
            elif parts:
                tip_sub = " · ".join(parts)
            else:
                tip_sub = "Нет действий"

            if day == today:
                tip_title = f"Сегодня, {day.day} {MONTHS_GEN[day.month - 1]}"
            else:
                tip_title = (
                    f"{day.day} {MONTHS_GEN[day.month - 1]}, "
                    f"{WEEKDAYS_FULL[day.weekday()]}"
                )

            is_best = best_date is not None and day == best_date and value > 0
            if is_best:
                tip_title = f"★ {tip_title}"

            week.append({
                "day": key,
                "day_number": day.day,
                "label": f"{day.day} {MONTHS[day.month - 1]}",
                "count": value,
                "actions": action_count,
                "tasks": task_count,
                "tests": test_count,
                "daily": daily_count,
                "level": level_for(value),
                "weekday": WEEKDAYS[day.weekday()],
                "tip_title": tip_title,
                "tip_sub": tip_sub,
                "is_today": day == today,
                "is_future": is_future,
                "is_best": is_best,
            })
        weeks.append(week)

    month_labels = []
    for week in weeks:
        month = int(week[0]["day"][5:7])
        if month_labels and month_labels[-1]["month"] == month:
            month_labels[-1]["span"] += 1
        else:
            month_labels.append({
                "month": month,
                "label": MONTHS_SHORT[month - 1],
                "span": 1,
            })

    window_keys = {day.isoformat() for day in window_days}
    window_active_days = sum(
        1 for key in window_keys if score.get(key, 0) > 0
    )
    window_total_actions = sum(
        tasks[key] + tests[key] + daily[key] for key in window_keys
    )
    week_activity = [
        any(day["count"] > 0 for day in week) for week in weeks
    ]
    active_weeks = sum(1 for active in week_activity if active)
    today_count = (
        tasks.get(today.isoformat(), 0)
        + tests.get(today.isoformat(), 0)
        + daily.get(today.isoformat(), 0)
    )

    best_day = None
    if best_date is not None:
        best_key = best_date.isoformat()
        best_actions = (
            tasks.get(best_key, 0)
            + tests.get(best_key, 0)
            + daily.get(best_key, 0)
        )
        best_day = {
            "day": best_key,
            "label": f"{best_date.day} {MONTHS[best_date.month - 1]}",
            "full_label": f"{best_date.day} {MONTHS_GEN[best_date.month - 1]}",
            "count": best_actions,
            "word": _plural(best_actions, "действие", "действия", "действий"),
            "weekday": WEEKDAYS_FULL[best_date.weekday()],
        }

    if start.year == today.year:
        range_label = (
            f"{start.day} {MONTHS[start.month - 1]} — "
            f"{today.day} {MONTHS[today.month - 1]} {today.year}"
        )
    else:
        range_label = (
            f"{start.day} {MONTHS[start.month - 1]} {start.year} — "
            f"{today.day} {MONTHS[today.month - 1]} {today.year}"
        )

    aria_parts = [
        "Карта активности за 12 недель: "
        f"{window_total_actions} "
        f"{_plural(window_total_actions, 'действие', 'действия', 'действий')}, "
        f"{window_active_days} "
        f"{_plural(window_active_days, 'активный день', 'активных дня', 'активных дней')}"
    ]
    if best_day:
        aria_parts.append(
            f"Лучший день — {best_day['full_label']}, "
            f"{best_day['count']} {best_day['word']}"
        )

    bars = []
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        key = day.isoformat()
        count = tasks.get(key, 0) + tests.get(key, 0) + daily.get(key, 0)
        bars.append({
            "day": key,
            "day_number": day.day,
            "weekday": WEEKDAYS[day.weekday()],
            "count": count,
            "is_today": day == today,
            "label": f"{day.day} {MONTHS[day.month - 1]}: {count}",
        })
    max_count = max((bar["count"] for bar in bars), default=0) or 1
    for bar in bars:
        bar["height"] = round(bar["count"] / max_count * 100) if bar["count"] else 0

    week_start = today - timedelta(days=today.weekday())
    week_days = set()
    for day in score:
        try:
            if day and date.fromisoformat(day) >= week_start:
                week_days.add(day)
        except ValueError:
            continue
    week_goal = {
        "completed": len(week_days),
        "goal": 5,
        "percent": min(100, round(len(week_days) / 5 * 100)),
    }

    days = {day for day in score if day}
    return {
        "days": score,
        "active_days": len(days),
        "streak": _streak(days),
        "best_streak": _best_streak(days),
        "weeks": weeks,
        "bars": bars,
        "week_goal": week_goal,
        "last_day": max(days) if days else "",
        "month_labels": month_labels,
        "weekday_labels": WEEKDAYS,
        "window_active_days": window_active_days,
        "window_total_actions": window_total_actions,
        "window_days": len(window_days),
        "week_activity": week_activity,
        "active_weeks": active_weeks,
        "best_day": best_day,
        "today_count": today_count,
        "today_word": _plural(today_count, "действие", "действия", "действий"),
        "range_label": range_label,
        "aria_label": ". ".join(aria_parts) + ".",
    }


def _build_achievements(rows, earned_rows):
    earned = {}
    for row in earned_rows:
        parts = _date_parts(row["earned_at"])
        earned[row["code"]] = {
            "earned": True,
            "earned_at": row["earned_at"],
            "earned_display": parts["date_label"],
            "sort": parts["sort"],
        }
    items = []
    for row in rows:
        code = row["code"]
        state = earned.get(code, {})
        items.append({
            "code": code,
            "title": row["title"],
            "description": row["description"] or "",
            "icon": ACHIEVEMENT_ICONS.get(code, "✦"),
            "earned": bool(state),
            "earned_at": state.get("earned_at"),
            "earned_display": state.get("earned_display", ""),
            "sort": state.get("sort", datetime.min),
        })
    items.sort(key=lambda item: (not item["earned"], -item["sort"].toordinal() if item["earned"] else 0))
    total = len(items)
    earned_count = sum(1 for item in items if item["earned"])
    return {
        "items": items,
        "earned": [item for item in items if item["earned"]],
        "locked": [item for item in items if not item["earned"]],
        "earned_count": earned_count,
        "total": total,
        "percent": round(earned_count / total * 100) if total else 0,
    }


def _build_timeline(attempts, task_rows, daily_rows, achievement_events, submissions):
    events = []

    for attempt in attempts:
        events.append({
            "kind": "test",
            "kind_label": KIND_LABELS["test"],
            "icon": "✓" if attempt["passed"] else "✗",
            "tone": "ok" if attempt["passed"] else "bad",
            "title": f"Тест · {attempt['title']}",
            "subtitle": f"{attempt['score']} из {attempt['max_score']} баллов · {attempt['pct']}%",
            "meta": attempt["grade_label"],
            "date": attempt["date"],
            "date_label": attempt["date_label"],
            "time_label": attempt["time_label"],
            "month_label": attempt["month_label"],
            "sort": attempt["sort"],
            "search": f"{attempt['title']} тест {attempt['grade_label']}".lower(),
            "url": attempt["url"],
            "test_id": attempt["test_id"],
            "attempt_id": attempt["attempt_id"],
        })

    for row in task_rows:
        parts = _date_parts(row["created_at"])
        topic = TOPIC_MAP.get(row["topic_slug"], {})
        prompt = _plain(row["prompt"], 150)
        correct = bool(row["is_correct"])
        events.append({
            "kind": "practice",
            "kind_label": KIND_LABELS["practice"],
            "icon": topic.get("icon", KIND_ICONS["practice"]),
            "tone": "ok" if correct else "bad",
            "title": f"{topic.get('title', row['topic_slug'])}",
            "subtitle": prompt or "Задание тренажёра",
            "meta": "Верно" if correct else "Ошибка",
            "date": parts["date"],
            "date_label": parts["date_label"],
            "time_label": parts["time_label"],
            "month_label": parts["month_label"],
            "sort": parts["sort"],
            "search": f"{topic.get('title', '')} {prompt} практика".lower(),
            "url": _link("learning.topic", slug=row["topic_slug"]),
            "topic_slug": row["topic_slug"],
        })

    for row in daily_rows:
        parts = _date_parts(row["attempted_at"] or row["day"])
        correct = bool(row["is_correct"])
        events.append({
            "kind": "daily",
            "kind_label": KIND_LABELS["daily"],
            "icon": "◷",
            "tone": "ok" if correct else "bad",
            "title": "Ежедневная задача",
            "subtitle": f"Ответ: {row['answer'] or '—'}",
            "meta": "Верно" if correct else "Ошибка",
            "date": parts["date"],
            "date_label": parts["date_label"],
            "time_label": parts["time_label"],
            "month_label": parts["month_label"],
            "sort": parts["sort"],
            "search": "ежедневная задача daily",
            "url": _link("main.daily"),
        })

    for row in achievement_events:
        parts = _date_parts(row["earned_at"])
        events.append({
            "kind": "achievement",
            "kind_label": KIND_LABELS["achievement"],
            "icon": ACHIEVEMENT_ICONS.get(row["code"], "✦"),
            "tone": "accent",
            "title": row["title"],
            "subtitle": row["description"] or "Новое достижение",
            "meta": "Получено",
            "date": parts["date"],
            "date_label": parts["date_label"],
            "time_label": parts["time_label"],
            "month_label": parts["month_label"],
            "sort": parts["sort"],
            "search": f"{row['title']} {row['description'] or ''} достижение".lower(),
            "url": _link("main.achievements"),
        })

    for row in submissions:
        stamp = row["graded_at"] or row["submitted_at"]
        parts = _date_parts(stamp)
        graded = row["score"] is not None
        events.append({
            "kind": "assignment",
            "kind_label": KIND_LABELS["assignment"],
            "icon": "▤",
            "tone": "accent" if not graded else ("ok" if (row["score"] or 0) >= (row["max_score"] or 1) * 0.6 else "bad"),
            "title": f"Работа · {row['title']}",
            "subtitle": f"{row['course_title']}" if row["course_title"] else "Задание курса",
            "meta": f"{row['score']} / {row['max_score']}" if graded else "На проверке",
            "date": parts["date"],
            "date_label": parts["date_label"],
            "time_label": parts["time_label"],
            "month_label": parts["month_label"],
            "sort": parts["sort"],
            "search": f"{row['title']} работа задание".lower(),
            "url": _link("lms.assignment", aid=row["assignment_id"]),
        })

    events.sort(key=lambda item: item["sort"], reverse=True)
    for event in events:
        event["sort"] = None
    return events


def _build_views(rows):
    labels = {
        "/": "Главная",
        "/learning": "Обучение",
        "/learning/": "Обучение",
        "/learning/path": "Учебный путь",
        "/learning/tests": "Тесты",
        "/learning/progress": "Прогресс",
        "/learning/history": "История обучения",
        "/learning/daily": "Ежедневная задача",
        "/library": "Библиотека",
        "/library/": "Библиотека",
        "/library/formulas": "Формулы",
        "/laboratory": "Лаборатория",
        "/laboratory/": "Лаборатория",
        "/achievements": "Достижения",
        "/leaderboard": "Лидерборд",
        "/daily": "Ежедневная задача",
        "/srs": "Повторение",
        "/forum": "Форум",
        "/lms": "Курсы LMS",
        "/bookmarks": "Закладки",
    }
    seen = set()
    views = []
    for row in rows:
        url = (row["url"] or "").split("?", 1)[0]
        if not url or url in seen:
            continue
        if url in {"/sw.js", "/favicon.ico"} or url.startswith(("/static/", "/api/", "/auth/", "/account/", "/settings")):
            continue
        seen.add(url)
        title = (row["title"] or "").strip()
        label = labels.get(url)
        if not label:
            if url.startswith("/learning/topic/"):
                label = "Тема: " + url.rsplit("/", 1)[-1].replace("-", " ").capitalize()
            elif url.startswith("/library/"):
                label = title if title and not title.startswith("/") else "Библиотека"
            elif url.startswith("/learning/"):
                label = "Обучение"
            elif title and not title.startswith("/"):
                label = title
            else:
                label = "Страница Quantix"
        parts = _date_parts(row["viewed_at"])
        views.append({
            "url": url,
            "label": label,
            "date_label": parts["date_label"],
        })
        if len(views) >= 4:
            break
    return views


def _build_chart(attempts, width=640, height=240):
    """Coordinates for the score trend line (chronological, last 10)."""
    recent = list(reversed(attempts[:10]))
    if not recent:
        return {"has_data": False, "points": [], "polyline": "", "area": "", "grid": [], "labels": []}

    pad_left, pad_right, pad_top, pad_bottom = 38, 16, 18, 32
    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom
    count = len(recent)
    points = []
    for index, attempt in enumerate(recent):
        x = pad_left + (plot_w / 2 if count == 1 else plot_w * index / (count - 1))
        y = pad_top + plot_h * (1 - attempt["pct"] / 100)
        points.append({
            "x": round(x, 2),
            "y": round(y, 2),
            "pct": attempt["pct"],
            "passed": attempt["passed"],
            "label": attempt["date_label"],
            "short_label": attempt["date"][5:].replace("-", ".") if attempt["date"] else "",
            "title": attempt["title"],
        })
    polyline = " ".join(f"{point['x']},{point['y']}" for point in points)
    area = (
        f"{pad_left},{pad_top + plot_h} "
        + polyline
        + f" {pad_left + plot_w},{pad_top + plot_h}"
    )
    grid = []
    for value in (100, 75, 50, 25, 0):
        y = pad_top + plot_h * (1 - value / 100)
        grid.append({"value": value, "y": round(y, 2)})
    labels = []
    step = 1 if count <= 7 else 2
    for index, point in enumerate(points):
        if index % step == 0 or index == count - 1:
            labels.append({
                "x": point["x"],
                "y": height - 8,
                "text": point["short_label"],
            })
    return {
        "has_data": True,
        "points": points,
        "polyline": polyline,
        "area": area,
        "grid": grid,
        "labels": labels,
        "width": width,
        "height": height,
        "pad_left": pad_left,
        "pad_right": pad_right,
        "pad_top": pad_top,
        "pad_bottom": pad_bottom,
    }


def _build_donut(attempts):
    counts = Counter(attempt["grade"] for attempt in attempts)
    total = len(attempts)
    order = [
        ("excellent", "Отлично", "var(--success)"),
        ("good", "Хорошо", "var(--accent)"),
        ("satisfactory", "Удовлетворительно", "var(--warn)"),
        ("retry", "Нужно повторить", "var(--danger)"),
    ]
    segments = []
    cursor = 0
    for key, label, color in order:
        count = counts.get(key, 0)
        percent = round(count / total * 100) if total else 0
        start = cursor
        cursor += percent
        segments.append({
            "key": key,
            "label": label,
            "color": color,
            "count": count,
            "percent": percent,
            "start": start,
            "end": cursor if key != "retry" else 100,
        })
    if total:
        stops = ", ".join(
            f"{segment['color']} {segment['start']}% {segment['end']}%"
            for segment in segments if segment["count"]
        )
    else:
        stops = "var(--surface-3) 0 100%"
    return {
        "segments": segments,
        "total": total,
        "css": f"conic-gradient({stops})",
        "average": round(sum(a["pct"] for a in attempts) / total) if total else 0,
    }


def build_cabinet(user_id, user=None):
    """Return everything the personal cabinet needs for one learner."""
    conn = db_connect()
    try:
        attempt_rows = _query(
            conn,
            """
            SELECT a.id, a.test_id, a.score, a.max_score, a.passed,
                   a.started_at, a.finished_at, t.title, t.pass_score
            FROM learning_attempts a
            JOIN learning_tests t ON t.id = a.test_id
            WHERE a.user_id = ?
            ORDER BY a.id DESC
            LIMIT 100
            """,
            (user_id,),
        )
        task_rows = _query(
            conn,
            "SELECT day, created_at, topic_slug, prompt, is_correct "
            "FROM learn_task_log WHERE user_id = ? ORDER BY id DESC LIMIT 60",
            (user_id,),
        )
        daily_rows = _query(
            conn,
            "SELECT * FROM daily_attempts WHERE user_id = ? ORDER BY id DESC LIMIT 40",
            (user_id,),
        )
        progress = all_progress(conn, user_id)
        achievement_rows = _achievement_definitions(conn)
        earned_rows = _query(
            conn,
            "SELECT code, earned_at FROM user_achievements WHERE user_id = ?",
            (user_id,),
        )
        submission_rows = _query(
            conn,
            """
            SELECT s.id, s.assignment_id, s.score, s.feedback, s.submitted_at,
                   s.graded_at, a.title, a.max_score, a.course_id,
                   c.title AS course_title
            FROM lms_submissions s
            JOIN lms_assignments a ON a.id = s.assignment_id
            LEFT JOIN lms_courses c ON c.id = a.course_id
            WHERE s.user_id = ?
            ORDER BY s.id DESC LIMIT 20
            """,
            (user_id,),
        )
        view_rows = _query(
            conn,
            "SELECT url, title, viewed_at FROM view_history WHERE user_id = ? "
            "ORDER BY id DESC LIMIT 40",
            (user_id,),
        )
        # One round-trip for all five counters instead of five SELECTs.
        counts = conn.execute(
            """SELECT
                   (SELECT COUNT(*) FROM srs_cards
                     WHERE user_id = ? AND next_review <= ?) AS due_reviews,
                   (SELECT COUNT(*) FROM bookmarks
                     WHERE user_id = ?) AS bookmarks_count,
                   (SELECT COUNT(DISTINCT material_id)
                      FROM learning_material_access
                     WHERE user_id = ?) AS materials_read,
                   (SELECT COUNT(*) FROM learning_comments
                     WHERE user_id = ?) AS comments_count,
                   (SELECT COUNT(*) FROM forum_posts
                     WHERE user_id = ?) AS forum_count,
                   (SELECT COUNT(*) FROM learn_task_log
                     WHERE user_id = ?) AS tasks_total,
                   (SELECT COALESCE(SUM(is_correct), 0) FROM learn_task_log
                     WHERE user_id = ?) AS tasks_solved,
                   (SELECT COUNT(*) FROM learning_attempts
                     WHERE user_id = ?) AS attempts_total,
                   (SELECT COUNT(DISTINCT test_id) FROM learning_attempts
                     WHERE user_id = ? AND passed = 1) AS tests_passed_count,
                   (SELECT COUNT(*) FROM learning_attempts a
                     WHERE a.user_id = ? AND a.max_score > 0
                       AND a.score >= a.max_score) AS perfect_count_all,
                   (SELECT COALESCE(MAX(a.score * 100.0 / a.max_score), 0)
                      FROM learning_attempts a
                     WHERE a.user_id = ? AND a.max_score > 0) AS best_percent_all,
                   (SELECT COALESCE(AVG(a.score * 100.0 / a.max_score), 0)
                      FROM learning_attempts a
                     WHERE a.user_id = ? AND a.max_score > 0) AS avg_percent_all,
                   (SELECT COALESCE(r.points, 0) FROM user_reputation r
                     WHERE r.user_id = ?) AS reputation_points""",
            (user_id, date.today().isoformat(), user_id, user_id, user_id,
             user_id, user_id, user_id, user_id, user_id, user_id, user_id,
             user_id, user_id),
        ).fetchone()
        due_reviews = counts["due_reviews"] if counts else 0
        bookmarks_count = counts["bookmarks_count"] if counts else 0
        materials_read = counts["materials_read"] if counts else 0
        comments_count = counts["comments_count"] if counts else 0
        forum_count = counts["forum_count"] if counts else 0
        tasks_total_count = counts["tasks_total"] if counts else 0
        tasks_solved_count = counts["tasks_solved"] if counts else 0
        attempts_total_count = counts["attempts_total"] if counts else 0
        tests_passed_count = counts["tests_passed_count"] if counts else 0
        perfect_count_all = counts["perfect_count_all"] if counts else 0
        best_percent_all = counts["best_percent_all"] if counts else 0
        avg_percent_all = counts["avg_percent_all"] if counts else 0
        reputation_points = counts["reputation_points"] if counts else 0
        # daily_rows is already LIMIT 40 newest-first, so today's row (if
        # any) is in there; a dedicated SELECT only repeated the same data.
        today_iso = date.today().isoformat()
        daily_today = next(
            (row for row in daily_rows if (row["day"] or "")[:10] == today_iso),
            None,
        )
    finally:
        conn.close()

    attempts = _build_attempts(attempt_rows)
    topics = _build_topics(progress)
    groups = _build_groups(topics)
    activity = _build_activity(task_rows, attempts, daily_rows)
    achievements = _build_achievements(achievement_rows, earned_rows)
    achievement_meta = {
        row["code"]: {"title": row["title"], "description": row["description"] or ""}
        for row in achievement_rows
    }
    achievement_events = [
        {
            "code": row["code"],
            "title": achievement_meta.get(row["code"], {}).get("title", "Достижение"),
            "description": achievement_meta.get(row["code"], {}).get("description", ""),
            "earned_at": row["earned_at"],
        }
        for row in earned_rows
    ]
    timeline = _build_timeline(
        attempts, task_rows, daily_rows, achievement_events, submission_rows
    )
    views = _build_views(view_rows)
    chart = _build_chart(attempts)
    donut = _build_donut(attempts)

    total_tasks = int(tasks_total_count or 0)
    solved_tasks = int(tasks_solved_count or 0)
    accuracy = round(solved_tasks / total_tasks * 100) if total_tasks else 0
    pcts = [attempt["pct"] for attempt in attempts]
    average_score = round(float(avg_percent_all or 0)) if attempts_total_count else 0
    recent = pcts[:3]
    previous = pcts[3:6]
    trend_delta = 0
    if previous:
        trend_delta = round(sum(recent) / len(recent) - sum(previous) / len(previous))
    elif len(pcts) >= 2:
        trend_delta = pcts[0] - pcts[1]
    tests_passed = int(tests_passed_count or 0)
    tests_total = int(attempts_total_count or 0)
    perfect_count = int(perfect_count_all or 0)
    best_percent = int(round(float(best_percent_all or 0))) if attempts_total_count else 0

    topics_started = sum(1 for topic in topics if topic["attempts"] > 0)
    topics_mastered = sum(1 for topic in topics if topic["mastery"] >= 80)
    overall_mastery = (
        round(sum(topic["mastery"] for topic in topics) / len(topics)) if topics else 0
    )
    level_label = _level_label(overall_mastery)

    started = [topic for topic in topics if topic["attempts"] > 0]
    weak_topic = min(started, key=lambda item: (item["mastery"], -item["attempts"])) if started else None
    strong_topic = max(started, key=lambda item: (item["mastery"], item["solved"])) if started else None
    next_topic = None
    in_progress = [topic for topic in started if topic["mastery"] < 100]
    if in_progress:
        next_topic = min(in_progress, key=lambda item: (item["mastery"], -item["attempts"]))
    else:
        untouched = [topic for topic in topics if topic["attempts"] == 0]
        next_topic = untouched[0] if untouched else (strong_topic or topics[0] if topics else None)

    xp = (
        solved_tasks * 10
        + tests_passed * 50
        + achievements["earned_count"] * 25
        + min(activity["streak"], 30) * 5
    )
    level = 1 + xp // 500
    level_progress = round((xp % 500) / 5)
    xp_to_next = 500 - (xp % 500)

    summary = {
        "overall_mastery": overall_mastery,
        "level_label": level_label,
        "level": level,
        "xp": xp,
        "level_progress": level_progress,
        "xp_to_next": xp_to_next,
        "ring_offset": round(327 * (1 - overall_mastery / 100), 2),
        "average_score": average_score,
        "best_percent": best_percent,
        "perfect_count": perfect_count,
        "trend_delta": trend_delta,
        "trend": "up" if trend_delta > 0 else "down" if trend_delta < 0 else "flat",
        "tests_total": tests_total,
        "tests_passed": tests_passed,
        "tasks_total": total_tasks,
        "tasks_solved": solved_tasks,
        "accuracy": accuracy,
        "topics_started": topics_started,
        "topics_mastered": topics_mastered,
        "topics_total": len(topics),
        "streak": activity["streak"],
        "best_streak": activity["best_streak"],
        "active_days": activity["active_days"],
        "due_reviews": int(due_reviews or 0),
        "bookmarks": int(bookmarks_count or 0),
        "materials_read": int(materials_read or 0),
        "comments": int(comments_count or 0),
        "forum_posts": int(forum_count or 0),
        "daily_done": bool(daily_today),
        "daily_correct": bool(daily_today and daily_today["is_correct"]),
    }

    continue_topics = sorted(
        [topic for topic in started if topic["mastery"] < 100],
        key=lambda item: (item["last_day"] or "", item["mastery"]),
        reverse=True,
    )[:3]
    if not continue_topics:
        continue_topics = [topic for topic in topics if topic["attempts"] == 0][:3]
    if not continue_topics:
        continue_topics = topics[:3]

    actions = []
    if next_topic:
        actions.append({
            "kind": "topic",
            "icon": next_topic["icon"],
            "title": f"Продолжить: {next_topic['title']}",
            "hint": f"Освоение {next_topic['mastery']}% · {next_topic['level_label']}",
            "url": next_topic["url"],
            "tone": "accent",
        })
    if summary["due_reviews"]:
        actions.append({
            "kind": "srs",
            "icon": "↻",
            "title": "Повторить карточки",
            "hint": f"{summary['due_reviews']} ждут повторения",
            "url": _link("main.srs"),
            "tone": "warn",
        })
    if not summary["daily_done"]:
        actions.append({
            "kind": "daily",
            "icon": "◷",
            "title": "Ежедневная задача",
            "hint": "Ещё не решена сегодня",
            "url": _link("main.daily"),
            "tone": "pink",
        })
    if len(actions) < 3:
        actions.append({
            "kind": "tests",
            "icon": "✓",
            "title": "Каталог тестов",
            "hint": "Проверьте себя на новом тесте",
            "url": _link("learning.tests"),
            "tone": "violet",
        })
    actions = actions[:3]

    history_counts = {"all": len(timeline)}
    for event in timeline:
        history_counts[event["kind"]] = history_counts.get(event["kind"], 0) + 1

    return {
        "reputation": int(reputation_points or 0),
        "summary": summary,
        "attempts": attempts[:12],
        "attempts_total": tests_total,
        "topics": topics,
        "groups": groups,
        "activity": activity,
        "achievements": achievements,
        "timeline": timeline,
        "recent_timeline": timeline[:5],
        "history_counts": history_counts,
        "views": views,
        "chart": chart,
        "donut": donut,
        "weak_topic": weak_topic,
        "strong_topic": strong_topic,
        "next_topic": next_topic,
        "continue_topics": continue_topics,
        "actions": actions,
    }
