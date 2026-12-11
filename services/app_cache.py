# -*- coding: utf-8 -*-
"""Lightweight synchronous cache used by Quantix service helpers."""

from collections import OrderedDict
from app import g


class RequestCache:
    """Per-request cache keyed by string; cleared by flask.g teardown."""

    _name = '_qxcache'

    @classmethod
    def get(cls, key, default=None):
        store = getattr(g, cls._name, None)
        if not isinstance(store, dict):
            return default
        return store.get(key, default)

    @classmethod
    def set(cls, key, value):
        if not getattr(g, cls._name, None):
            g[cls._name] = {}
        g[cls._name][key] = value

    @classmethod
    def has(cls, key):
        return key in getattr(g, cls._name, {})

    @classmethod
    def clear(cls):
        g.pop(cls._name, None)


class ProcessCache:
    """Tiny process LRU for expensive synchronous results."""

    _max = 64
    _store: OrderedDict = OrderedDict()

    @classmethod
    def get(cls, key):
        return cls._store.get(key)

    @classmethod
    def set(cls, key, value, ttl=None):
        if key in cls._store:
            cls._store.move_to_end(key)
        cls._store[key] = (value, ttl)
        if len(cls._store) > cls._max:
            cls._store.popitem(last=False)

    @classmethod
    def prune(cls, ttl=None):
        now = _now()
        to_del = [k for k, v in cls._store.items() if v[1] is not None and now - v[1] > (ttl or 900)]
        for k in to_del:
            cls._store.pop(k, None)

    @classmethod
    def invalidate(cls, key=None):
        if key is None:
            cls._store.clear()
        else:
            cls._store.pop(key, None)


def _now():
    try:
        from time import monotonic as _m
        return int(_m() * 1000)
    except Exception:
        from time import time
        return int(time() * 1000)


def request_cached(key, fetch, ttl=None):
    """Return value from per-request cache if present, else fetch and cache it."""
    if RequestCache.has(key):
        return RequestCache.get(key)
    value = fetch()
    RequestCache.set(key, value)
    return value


def debounce_call(key, fetch, per_request=True):
    """If the same logical call is made again inside one request, return cached."""
    if per_request and RequestCache.has(key):
        return RequestCache.get(key)
    value = fetch()
    if per_request:
        RequestCache.set(key, value)
    return value
