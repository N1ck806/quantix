import os

from flask import (
    Flask,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from markupsafe import Markup
from werkzeug.exceptions import HTTPException

# Сервисный слой с точной арифметикой SymPy (латекс, пошаговые решения, разложения)
import app.services  # noqa: F401  (инициализирует пакет app.services)
from app.config import Config
from app.db import connect as db_connect
from app.db import get_db_path
from app.routes.account import bp as account_bp
from app.routes.admin import bp as admin_bp
from app.routes.api import bp as api_bp
from app.routes.auth import bp as auth_bp
from app.routes.bookmarks import bp as bookmarks_bp
from app.routes.forum import bp as forum_bp
from app.routes.laboratory import bp as lab_bp
from app.routes.learning import bp as learning_bp
from app.routes.library import bp as library_bp
from app.routes.lms import bp as lms_bp
from app.routes.main import bp as main_bp
from app.routes.telegram import bp as telegram_bp
from app.services.security import get_csrf_token, validate_csrf, wants_json


# Tables the app needs before the first request. After the first run these
# all exist, so init_db() can skip ~150 DDL round-trips to Supabase.
_REQUIRED_TABLES = {
    "users", "telegram_bot_users", "telegram_link_requests",
    "telegram_login_tokens", "telegram_miniapp_sessions",
    "learning_groups", "learning_group_members", "learning_tests",
    "learning_questions", "learning_materials", "learning_material_access",
    "learning_attempts", "learning_attempt_answers", "bookmarks",
    "daily_challenges", "daily_attempts", "achievements",
    "user_achievements", "learn_topic_progress", "learn_task_log",
    "learn_pending", "learn_daily", "srs_cards", "learning_comments",
    "audit_log", "user_preferences", "view_history", "forum_topics",
    "forum_posts", "user_reputation", "lms_courses", "lms_modules",
    "lms_lessons", "lms_enrollments", "lms_assignments", "lms_submissions",
    "lms_schedule", "lms_certificates",     "forum_votes", "totp_backup_codes",
    "login_attempts", "user_avatars", "subscriptions",
}

_USERS_COLUMNS = {
    "id", "first_name", "last_name", "patronymic", "phone", "password_hash",
    "role", "created_at", "email", "email_verified_at", "pending_email",
    "email_code_hash", "email_code_expires_at", "telegram_chat_id",
    "telegram_username", "telegram_linked_at", "telegram_link_code_hash",
    "telegram_link_expires_at", "bio", "city", "birth_date",
    "last_login_at", "login_count", "password_set",
    "telegram_phone_verified_at", "avatar", "certified_at", "certified_by",
    "totp_secret", "totp_enabled", "avatar_data", "avatar_content_type", "is_banned",
    "subscription_until",
}



def _schema_ready(conn, on_postgres):
    """True when every table exists (one query in Postgres, one in SQLite)."""
    if on_postgres:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables "
            "WHERE table_schema = 'public' AND table_type = 'BASE TABLE'"
        ).fetchall()
        have = {row[0] for row in rows}
        if not _REQUIRED_TABLES.issubset(have):
            return False
    else:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        have = {row[0] for row in rows}
        if not _REQUIRED_TABLES.issubset(have):
            return False
    cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    return _USERS_COLUMNS.issubset(cols)


