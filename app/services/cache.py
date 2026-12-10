import time

_store = {}


def get(key):
    item = _store.get(key)
    if not item:
        return None
    if time.time() > item["exp"]:
        del _store[key]
        return None
    return item["val"]


def set(key, val, ttl=60):
    _store[key] = {"val": val, "exp": time.time() + ttl}


def delete(key):
    _store.pop(key, None)


def clear():
    _store.clear()