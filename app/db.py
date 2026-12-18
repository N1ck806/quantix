"""Database access for Quantix: SQLite locally, PostgreSQL in production.

The rest of the application talks to the database through ``connect()``
and writes SQL with sqlite3-style ``?`` placeholders. This module is the
single place that knows which engine is active:

* No ``DATABASE_URL`` -> the local SQLite file (``QUANTIX_DB`` override,
  default ``instance/quantix.db``). This is what the test suite uses.
* ``DATABASE_URL`` set (e.g. the Supabase connection string) -> PostgreSQL
  via psycopg. The wrapper below translates the sqlite-style SQL the call
  sites use (``?`` placeholders, ``INSERT OR IGNORE``/``OR REPLACE``,
  scalar ``MAX(0, ...)``, ``PRAGMA table_info``,
  ``INTEGER PRIMARY KEY AUTOINCREMENT``, ``cur.lastrowid``,
  ``date(col)``) so those modules keep working unchanged on both engines.
"""

import os
import re
import sqlite3
import threading

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_DB_PATH = os.path.join(ROOT, "instance", "quantix.db")


class IntegrityError(sqlite3.IntegrityError):
    """Constraint violation on either engine.

    Subclassing ``sqlite3.IntegrityError`` keeps the existing
    ``except sqlite3.IntegrityError`` call sites working when the active
    engine is PostgreSQL.
    """


def get_database_url():
    """The active PostgreSQL URL, or '' when the app runs on SQLite."""
    return os.environ.get("DATABASE_URL", "").strip()


def is_postgres():
    return get_database_url().lower().startswith(("postgres://", "postgresql://"))


def get_db_path():
    """Absolute path of the local SQLite file (used on SQLite only)."""
    override = os.environ.get("QUANTIX_DB", "").strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))
    return DEFAULT_DB_PATH


# ---------------------------------------------------------------------------
# SQL translation: sqlite dialect -> PostgreSQL
# ---------------------------------------------------------------------------

def _to_pg_placeholders(sql):
    """Convert sqlite ``?`` placeholders to psycopg ``%s``, outside quotes."""
    out = []
    i = 0
    in_single = False
    while i < len(sql):
        ch = sql[i]
        if ch == "'":
            if in_single and i + 1 < len(sql) and sql[i + 1] == "'":
                out.append("''")
                i += 2
                continue
            in_single = not in_single
            out.append(ch)
        elif ch == "?" and not in_single:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def _translate_from_sqlite(sql):
    sql = _to_pg_placeholders(sql)

    # PRAGMA table_info(t) -> a SELECT with the same (cid, name, ...) shape.
    # Restricted to the public schema: Supabase keeps its own auth.users
    # table, and information_schema would otherwise return those columns.
    def _pragma_table_info(match):
        table = match.group(1)
        return (
            "SELECT ordinal_position - 1 AS cid, column_name AS name, "
            "data_type AS type, "
            "CASE WHEN is_nullable = 'NO' THEN 1 ELSE 0 END AS \"notnull\", "
            "column_default AS dflt_value, 0 AS pk "
            f"FROM information_schema.columns WHERE table_name = '{table}' "
            "AND table_schema = 'public' "
            "ORDER BY ordinal_position"
        )

    sql = re.sub(r"PRAGMA\s+table_info\((\w+)\)", _pragma_table_info, sql, flags=re.I)

    # INSERT OR IGNORE / OR REPLACE / OR ABORT -> plain INSERT; the
    # ON CONFLICT clause is added separately in _prepare_insert.
    sql = re.sub(r"INSERT\s+OR\s+(?:IGNORE|REPLACE|ABORT|FAIL)\s+INTO",
                 "INSERT INTO", sql, flags=re.I)

    # MAX(0, expr) as a scalar clamp -> GREATEST(0, expr). Aggregates
    # MAX(col) with no comma are untouched.
    sql = re.sub(r"\bMAX\s*\(\s*0\s*,", "GREATEST(0,", sql, flags=re.I)

    # date(col) on a text column -> date(col::timestamp). date('now'...)
    # forms are not used any more (call sites pass a computed cutoff), but
    # keep the plain helpers mapped for safety.
    sql = re.sub(r"\bdate\('now'\s*,\s*'([+-]?\d+)\s*(day|days|hour|hours|minute|minutes)'\)",
                 r"(CURRENT_DATE + INTERVAL '\1 \2')", sql, flags=re.I)
    sql = re.sub(r"\bdatetime\('now'\s*,\s*'([+-]?\d+)\s*(day|days|hour|hours|minute|minutes)'\)",
                 r"((CURRENT_TIMESTAMP + INTERVAL '\1 \2')::text)", sql, flags=re.I)
    sql = re.sub(r"\bdate\('now'\)", "(CURRENT_DATE::text)", sql, flags=re.I)
    sql = re.sub(r"\bdatetime\('now'\)", "(CURRENT_TIMESTAMP::text)", sql, flags=re.I)
    sql = re.sub(r"\bdate\((\w+(?:\.\w+)?)\)", r"date(\1::timestamp)", sql, flags=re.I)

    # COLLATE NOCASE has no direct equivalent; ordering by the raw value
    # is close enough for a sort dropdown.
    sql = re.sub(r"\s+COLLATE\s+NOCASE\b", "", sql, flags=re.I)

    # BLOB -> BYTEA: PostgreSQL has no BLOB type. Without this the
    # ALTER TABLE users ADD COLUMN avatar_data BLOB in init_db fails on
    # the live database and the app cannot start at all.
    sql = re.sub(r"\bBLOB\b", "BYTEA", sql, flags=re.I)

    # AUTOINCREMENT -> identity column.
    sql = re.sub(
        r"(\w+)\s+INTEGER\s+PRIMARY\s+KEY\s+AUTOINCREMENT",
        r"\1 BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY",
        sql, flags=re.I)
    return sql