def _seed_community(conn):
    """Starter content so a fresh install never shows empty sections.

    Runs on every startup but only inserts when the tables are still
    empty, and only when a teacher/admin account already exists (the
    first registered admin). Seeded rows are ordinary rows afterwards:
    they can be edited or deleted like any other content.
    """
    try:
        teacher = conn.execute(
            "SELECT id FROM users WHERE role IN ('admin','coder','teacher') ORDER BY id LIMIT 1"
        ).fetchone()
        if not teacher:
            return
        teacher_id = teacher[0]
        first_user = conn.execute("SELECT id FROM users ORDER BY id LIMIT 1").fetchone()
        banner_id = first_user[0] if first_user else teacher_id

        if conn.execute("SELECT COUNT(*) FROM forum_topics").fetchone()[0] == 0:
            topics = [
                ("Как лучше готовиться к экзамену по анализу?",
                 "Сдаю скоро экзамен, в лабораторных не всё получается с пределами. "
                 "Подскажите, с чего начать повторение?"),
                ("Обсуждение: определители 3x3 и свойства матриц",
                 "В тестах по линейной алгебре часто попадаются определители 3x3. "
                 "Какой способ вычисления надёжнее — разложение по строке или приведение к треугольному виду?"),
                ("Добро пожаловать на форум Quantix",
                 "Здесь можно задавать вопросы по темам обучения, делиться решениями "
                 "и помогать друг другу. Начните с раздела «Официальное» или создайте свою тему."),
            ]
            for idx, (title, body) in enumerate(topics):
                cur_topic = conn.execute(
                    "INSERT INTO forum_topics (user_id, title, body) VALUES (?,?,?)",
                    (teacher_id, title, body),
                )
                if idx == len(topics) - 1:
                    conn.execute("UPDATE forum_topics SET is_pinned=1 WHERE id=?", (cur_topic.lastrowid,))

        if conn.execute("SELECT COUNT(*) FROM lms_courses").fetchone()[0] == 0:
            cur = conn.execute(
                "INSERT INTO lms_courses (title, description, teacher_id, is_public) VALUES (?,?,?,1)",
                ("Математика: алгебра и анализ",
                 "Базовый курс по математике: матрицы, пределы, производные и интегралы "
                 "с практическими заданиями и проверкой работ преподавателем.",
                 teacher_id),
            )
            cid = cur.lastrowid
            modules = [
                ("Линейная алгебра", [
                    ("Матрицы и операции", "Сложение, умножение матриц и транспонирование. Разберите правила на примерах из лаборатории."),
                    ("Определители", "Определители 2x2 и 3x3, свойства и приложения."),
                ]),
                ("Математический анализ", [
                    ("Пределы и непрерывность", "Пределы в точке и на бесконечности, замечательные пределы."),
                    ("Производные и интегралы", "Правила дифференцирования и основные методы интегрирования."),
                ]),
            ]
            for m_title, lessons in modules:
                mcur = conn.execute(
                    "INSERT INTO lms_modules (course_id, title, position) VALUES (?,?,?)",
                    (cid, m_title, modules.index((m_title, lessons)) + 1),
                )
                mid = mcur.lastrowid
                for pos, (l_title, l_content) in enumerate(lessons, start=1):
                    conn.execute(
                        "INSERT INTO lms_lessons (module_id, title, content, position) VALUES (?,?,?,?)",
                        (mid, l_title, l_content, pos),
                    )
            conn.execute(
                "INSERT INTO lms_assignments (course_id, title, description, due_date, max_score, created_by) VALUES (?,?,?,?,?,?)",
                (cid, "Контрольная работа: матрицы и определители",
                 "Решите задания по матрицам и определителям из курса и прикрепите ход решения текстом.",
                 None, 100, teacher_id),
            )
            conn.execute(
                "INSERT INTO lms_schedule (course_id, title, starts_at, ends_at, location) VALUES (?,?,?,?,?)",
                (cid, "Вводное занятие: матрицы и определители",
                 "2026-12-20 10:00", "2026-12-20 11:30", "Quantix LMS · онлайн"),
            )

        if conn.execute("SELECT COUNT(*) FROM learning_materials").fetchone()[0] == 0:
            conn.execute(
                "INSERT INTO learning_materials (title, content, is_public, created_by) VALUES (?,?,1,?)",
                ("Матрицы: краткий конспект",
                 "Матрица — прямоугольная таблица чисел. Основные операции: сложение, "
                 "умножение на число, умножение матриц и транспонирование. Определитель "
                 "квадратной матрицы характеризует её обратимость: матрица обратима тогда и только тогда, когда определитель не равен нулю.",
                 teacher_id),
            )
            conn.execute(
                "INSERT INTO learning_materials (title, content, is_public, created_by) VALUES (?,?,1,?)",
                ("Пределы: основные идеи",
                 "Предел функции в точке описывает, к какому значению стремится функция при приближении аргумента. "
                 "Для непрерывных функций предел равен значению в точке. Важные инструменты: замена переменной, "
                 "замечательные пределы и правило Лопиталя.",
                 teacher_id),
            )
    except Exception:
        pass


def _ensure_hot_indexes(conn):
    """Best-effort creation of indexes on the hot read paths."""
    for _idx_sql in (
        "CREATE INDEX IF NOT EXISTS idx_learning_attempts_user_started ON learning_attempts(user_id, started_at)",
        "CREATE INDEX IF NOT EXISTS idx_learn_task_log_user_created ON learn_task_log(user_id, created_at)",
        "CREATE INDEX IF NOT EXISTS idx_learning_materials_created ON learning_materials(created_by)",
        "CREATE INDEX IF NOT EXISTS idx_learning_comments_user ON learning_comments(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_forum_posts_user ON forum_posts(user_id)",
        "CREATE INDEX IF NOT EXISTS idx_view_history_user_viewed ON view_history(user_id, viewed_at)",
    ):
        try:
            conn.execute(_idx_sql)
        except Exception:
            pass


