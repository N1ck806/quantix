"""Input validators."""


def require_fields(data, fields):
    missing = [f for f in fields if f not in data or data[f] is None or data[f] == ""]
    if missing:
        raise ValueError(f"missing fields: {', '.join(missing)}")


def is_number(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False
