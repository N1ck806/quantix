import base64
import hashlib
import hmac
import os
import struct
import time


def generate_secret(n=20):
    return base64.b32encode(os.urandom(n)).decode("ascii").rstrip("=")


def _hotp(secret, counter, digits=6):
    key = base64.b32decode(secret + "=" * ((8 - len(secret) % 8) % 8))
    msg = struct.pack(">Q", counter)
    mac = hmac.new(key, msg, hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    code = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10 ** digits)).rjust(digits, "0")


def totp_code(secret, for_time=None, step=30, digits=6):
    if for_time is None:
        for_time = time.time()
    counter = int(for_time) // step
    return _hotp(secret, counter, digits)


def verify(secret, code, window=1, step=30, digits=6):
    if not secret or not code:
        return False
    code = code.strip()
    now = time.time()
    for w in range(-window, window + 1):
        if _hotp(secret, int(now) // step + w, digits) == code:
            return True
    return False


def verify_backup_code(conn, user_id, code):
    """Accept a one-time backup code. Matching code is marked used."""
    code = (code or "").strip().upper()
    if not code:
        return False
    digest = hashlib.sha256(code.encode()).hexdigest()
    row = conn.execute(
        "SELECT id FROM totp_backup_codes WHERE user_id=? AND code_hash=? AND used_at IS NULL",
        (user_id, digest),
    ).fetchone()
    if not row:
        return False
    conn.execute("UPDATE totp_backup_codes SET used_at=CURRENT_TIMESTAMP WHERE id=?", (row[0],))
    conn.commit()
    return True