# Tables whose primary key is not an ``id`` column: no RETURNING id for them.
_NO_ID_TABLES = {
    "achievements", "user_achievements", "learning_group_members",
    "learning_material_access", "lms_enrollments", "lms_certificates",
    "telegram_bot_users", "daily_challenges", "learn_topic_progress",
    "learn_pending", "user_preferences", "user_reputation", "forum_votes",
    "quantix", "user_avatars",
}

# INSERT OR REPLACE upserts: table -> conflict columns.
_REPLACE_CONFLICTS = {
    "learn_daily": ("user_id", "day"),
    "user_avatars": ("user_id",),
}


def _prepare_insert(sql, original_sql):
    """Add the ON CONFLICT clause for INSERT OR IGNORE/REPLACE and RETURNING.

    Returns ``(final_sql, want_returning_id)``.
    """
    match = re.match(r"\s*INSERT\s+INTO\s+(\w+)\s*\(([^)]*)\)", sql, re.I)
    if not match:
        return sql, False
    table = match.group(1).lower()
    upper_original = original_sql.upper()
    final = sql

    if "INSERT OR IGNORE" in upper_original:
        final += " ON CONFLICT DO NOTHING"
    elif "INSERT OR REPLACE" in upper_original:
        conflict = _REPLACE_CONFLICTS.get(table)
        if conflict:
            columns = [c.strip() for c in match.group(2).split(",")]
            updates = ", ".join(
                f"{c} = EXCLUDED.{c}" for c in columns if c not in conflict
            )
            target = ", ".join(conflict)
            final += f" ON CONFLICT ({target}) DO UPDATE SET {updates}"
        else:
            final += " ON CONFLICT DO NOTHING"

    want_returning = (
        table not in _NO_ID_TABLES
        and not re.search(r"\bRETURNING\b", final, re.I)
    )
    if want_returning:
        final += " RETURNING id"
    return final, want_returning


_PG_INTEGRITY_ERRORS = (
    "UniqueViolation", "NotNullViolation", "ForeignKeyViolation",
    "CheckViolation",
)


def _is_conn_loss(exc):
    """True when the error means the socket died, not the query is wrong."""
    name = exc.__class__.__name__
    if name in ("OperationalError", "InterfaceError"):
        return True
    # Supabase pooler drops idle sockets; psycopg then reports them as an
    # OperationalError string we already retry on, but a bad TLS record
    # can surface with a different class name.
    text = str(exc).lower()
    return any(mark in text for mark in (
        "ssl", "eof", "broken pipe", "connection reset", "closed",
        "bad record mac", "terminating connection", "server closed",
    ))


