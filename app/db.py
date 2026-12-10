"""Single source of truth for the SQLite location and connections.

Every module used to hardcode ``instance/quantix.db``, which made it impossible
to point the application (or the test suite) at another database. Set the
``QUANTIX_DB`` environment variable to override the path.
"""

import os
import sqlite3

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_DB_PATH = os.path.join(ROOT, "instance", "quantix.db")


def get_db_path():
    """Absolute path of the active database file."""
    override = os.environ.get("QUANTIX_DB", "").strip()
    if override:
        return os.path.abspath(os.path.expanduser(override))
    return DEFAULT_DB_PATH


def connect(timeout=10, row_factory=True):
    """Open a connection to the active database.

    ``busy_timeout`` keeps the Flask worker and the Telegram bot from failing
    with "database is locked" when they write at the same time.
    """
    path = get_db_path()
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    conn = sqlite3.connect(path, timeout=timeout)
    if row_factory:
        conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000")
    return conn