def init_db():
    from app.db import is_postgres

    on_postgres = is_postgres()
    db_path = get_db_path()
    if not on_postgres:
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = db_connect(row_factory=False)
    try:
        if _schema_ready(conn, on_postgres):
            # Keep hot-path indexes present even on already-migrated DBs.
            _ensure_hot_indexes(conn)
            _seed_community(conn)
            conn.commit()
            conn.close()
            return
    except Exception:
        pass
    if not on_postgres:
        conn.execute("PRAGMA busy_timeout = 10000")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            patronymic TEXT,
            phone TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    # Lightweight forward-only migration for the personal cabinet. SQLite
    # supports ADD COLUMN, so existing installations keep their users.
    columns = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    additions = {
        "email": "TEXT",
        "email_verified_at": "TEXT",
        "pending_email": "TEXT",
        "email_code_hash": "TEXT",
        "email_code_expires_at": "TEXT",
        "telegram_chat_id": "TEXT",
        "telegram_username": "TEXT",
        "telegram_linked_at": "TEXT",
        "telegram_link_code_hash": "TEXT",
        "telegram_link_expires_at": "TEXT",
        "bio": "TEXT",
        "city": "TEXT",
        "birth_date": "TEXT",
        "last_login_at": "TEXT",
        "login_count": "INTEGER DEFAULT 0",
        "password_set": "INTEGER DEFAULT 1",
        "telegram_phone_verified_at": "TEXT",
        "role": "TEXT NOT NULL DEFAULT 'student'",
        "avatar": "TEXT",
        "certified_at": "TEXT",
        "certified_by": "INTEGER",
        "totp_secret": "TEXT",
        "totp_enabled": "INTEGER DEFAULT 0",
        "avatar_data": "BLOB",
        "avatar_content_type": "TEXT",
        "is_banned": "INTEGER DEFAULT 0",
        "subscription_until": "TEXT",
    }
    for name, ddl in additions.items():
        if name not in columns:
            conn.execute(f"ALTER TABLE users ADD COLUMN {name} {ddl}")

    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_unique "
        "ON users(email) WHERE email IS NOT NULL"
    )
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_users_telegram_chat_unique "
        "ON users(telegram_chat_id) WHERE telegram_chat_id IS NOT NULL"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_users_telegram_code "
        "ON users(telegram_link_code_hash)"
    )

    # ---- Telegram bot state ------------------------------------------------
    # The bot and the Flask site share this SQLite file. Keeping bot-specific
    # data in separate tables lets the existing users table stay untouched.
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS telegram_bot_users (
            chat_id TEXT PRIMARY KEY,
            telegram_user_id TEXT,
            username TEXT,
            first_name TEXT,
            last_name TEXT,
            language TEXT NOT NULL DEFAULT 'ru',
            state TEXT NOT NULL DEFAULT 'idle',
            user_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_telegram_bot_users_user "
        "ON telegram_bot_users(user_id)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS telegram_link_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nonce TEXT UNIQUE NOT NULL,
            chat_id TEXT NOT NULL,
            telegram_user_id TEXT,
            phone TEXT NOT NULL,
            mode TEXT NOT NULL DEFAULT 'link',
            user_id INTEGER,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT NOT NULL,
            confirmed_at TEXT
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_telegram_link_requests_chat "
        "ON telegram_link_requests(chat_id, status)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS telegram_login_tokens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_hash TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            chat_id TEXT,
            purpose TEXT NOT NULL DEFAULT 'site',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT NOT NULL,
            used_at TEXT
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_telegram_login_tokens_user "
        "ON telegram_login_tokens(user_id, purpose)"
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS telegram_miniapp_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            token_hash TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            chat_id TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            expires_at TEXT NOT NULL,
            last_seen_at TEXT,
            revoked_at TEXT
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_telegram_miniapp_sessions_user "
        "ON telegram_miniapp_sessions(user_id)"
    )
    # ---- Learning / Training subsystem ------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_group_members (
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            joined_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (group_id, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_tests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            pass_score INTEGER NOT NULL DEFAULT 60,
            time_limit INTEGER DEFAULT 0,
            group_id INTEGER,
            is_public INTEGER NOT NULL DEFAULT 0,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            qtype TEXT NOT NULL DEFAULT 'single',
            options_json TEXT,
            correct_answer TEXT NOT NULL,
            points INTEGER NOT NULL DEFAULT 1
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            group_id INTEGER,
            is_public INTEGER NOT NULL DEFAULT 0,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            link_url TEXT,
            file_path TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_material_access (
            material_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            granted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (material_id, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL DEFAULT 0,
            max_score INTEGER NOT NULL DEFAULT 0,
            passed INTEGER NOT NULL DEFAULT 0,
            started_at TEXT DEFAULT CURRENT_TIMESTAMP,
            finished_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_attempt_answers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            attempt_id INTEGER NOT NULL,
            question_id INTEGER NOT NULL,
            answer TEXT,
            is_correct INTEGER NOT NULL DEFAULT 0,
            points INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_learning_attempts_user ON learning_attempts(user_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_learning_attempts_test ON learning_attempts(test_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_learning_questions_test ON learning_questions(test_id)")

    # ---- Bookmarks ---------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS bookmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            url TEXT NOT NULL,
            title TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_bookmarks_user ON bookmarks(user_id)")
    # ---- Search (FTS5) -----------------------------------------------------
    # SQLite only; on PostgreSQL the adapter cannot translate FTS5 and the
    # /search route uses LIKE with visibility filters instead.
    if not is_postgres():
        try:
            conn.execute("""
                CREATE VIRTUAL TABLE IF NOT EXISTS search_index USING fts5(
                    kind, title, body, url, tokenize='unicode61'
                )
            """)
        except Exception:
            pass

    # ---- Daily challenge ----------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_challenges (
            day TEXT PRIMARY KEY,
            expression TEXT NOT NULL,
            answer TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            day TEXT NOT NULL,
            answer TEXT,
            is_correct INTEGER NOT NULL DEFAULT 0,
            attempted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, day)
        )
    """)

    # ---- Achievements ------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS achievements (
            code TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_achievements (
            user_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            earned_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (user_id, code)
        )
    """)
    # seed
    achievements = [
        ("first_pass", "Первый сданный тест", "Сдать первый тест"),
        ("perfect_score", "Идеальный результат", "Набрать 100% за тест"),
        ("test_master_5", "5 успешных тестов", "Сдать 5 тестов"),
        ("test_master_10", "10 успешных тестов", "Сдать 10 тестов"),
        ("daily_first", "Первая ежедневная задача", "Решить ежедневную задачу"),
        ("streak_3", "Серия 3 дня", "Решить ежедневные задачи 3 дня подряд"),
        ("streak_7", "Серия 7 дней", "Решить ежедневные задачи 7 дней подряд"),
        ("first_material", "Первый материал", "Открыть учебный материал"),
        ("commenter", "Комментатор", "Оставить комментарий к материалу"),
        ("matrix_master", "Матричный мастер", "Решить тест по линейной алгебре"),
        ("calculus_wiz", "Мастер анализа", "Решить тест по математическому анализу"),
        ("geometry_pro", "Геометр", "Решить тест по геометрии"),
        ("probability_ace", "Ас вероятности", "Решить тест по вероятности"),
        ("numerical_ninja", "Численный ниндзя", "Решить тест по численным методам"),
        ("hard_solver", "Решатель сложного", "Сдать тест высокой сложности"),
        ("no_hints", "Без подсказок", "Сдать тест без использования подсказок"),
        ("speedster", "Спринтер", "Сдать тест быстрее лимита"),
        ("path_first", "Первое задание пути", "Решить первое задание тренажёра"),
        ("path_ten", "Десять заданий", "Решить 10 заданий тренажёра"),
        ("path_level_3", "Продвинутый уровень", "Достичь третьего уровня сложности в теме"),
        ("path_topic_80", "Тема освоена", "Довести освоение темы до 80%"),
    ]
    _seed = list(achievements) + [
        ("certified", "Сертифицирован", "Получить сертификат"),
    ]
    _ph = ",".join("(?,?,?)" for _ in _seed)
    _params = [value for row in _seed for value in row]
    conn.execute(
        f"INSERT OR IGNORE INTO achievements (code,title,description) VALUES {_ph}",
        _params,
    )

    # ---- Migrations for learning_tests (generated tests) -------------------
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(learning_tests)").fetchall()}
        for name, ddl in [("test_type", "TEXT DEFAULT 'static'"), ("gen_count", "INTEGER DEFAULT 5"),
                          ("gen_min", "INTEGER DEFAULT 1"), ("gen_max", "INTEGER DEFAULT 20"),
                          ("gen_ops", "TEXT DEFAULT '+,-'")]:
            if name not in cols:
                conn.execute(f"ALTER TABLE learning_tests ADD COLUMN {name} {ddl}")
        acols = {row[1] for row in conn.execute("PRAGMA table_info(learning_attempt_answers)").fetchall()}
        if "question_text" not in acols:
            conn.execute("ALTER TABLE learning_attempt_answers ADD COLUMN question_text TEXT")
    except Exception:
        pass

    # ---- Migrations for learning_materials (attachments) -------------------
    try:
        mcols = {row[1] for row in conn.execute("PRAGMA table_info(learning_materials)").fetchall()}
        for name, ddl in [("link_url", "TEXT"), ("file_path", "TEXT"),
                          ("cover_path", "TEXT"), ("attachments_json", "TEXT")]:
            if name not in mcols:
                conn.execute(f"ALTER TABLE learning_materials ADD COLUMN {name} {ddl}")
    except Exception:
        pass

    try:
        qcols = {row[1] for row in conn.execute("PRAGMA table_info(learning_questions)").fetchall()}
        if "hints_json" not in qcols:
            conn.execute("ALTER TABLE learning_questions ADD COLUMN hints_json TEXT")
        acols = {row[1] for row in conn.execute("PRAGMA table_info(learning_attempt_answers)").fetchall()}
        if "used_hints" not in acols:
            conn.execute("ALTER TABLE learning_attempt_answers ADD COLUMN used_hints INTEGER DEFAULT 0")
        # make question_id nullable for generated tests
        try:
            qid_info = [r for r in conn.execute("PRAGMA table_info(learning_attempt_answers)").fetchall() if r[1] == "question_id"]
            if qid_info and qid_info[0][3] == 1:
                conn.execute("ALTER TABLE learning_attempt_answers RENAME TO learning_attempt_answers_old")
                conn.execute("""CREATE TABLE learning_attempt_answers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    attempt_id INTEGER NOT NULL,
                    question_id INTEGER,
                    answer TEXT,
                    is_correct INTEGER NOT NULL DEFAULT 0,
                    points INTEGER NOT NULL DEFAULT 0,
                    question_text TEXT,
                    used_hints INTEGER DEFAULT 0,
                    correct_answer TEXT
                )""")
                conn.execute("""INSERT INTO learning_attempt_answers (id, attempt_id, question_id, answer, is_correct, points, question_text, used_hints, correct_answer)
                    SELECT id, attempt_id, question_id, answer, is_correct, points, question_text, used_hints, NULL FROM learning_attempt_answers_old""")
                conn.execute("DROP TABLE learning_attempt_answers_old")
        except Exception:
            pass
        acols = {row[1] for row in conn.execute("PRAGMA table_info(learning_attempt_answers)").fetchall()}
        if "correct_answer" not in acols:
            conn.execute("ALTER TABLE learning_attempt_answers ADD COLUMN correct_answer TEXT")
    except Exception:
        pass

    # ---- Learning path: topics, adaptive progress, daily plan -------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learn_topic_progress (
            user_id INTEGER NOT NULL,
            topic_slug TEXT NOT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            solved INTEGER NOT NULL DEFAULT 0,
            attempts INTEGER NOT NULL DEFAULT 0,
            correct_streak INTEGER NOT NULL DEFAULT 0,
            wrong_streak INTEGER NOT NULL DEFAULT 0,
            day_streak INTEGER NOT NULL DEFAULT 0,
            last_day TEXT,
            updated_at TEXT,
            PRIMARY KEY (user_id, topic_slug)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learn_task_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            topic_slug TEXT NOT NULL,
            task_key TEXT,
            task_kind TEXT,
            difficulty INTEGER,
            is_correct INTEGER NOT NULL DEFAULT 0,
            prompt TEXT,
            answer_json TEXT,
            expected_json TEXT,
            day TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_learn_log_user_topic ON learn_task_log(user_id, topic_slug)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learn_pending (
            token TEXT PRIMARY KEY,
            user_id INTEGER NOT NULL,
            topic_slug TEXT,
            payload_json TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learn_daily (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            day TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(user_id, day)
        )
    """)

    # ---- SRS cards ---------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS srs_cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            item_key TEXT NOT NULL,
            front TEXT NOT NULL,
            back TEXT NOT NULL,
            interval INTEGER NOT NULL DEFAULT 1,
            ease REAL NOT NULL DEFAULT 2.5,
            next_review TEXT NOT NULL,
            last_review TEXT,
            UNIQUE(user_id, item_key)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_srs_user_next ON srs_cards(user_id, next_review)")

    # ---- Comments ----------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS learning_comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_comments_material ON learning_comments(material_id)")

    # ---- Audit log ---------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            action TEXT NOT NULL,
            target TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at)")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_preferences (
            user_id INTEGER PRIMARY KEY,
            data TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )

    # ---- View history ------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS view_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            url TEXT NOT NULL,
            title TEXT,
            viewed_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_view_history_user ON view_history(user_id, viewed_at)")

    # ---- Forum -------------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS forum_topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS forum_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            body TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_forum_posts_topic ON forum_posts(topic_id)")

    # ---- Forum moderation columns -----------------------------------------
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(forum_topics)").fetchall()}
        if "is_locked" not in cols:
            conn.execute("ALTER TABLE forum_topics ADD COLUMN is_locked INTEGER DEFAULT 0")
        if "is_pinned" not in cols:
            conn.execute("ALTER TABLE forum_topics ADD COLUMN is_pinned INTEGER DEFAULT 0")
    except Exception:
        pass

    # ---- Reputation --------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_reputation (
            user_id INTEGER PRIMARY KEY,
            points INTEGER NOT NULL DEFAULT 0
        )
    """)

    # ---- LMS (full) --------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_courses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            teacher_id INTEGER,
            is_public INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_modules (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            position INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            module_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            content TEXT,
            position INTEGER NOT NULL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_enrollments (
            course_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            enrolled_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (course_id, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_assignments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT,
            due_date TEXT,
            max_score INTEGER NOT NULL DEFAULT 100,
            created_by INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            assignment_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            content TEXT,
            score INTEGER,
            feedback TEXT,
            submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            graded_at TEXT,
            UNIQUE(assignment_id, user_id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            starts_at TEXT NOT NULL,
            ends_at TEXT,
            location TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS lms_certificates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            course_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            issued_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(course_id, user_id)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_lms_enrollments_user ON lms_enrollments(user_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_lms_assignments_course ON lms_assignments(course_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_lms_submissions_user ON lms_submissions(user_id)")

    # ---- Forum votes -------------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS forum_votes (
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            value INTEGER NOT NULL,
            PRIMARY KEY (post_id, user_id)
        )
    """)

    # ---- 2FA backup codes --------------------------------------------------
    conn.execute("""
        CREATE TABLE IF NOT EXISTS totp_backup_codes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            code_hash TEXT NOT NULL,
            used_at TEXT
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_backup_user ON totp_backup_codes(user_id)")
    # Login attempts (shared across workers/restarts) and avatars in DB.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bucket TEXT NOT NULL,
            key TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_login_attempts_bucket_key ON login_attempts(bucket, key, created_at)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS user_avatars (
            user_id INTEGER PRIMARY KEY,
            data BLOB NOT NULL,
            content_type TEXT NOT NULL,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
            """
    )
    conn.execute("""
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            plan TEXT NOT NULL DEFAULT 'basic',
            status TEXT NOT NULL DEFAULT 'active',
            started_at TEXT,
            expires_at TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_subscriptions_user ON subscriptions(user_id)")
    _ensure_hot_indexes(conn)
    _seed_community(conn)
    conn.commit()
    conn.close()


def create_app(config=None):
    import datetime
    import os
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    app = Flask(__name__, template_folder=os.path.join(base, "templates"), static_folder=os.path.join(base, "static"))
    app.config.from_object(config or Config)
    if not app.config.get("TESTING"):
        _mail_ok = bool(app.config.get("MAIL_SERVER"))
        if app.config.get("REQUIRE_VERIFIED_EMAIL") and not _mail_ok:
            app.logger.error("SMTP not configured (MAIL_SERVER empty) but REQUIRE_VERIFIED_EMAIL=True: email confirmation/password reset will not work")
        elif not _mail_ok:
            app.logger.warning("SMTP not configured: email confirmation/password reset emails will not be sent (set MAIL_SERVER etc.)")

    app.secret_key = app.config.get("SECRET_KEY", "dev-secret-key-change-in-prod")

    # Trim template whitespace to shrink rendered HTML and parse faster.
    app.jinja_env.trim_blocks = True
    app.jinja_env.lstrip_blocks = True
    app.jinja_env.cache_size = 500

    init_db()

    # Auto-backup on startup (once per day)
    try:
        import shutil
        db_path = get_db_path()
        backup_dir = os.path.join(os.path.dirname(db_path), "backups")
        os.makedirs(backup_dir, exist_ok=True)
        today = datetime.date.today().isoformat()
        backup_path = os.path.join(backup_dir, f"quantix_{today}.db")
        if not os.path.exists(backup_path) and os.path.exists(db_path):
            shutil.copy2(db_path, backup_path)
    except Exception:
        pass

    # Which artwork each page gets. Resolved from the route instead of a
    # ``{% block %}`` in every template, so a new page inherits its section's
    # background automatically and cannot forget to declare one.
    page_by_endpoint = {
        "main.index": "home",
        "main.search": "library",
        "main.daily": "learning",
        "main.achievements": "learning",
        "main.leaderboard": "learning",
        "main.srs": "learning",
        "main.srs_review": "learning",
        "main.lab3d": "laboratory",
        "main.view_history": "account",
        "main.clear_view_history": "account",
        "main.settings": "account",
        "main.subscription": "account",
        "auth.profile": "account",
        "auth.users_list": "account",
        "auth.user_profile": "account",
    }
    page_by_blueprint = {
        "library": "library",
        "laboratory": "laboratory",
        "learning": "learning",
        "lms": "lms",
        "forum": "forum",
        "account": "account",
        "bookmarks": "account",
        "auth": "auth",
    }

    def resolve_page():
        endpoint = request.endpoint or ""
        if endpoint in page_by_endpoint:
            return page_by_endpoint[endpoint]
        blueprint = endpoint.split(".")[0] if "." in endpoint else ""
        return page_by_blueprint.get(blueprint, "other")

    @app.context_processor
    def inject_globals():
        # Personalization lives on the account, so every rendered page carries
        # the saved copy. preferences.js applies it before the first paint.
        qx_prefs = None
        if g.get("user"):
            # One preferences SELECT per request, even if a template (or an
            # error handler rendering a second template) asks twice.
            if not g.get("_qx_prefs_loaded"):
                g._qx_prefs_loaded = True
                from app.services.preferences import load as load_preferences

                try:
                    stored, revision = load_preferences(g.user["id"])
                    g._qx_prefs_cached = {
                        "preferences": stored,
                        "rev": revision,
                        "userId": g.user["id"],
                    }
                except Exception:
                    g._qx_prefs_cached = None
                    app.logger.debug("preferences preload failed", exc_info=True)
            qx_prefs = g.get("_qx_prefs_cached")
        # Whether the signed-in user may open the learning section. Admins
        # and coders always have access; everyone else needs an active
        # subscription. Anonymous visitors get False.
        qx_learning_access = False
        _u = g.get("user")
        if _u:
            if _u.get("role") in ("admin", "coder", "teacher"):
                qx_learning_access = True
            else:
                until = _u.get("subscription_until")
                if until:
                    try:
                        from datetime import datetime as _dt

                        dt = _dt.fromisoformat(str(until).replace(" ", "T"))
                        qx_learning_access = dt >= _dt.now()
                    except Exception:
                        qx_learning_access = bool(until)
        return {
            "now": datetime.datetime.now(),
            "csrf_token": get_csrf_token(),
            "qx_page": resolve_page(),
            "qx_prefs": qx_prefs,
            "qx_learning_access": qx_learning_access,
        }

    @app.template_filter("fmt_num")
    def fmt_num(value):
        """Readable numbers in visual task grids: 3.0 -> 3, 0.25 -> 0,25."""
        if value is None or value == "":
            return "—"
        try:
            number = float(value)
        except (TypeError, ValueError):
            return value
        if abs(number - round(number)) < 1e-9:
            return str(int(round(number)))
        return f"{number:.4f}".rstrip("0").rstrip(".").replace(".", ",")

    @app.template_filter("fmt_dt")
    def fmt_dt(value, length=16, empty="\u2014"):
        """Format a date that can be a datetime object (PostgreSQL) or a string (SQLite).

        fmt_dt(v) -> "2026-12-11 16:24"; fmt_dt(v, 10) -> "2026-12-11";
        fmt_dt(v, 16, "не входил") -> empty fallback for missing values.
        """
        if value is None or value == "":
            return empty
        text = str(value).replace("T", " ")
        return text[: int(length)] if length else text

    @app.template_filter("json_for_script")
    def json_for_script(value):
        """Serialize a stored JSON string for embedding in an inline <script>.

        Raw ``|safe`` output let a value containing ``</script>`` break out of
        the tag. Re-parsing and re-dumping with escaped angle brackets keeps the
        text valid JSON (``\\u003c`` is a legal escape) and inert in HTML.
        """
        import json as _json

        if isinstance(value, str):
            try:
                value = _json.loads(value)
            except ValueError:
                return Markup("null")
        if value is None:
            return Markup("null")
        dumped = _json.dumps(value, ensure_ascii=True)
        for char, escape in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026")):
            dumped = dumped.replace(char, escape)
        return Markup(dumped)

    @app.route("/health", methods=["GET"])
    def health():
        payload = {"ok": True, "status": "healthy", "service": "quantix"}
        if request.args.get("db") == "1":
            from app import db as _db_module

            payload["pool"] = _db_module.pool_stats()
            try:
                conn = _db_module.connect(timeout=5)
                try:
                    conn.execute("SELECT 1").fetchone()
                finally:
                    conn.close()
                payload["db"] = "ok"
            except Exception as exc:
                payload["ok"] = False
                payload["status"] = "degraded"
                payload["db"] = "error"
                payload["error"] = type(exc).__name__
                payload["detail"] = str(exc)[:160]
        return jsonify(payload)

    @app.route("/favicon.ico")
    @app.route("/favicon.png")
    @app.route("/apple-touch-icon.png")
    def favicon():
        try:
            return send_from_directory(app.static_folder, "svg/logo.svg")
        except Exception:
            return jsonify({"error": "not found"}), 404

    @app.route("/robots.txt")
    def robots_txt():
        return ("User-agent: *\nAllow: /\n"
                "Disallow: /api/\nDisallow: /auth/\nDisallow: /account/\nDisallow: /settings\n"
                "Disallow: /admin/\nDisallow: /_internal/\n"
                "Sitemap: https://quantixmath.site/sitemap.xml\n", 200, {"Content-Type": "text/plain; charset=utf-8"})

    @app.route("/sitemap.xml")
    def sitemap_xml():
        urls = [
            ("/", "1.0"),
            ("/library/", "0.9"),
            ("/learning/", "0.9"),
            ("/laboratory/", "0.9"),
        ]
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
        ]
        for path, priority in urls:
            lines.append(f"<url><loc>https://quantixmath.site{path}</loc><priority>{priority}</priority></url>")
        lines.append("</urlset>")
        return ("\n".join(lines), 200, {"Content-Type": "application/xml; charset=utf-8"})

    @app.route("/sw.js", methods=["GET"])
    def service_worker():
        """Serve the service worker from the site root.

        A worker served from /static/ would be scoped to /static/ and could
        never control page navigations. The root URL gives it scope "/".
        """
        response = send_from_directory(
            app.static_folder, "sw.js", mimetype="application/javascript"
        )
        response.headers["Service-Worker-Allowed"] = "/"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.after_request
    def add_cache_headers(response):
        if request.path.startswith("/static/"):
            response.cache_control.max_age = 31536000
            response.cache_control.public = True
            response.cache_control.immutable = True
        return response

    # Blueprints that legitimately skip the cookie-based CSRF check:
    #   "api"      — stateless calculation endpoints, they never read the
    #                session nor write to the database, so there is nothing for
    #                a cross-site request to abuse.
    #   "telegram" — Telegram webhook (verified by secret token header) and the
    #                Mini App API, which authenticates with a bearer token and
    #                applies its own double-submit check.
    csrf_exempt_blueprints = {"api", "telegram"}

    @app.before_request
    def enforce_csrf():
        # CSRF_ENABLED is on by default; the test suite switches it off so that
        # form posts stay readable, and tests/test_security.py turns it back on
        # to prove a missing or forged token is rejected.
        if not app.config.get("CSRF_ENABLED", True):
            return
        if request.method in ("GET", "HEAD", "OPTIONS", "TRACE"):
            return
        endpoint = request.endpoint or ""
        blueprint = endpoint.split(".")[0] if "." in endpoint else ""
        if blueprint in csrf_exempt_blueprints:
            return
        try:
            validate_csrf()
        except HTTPException as exc:
            if exc.code != 400:
                raise
            # An expired login form (page left open, cookie cleared, or a
            # proxy that dropped the session cookie) used to answer with a
            # bare 400 page. Restart the form with a fresh token instead.
            if request.endpoint == "auth.login" and not wants_json():
                app.logger.info("login form restarted after a stale CSRF token")
                flash("Сессия истекла. Введите номер и пароль ещё раз.", "error")
                return redirect(url_for("auth.login"))
            raise

    @app.before_request
    def load_user():
        if request.path.startswith("/static/"):
            g.user = None
            return
        user_id = session.get("user_id")
        if user_id:
            from app.models.user import User
            row = None
            try:
                # Fetch the user and their saved preferences in a single
                # round-trip so inject_globals does not need a second query.
                conn = db_connect(timeout=5)
                try:
                    row = conn.execute(
                        "SELECT u.*, p.data AS _pref_data, p.updated_at AS _pref_rev "
                        "FROM users u LEFT JOIN user_preferences p ON p.user_id = u.id "
                        "WHERE u.id = ?",
                        (int(user_id),),
                    ).fetchone()
                finally:
                    conn.close()
                user = User(row) if row else None
            except Exception:
                app.logger.debug("load_user failed", exc_info=True)
                user = None
                session.pop("user_id", None)
            if user is not None and getattr(user, "is_banned", False):
                # Banned account: drop the session silently. The admin
                # who banned them keeps their own session (different id).
                session.clear()
                user = None
            g.user = user.to_dict() if user else None
            # Keep the loaded object so routes reuse it instead of a
            # second identical SELECT (auth.profile did exactly that).
            g._current_user_obj = user
            # Preload preferences from the same row, so inject_globals
            # does not spend an extra round-trip on them.
            if user is not None and row is not None:
                try:
                    import json
                    from app.services.preferences import sanitize

                    raw = row["_pref_data"] if isinstance(row, dict) else None
                    try:
                        data = json.loads(raw or "{}")
                    except (ValueError, TypeError):
                        data = {}
                    stored = sanitize(data) if isinstance(data, dict) else {}
                    revision = row["_pref_rev"] if isinstance(row, dict) else ""
                    g._qx_prefs_loaded = True
                    g._qx_prefs_cached = {
                        "preferences": stored,
                        "rev": revision or "",
                        "userId": user.id,
                    }
                except Exception:
                    pass
        else:
            g.user = None

    @app.before_request
    def track_view():
        if request.method != "GET":
            return
        if request.path.startswith(("/static", "/api", "/health")):
            return
        if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return
        uid = session.get("user_id")
        if not uid:
            return
        # Recording a view must never sit on the request's critical path:
        # fire it off on a daemon thread so the page can be sent at once.
        # The dedup check lives inside the worker, so correctness is kept.
        path = request.path
        import threading

        def _record():
            conn = None
            try:
                conn = db_connect(timeout=5)
                conn.execute(
                    "INSERT INTO view_history (user_id, url, title, viewed_at) "
                    "SELECT ?, ?, ?, CURRENT_TIMESTAMP "
                    "WHERE COALESCE((SELECT url FROM view_history "
                    "WHERE user_id = ? ORDER BY id DESC LIMIT 1), '') <> ?",
                    (uid, path, path, uid, path),
                )
                try:
                    conn.commit()
                except Exception:
                    pass
            except Exception:
                try:
                    app.logger.debug("view history tracking failed", exc_info=True)
                except Exception:
                    pass
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

        threading.Thread(target=_record, daemon=True).start()

    app.register_blueprint(main_bp)
    app.register_blueprint(library_bp, url_prefix="/library")
    app.register_blueprint(lab_bp, url_prefix="/laboratory")
    app.register_blueprint(api_bp, url_prefix="/api")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(account_bp)
    app.register_blueprint(telegram_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(lms_bp)
    app.register_blueprint(forum_bp)
    app.register_blueprint(bookmarks_bp)

    def _wants_json():
        return wants_json()

    @app.errorhandler(404)
    def not_found(e):
        if _wants_json():
            return jsonify({"ok": False, "error": "not_found"}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(e):
        # Script-driven uploads must get a parseable answer; an HTML 413 page
        # made the cabinet report a bare "upload failed" with no reason.
        if _wants_json():
            return jsonify({"ok": False, "error": "file_too_large"}), 413
        return render_template("errors/413.html"), 413

    @app.errorhandler(500)
    def server_error(e):
        if _wants_json():
            return jsonify({"ok": False, "error": "server_error"}), 500
        return render_template("errors/500.html"), 500

    # One database connection per request for PostgreSQL. Every helper that
    # calls connect() reuses g._db_conn, so a page pays one pool checkout
    # instead of one per service function. The connection goes back to the
    # pool at teardown (and on error), never closed mid-request. SQLite
    # keeps its per-call connections; tests and the bot rely on that.
    @app.teardown_appcontext
    def _close_request_db(exc=None):
        conn = g.pop("_db_conn", None)
        if conn is not None:
            try:
                release = getattr(conn, "release", None)
                if release is not None:
                    release()
                else:
                    conn.close()
            except Exception:
                pass

    def get_request_db():
        """Return the shared per-request PostgreSQL connection."""
        return db_connect()

    app.extensions["get_request_db"] = get_request_db

    return app