def _reraise_as_integrity(exc):
    if exc.__class__.__name__ in _PG_INTEGRITY_ERRORS:
        raise IntegrityError(str(exc)) from exc
    raise exc


# ---------------------------------------------------------------------------
# Row / cursor wrappers so call sites written for sqlite3.Row keep working
# ---------------------------------------------------------------------------

class _Row(dict):
    """Dict-like row that also supports positional access (row[0])."""

    def __init__(self, columns, values):
        super().__init__(zip(columns, values))
        self._values = tuple(values)

    def __getitem__(self, key):
        if isinstance(key, int):
            return self._values[key]
        return super().__getitem__(key)

    def __iter__(self):
        return iter(self._values)


class _Cursor:
    """Wraps a psycopg cursor with sqlite3-compatible behaviour."""

    def __init__(self, raw_cur):
        self._cur = raw_cur
        self.lastrowid = None
        self._buffered = []  # RETURNING rows already fetched from an INSERT

    def _wrap(self, row):
        columns = [d.name for d in self._cur.description] if self._cur.description else []
        return _Row(columns, row)

    def execute(self, sql, params=()):
        try:
            self._cur.execute(_translate_from_sqlite(sql), tuple(params or ()))
        except Exception as exc:
            _reraise_as_integrity(exc)
        return self

    def executemany(self, sql, seq):
        try:
            self._cur.executemany(_translate_from_sqlite(sql),
                                  [tuple(p) for p in seq])
        except Exception as exc:
            _reraise_as_integrity(exc)
        return self

    def fetchone(self):
        if self._buffered:
            return self._buffered.pop(0)
        row = self._cur.fetchone()
        return self._wrap(row) if row is not None else None

    def fetchall(self):
        rows = self._buffered
        self._buffered = []
        rows.extend(self._wrap(r) for r in self._cur.fetchall())
        return rows

    def fetchmany(self, size=1):
        if self._buffered:
            taken, self._buffered = self._buffered[:size], self._buffered[size:]
            return taken
        return [self._wrap(r) for r in self._cur.fetchmany(size)]

    def __iter__(self):
        return iter(self.fetchall())

    @property
    def rowcount(self):
        return self._cur.rowcount

    @property
    def description(self):
        return self._cur.description


class _Connection:
    """psycopg connection wrapper with sqlite3-connection-compatible API."""

    def __init__(self, raw, conn_factory=None):
        self._raw = raw
        # Callable returning a fresh raw connection, used by _run when the
        # pooled socket died between requests. None for bare connections.
        self._conn_factory = conn_factory

    def _run_once(self, sql, params, many_seq=None):
        cur = _Cursor(self._raw.cursor())
        translated = _translate_from_sqlite(sql)
        final, want_returning = _prepare_insert(translated, sql)
        if many_seq is None:
            # prepare=False: the Supabase transaction pooler cannot keep
            # named prepared statements between clients, and psycopg
            # would otherwise prepare the RETURNING insert.
            cur._cur.execute(final, tuple(params or ()), prepare=False)
        else:
            # RETURNING is not fetched for executemany; strip it back off.
            bare = re.sub(r"\s+RETURNING\s+id\s*$", "", final, flags=re.I)
            cur._cur.executemany(bare, [tuple(p) for p in many_seq], prepare=False)
            return cur
        if want_returning:
            row = cur._cur.fetchone()
            if row is not None:
                cur.lastrowid = row[0]
                cur._buffered.append(cur._wrap(row))
        return cur

    def _run(self, sql, params, many_seq=None):
        try:
            return self._run_once(sql, params, many_seq)
        except Exception as exc:
            try:
                self._raw.rollback()
            except Exception:
                pass
            if _is_conn_loss(exc) and self._conn_factory is not None:
                # Pooled socket went stale (Supabase pooler dropped it
                # between requests: 'SSL error: unexpected eof'). Retry
                # the statement once on a fresh connection.
                fresh = self._conn_factory()
                if fresh is not None:
                    self._raw = fresh
                    return self._run_once(sql, params, many_seq)
            _reraise_as_integrity(exc)

    def execute(self, sql, params=()):
        return self._run(sql, params)

    def executemany(self, sql, seq):
        return self._run(sql, (), many_seq=seq)

    def executescript(self, script):
        cur = self._raw.cursor()
        try:
            cur.execute(_translate_from_sqlite(script))
        finally:
            cur.close()

    def commit(self):
        self._raw.commit()

    def rollback(self):
        self._raw.rollback()

    def close(self):
        self._raw.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        return False


