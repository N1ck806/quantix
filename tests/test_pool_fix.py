"""Regression test: putconn() must never be called with close=True.

psycopg_pool 3.3 putconn(conn) has no close argument. Passing it raised
TypeError, the dead connection never left the pool, and load_user died
with PoolTimeout after the pool ran dry.
"""
import os

os.environ.pop("DATABASE_URL", None)


class FakeRaw:
    def __init__(self, broken=False):
        self.closed = False
        self.broken = broken
        self.close_calls = 0

    def close(self):
        self.close_calls += 1
        self.closed = True


class FakePool:
    def __init__(self):
        self.putconn_calls = []
        self.getconn_calls = 0

    def putconn(self, conn):  # exact signature of psycopg_pool 3.3: no close kwarg
        self.putconn_calls.append(conn)

    def getconn(self, timeout=None):
        self.getconn_calls += 1
        return FakeRaw()


def test_release_discards_dead_connection():
    from app.db import _PooledConnection
    pool = FakePool()
    raw = FakeRaw(broken=True)
    pc = _PooledConnection(raw, pool, shared=True)
    pc.release()  # must not raise TypeError
    # The dead socket goes back through putconn(): the pool sees
    # TransactionStatus.UNKNOWN on return, discards it and grows a
    # replacement in the same slot. Closing the socket directly would
    # leak the slot forever - shorts the pool until getconn times out.
    assert pool.putconn_calls == [raw]
    assert raw.close_calls == 0, "the pool, not us, closes the corpse"


def test_release_returns_live_connection():
    from app.db import _PooledConnection
    pool = FakePool()
    raw = FakeRaw(broken=False)
    pc = _PooledConnection(raw, pool, shared=True)
    pc.release()
    assert pool.putconn_calls == [raw]
    assert raw.close_calls == 0


def test_close_returns_connection_once():
    from app.db import _PooledConnection
    pool = FakePool()
    raw = FakeRaw()
    pc = _PooledConnection(raw, pool, shared=False)
    pc.close()
    pc.close()
    assert pool.putconn_calls == [raw]


def test_init_db_early_exit_closes_connection():
    src = open("app/__init__.py", encoding="utf-8").read()
    start = src.index("def init_db():")
    body = src[start:start + 1200]
    assert "conn.close()" in body.split("except")[0], (
        "init_db early return must close the connection"
    )

def test_blob_translates_to_bytea():
    from app.db import _translate_from_sqlite

    assert _translate_from_sqlite("ALTER TABLE users ADD COLUMN avatar_data BLOB") ==         "ALTER TABLE users ADD COLUMN avatar_data BYTEA"
    assert "blob" not in _translate_from_sqlite(
        "CREATE TABLE user_avatars (data BLOB NOT NULL)").lower()
    assert "BLOB" not in _translate_from_sqlite(
        "CREATE TABLE user_avatars (data BLOB NOT NULL)")