def _pool_url():
    url = get_database_url()
    # The Supabase transaction pooler (port 6543) cannot keep prepared
    # statements alive between clients, so ask it not to prepare.
    if "statement_cache_size" not in url:
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}options=-c%20statement_cache_size%3D0"
    return url


# One process-level pool, re-used for every request. Without it each
# connect() pays a full TLS + auth handshake to Supabase (measured at
# ~1.2 s from this machine); with it the checkout is local.
_pool = None
_pool_lock = threading.Lock()


def _discard(pool, raw):
    """Drop a bad connection from a checked-out slot, via the pool.

    The connection must go back through ``putconn()``, not a direct
    close: the pool then sees the broken socket, discards it and opens
    a replacement in the same slot. Closing the socket behind the
    pool's back leaves the slot counted as live forever, and each such
    corpse quietly shrinks the pool until ``getconn`` times out.
    A closed connection is still safe to hand to ``putconn()``: the
    pool detects TransactionStatus.UNKNOWN on return and replaces it.
    """
    try:
        pool.putconn(raw)
    except Exception:
        try:
            raw.close()
        except Exception:
            pass


def _get_pool():
    global _pool
    if _pool is not None:
        return _pool
    with _pool_lock:
        if _pool is None:
            from psycopg_pool import ConnectionPool

            # min_size=1: hold one warm connection open. max_size covers
            # every gunicorn thread (2 workers x 4 threads = 8) plus the
            # fresh socket the stale-connection retry checks out.
            # Supabase transaction pooling allows many more clients than this.
            # check_connection() drops a socket that died while idle before
            # a request executes on it; short max_idle recycles connections
            # before the network middlebox can cut them silently.
            _pool = ConnectionPool(
                _pool_url(),
                min_size=1,
                max_size=8,
                timeout=5,
                max_idle=120,
                max_lifetime=1800,
                reconnect_timeout=10,
                check=ConnectionPool.check_connection,
                kwargs={
                    "autocommit": True,
                    "prepare_threshold": None,
                    "connect_timeout": 10,
                },
                open=True,
            )
    return _pool


def reset_pool():
    """Throw away the current pool and build a fresh one on next use.

    Called when the pool cannot hand out a connection in time. A pool can
    get stuck after the network drops its sockets (Supabase maintenance,
    proxy restart): every slot looks busy to the pooler while its socket
    is already dead, so every request waits for the full timeout and
    answers 500. A new pool starts clean and serves requests again.
    """
    global _pool
    with _pool_lock:
        old = _pool
        _pool = None
    if old is not None:
        try:
            old.close(timeout=0.5)
        except Exception:
            pass


def pool_stats():
    """Small, non-sensitive snapshot of the pool for health checks."""
    pool = _pool
    if pool is None:
        return {"state": "not_created"}
    try:
        stats = pool.get_stats()
    except Exception:
        return {"state": "unknown"}
    return {
        "state": "ok",
        "size": stats.get("pool_size"),
        "available": stats.get("pool_available"),
        "waiting": stats.get("requests_waiting"),
        "max": stats.get("pool_max"),
        "opened": stats.get("connections_num"),
    }


class _PooledConnection:
    """A checked-out pool connection wrapped as a _Connection.

    close() returns the connection to the pool instead of closing the
    socket, so the hundreds of ``conn.close()`` call sites keep working
    unchanged. commit()/rollback() are safe no-ops in autocommit mode;
    returning the connection also discards any leftover state.

    When ``shared`` is true the connection is the per-request one stored
    on ``flask.g``. Helpers that receive it mid-request call close() in
    their finally blocks; for the shared case close() must NOT return it
    to the pool, or the next helper gets a dead wrapper. The real return
    happens once, at teardown_appcontext (see app/__init__.py).
    """

    def __init__(self, raw, pool, shared=False):
        self._pool_ref = pool
        self._dead = False

        def _fresh():
            # Replace the stale pooled connection with a new socket.
            try:
                dead = self._inner._raw
            except Exception:
                dead = None
            try:
                fresh = pool.getconn(timeout=10)
            except Exception:
                return None
            if dead is not None and dead is not fresh:
                _discard(pool, dead)
            return fresh

        self._inner = _Connection(raw, conn_factory=_fresh)
        self._pool = pool
        self._returned = False
        self._shared = shared

    def execute(self, sql, params=()):
        return self._inner.execute(sql, params)

    def executemany(self, sql, seq):
        return self._inner.executemany(sql, seq)

    def executescript(self, script):
        return self._inner.executescript(script)

    def commit(self):
        return self._inner.commit()

    def rollback(self):
        return self._inner.rollback()

    def close(self):
        if self._shared:
            return
        if self._returned:
            return
        self._returned = True
        raw = self._inner._raw
        # Always hand the connection back to the pool, even a dead one:
        # putconn() makes the pool discard a broken socket and open a
        # replacement, so the slot is never lost. Closing the socket
        # directly would leak the slot (see _discard).
        try:
            self._pool.putconn(raw)
        except Exception:
            try:
                raw.close()
            except Exception:
                pass

    def release(self):
        """Return the connection to the pool (teardown path for shared)."""
        if self._returned:
            return
        self._returned = True
        raw = self._inner._raw
        # Same rule as close(): a dead socket goes through putconn() so
        # the pool discards it and grows a replacement instead of the
        # slot leaking forever.
        try:
            self._pool.putconn(raw)
        except Exception:
            try:
                raw.close()
            except Exception:
                pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False


def connect(timeout=5, row_factory=True):
    """Open a connection to the active database.

    With ``DATABASE_URL`` set this is a PostgreSQL (Supabase) connection.
    It runs in autocommit mode: every statement commits on its own, so a
    failed statement cannot roll back earlier writes, and no transaction
    is held open across requests. Handlers that call ``conn.commit()``
    keep working — in autocommit it is a no-op.
    Connections come from a process-level pool (see ``_get_pool``), so
    repeat requests do not pay a new TLS handshake each time.
    Otherwise it is the local SQLite file. ``row_factory`` is accepted
    for compatibility — PostgreSQL rows are always dict-like.
    """
    url = get_database_url()
    if url.lower().startswith(("postgres://", "postgresql://")):
        # Inside a request, reuse the single connection that the request
        # already opened (see app/__init__.py). Flask's ``g`` is
        # app-context local, so a plain module global would leak
        # connections across threads. The setup is explicit: the first
        # connect() inside a request registers the checkout as shared so
        # helper close() calls do not hand it back early; teardown
        # releases it once via release().
        pooled = None
        shared = False
        try:
            from flask import g, has_app_context

            if has_app_context():
                cached = g.get("_db_conn")
                if cached is not None:
                    return cached
                shared = True
        except Exception:
            pass
        pool = _get_pool()
        try:
            raw = pool.getconn(timeout=timeout)
        except Exception as exc:
            # Pool momentarily empty (busy second, or a stale socket being
            # replaced): wait once more instead of failing the request.
            # Only a timeout is retried; real errors (bad URL, auth) raise.
            if exc.__class__.__name__ != "PoolTimeout":
                raise
            # Still nothing: the pool is wedged. Replace it and retry once
            # on a clean pool, so requests recover without a restart.
            reset_pool()
            pool = _get_pool()
            raw = pool.getconn(timeout=10)
        pooled = _PooledConnection(raw, pool, shared=shared)
        if shared:
            try:
                g._db_conn = pooled
            except Exception:
                pass
        return pooled

    path = get_db_path()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    # ``timeout`` already sets SQLite's busy timeout (seconds -> ms), so the
    # extra PRAGMA round-trip on every connection is avoided.
    conn = sqlite3.connect(path, timeout=max(timeout, 10))
    if row_factory:
        conn.row_factory = sqlite3.Row
    return conn
