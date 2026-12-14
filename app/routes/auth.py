"""Authentication routes: register, login, logout, profile, user list."""
from flask import Blueprint, current_app, flash, g, redirect, render_template, request, session, url_for

from app.db import connect as db_connect
from app.models.user import User, normalize_phone
from app.services.account import build_profile_view

bp = Blueprint("auth", __name__)

class _RL:
    """Holder for the in-memory rate-limit buckets."""


auth_login_rl = _RL()


def _rate_limited(bucket_name, key, limit=5, window_seconds=300):
    """DB-backed attempt counter shared by login and 2FA forms.

    Returns True when caller already burned ``limit`` attempts in window.
    """
    from datetime import datetime, timedelta
    now = datetime.now()
    cutoff = (now - timedelta(seconds=window_seconds)).strftime("%Y-%m-%d %H:%M:%S")
    stamp = now.strftime("%Y-%m-%d %H:%M:%S")
    conn = None
    try:
        conn = db_connect()
        n = conn.execute("SELECT COUNT(*) AS c FROM login_attempts WHERE bucket=? AND key=? AND created_at >= ?", (bucket_name, str(key), cutoff)).fetchone()
        if (n["c"] if n else 0) >= limit:
            return True
        conn.execute("INSERT INTO login_attempts (bucket, key, created_at) VALUES (?, ?, ?)", (bucket_name, str(key), stamp))
        conn.commit()
        return False
    except Exception:
        return False
    finally:
        if conn is not None:
            conn.close()


def _login_key(ip, phone):
    """Bucket key for one account from one address.

    Keying by address alone locked every visitor out after five failures on a
    shared proxy address (Cloudflare/Render put all users behind one), so the
    account is part of the key.
    """
    return "{}|{}".format(ip or "unknown", phone or "")


def _attempts_exceeded(bucket_name, key, limit=5, window_seconds=300):
    """True when ``key`` already has ``limit`` failed attempts in the window.

    Read-only: the timer starts with the first *failed* password, not with
    every form post, so a correct login is never the one that trips the lock.
    """
    from datetime import datetime, timedelta
    cutoff = (datetime.now() - timedelta(seconds=window_seconds)).strftime("%Y-%m-%d %H:%M:%S")
    conn = None
    try:
        conn = db_connect()
        row = conn.execute(
            "SELECT COUNT(*) AS c FROM login_attempts WHERE bucket=? AND key=? AND created_at >= ?",
            (bucket_name, str(key), cutoff),
        ).fetchone()
        return (row["c"] if row else 0) >= limit
    except Exception:
        current_app.logger.debug("rate limit check failed", exc_info=True)
        return False
    finally:
        if conn is not None:
            conn.close()


def _record_failure(bucket_name, key):
    """Store one failed attempt for ``key``; a storage error never blocks login."""
    from datetime import datetime
    conn = None
    try:
        conn = db_connect()
        conn.execute(
            "INSERT INTO login_attempts (bucket, key, created_at) VALUES (?, ?, ?)",
            (bucket_name, str(key), datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()
    except Exception:
        current_app.logger.debug("rate limit write failed", exc_info=True)
    finally:
        if conn is not None:
            conn.close()


def _record_login_safely(user):
    """Update last-login counters without ever failing the sign-in itself.

    The session is already set when this runs, so a database hiccup here must
    not turn a successful login into a 500 page.
    """
    try:
        user.record_login()
    except Exception:
        current_app.logger.warning("record_login failed", exc_info=True)


def _reset_rate_limit(bucket_name, key):
    bucket = getattr(auth_login_rl, bucket_name, None)
    if bucket:
        bucket.pop(key, None)
    conn = None
    try:
        conn = db_connect()
        conn.execute("DELETE FROM login_attempts WHERE bucket=? AND key=?", (bucket_name, str(key)))
        conn.commit()
    except Exception:
        pass
    finally:
        if conn is not None:
            conn.close()


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("auth.profile"))
    if request.method == "POST":
        first_name = (request.form.get("first_name") or "").strip()
        last_name = (request.form.get("last_name") or "").strip()
        patronymic = (request.form.get("patronymic") or "").strip() or None
        phone_raw = request.form.get("phone") or ""
        password = request.form.get("password") or ""
        password2 = request.form.get("password2") or ""

        errors = []
        try:
            from app.schemas import RegisterSchema
            RegisterSchema(first_name=first_name, last_name=last_name, phone=phone_raw, password=password)
        except Exception as e:
            for err in getattr(e, "errors", lambda: [str(e)])():
                msg = err.get("msg") if isinstance(err, dict) else str(err)
                errors.append(msg)
        if not first_name:
            errors.append("Имя обязательно")
        if not last_name:
            errors.append("Фамилия обязательна")
        phone = normalize_phone(phone_raw)
        if not phone:
            errors.append("Укажите номер в формате +998 XX XXX XX XX")
        if len(password) < 8:
            errors.append("Пароль должен быть не короче 8 символов")
        if password != password2:
            errors.append("Пароли не совпадают")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("auth/register.html")

        user = User.create(first_name, last_name, patronymic, phone, password)
        if not user:
            flash("Этот номер уже зарегистрирован", "error")
            return render_template("auth/register.html")

        flash("Регистрация прошла успешно. Войдите в систему.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


def _safe_next(target):
    """Only same-site absolute paths may be used as a post-login target."""
    target = (target or "").strip()
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return None


@bp.route("/login", methods=["GET", "POST"])
def login():
    next_url = _safe_next(request.args.get("next"))
    if g.user:
        return redirect(next_url or url_for("auth.profile"))
    if next_url:
        session["post_login_next"] = next_url
    if request.method == "POST":
        ip = request.remote_addr or "unknown"
        phone_raw = request.form.get("phone") or ""
        password = request.form.get("password") or ""
        phone = normalize_phone(phone_raw)
        login_key = _login_key(ip, phone or phone_raw.strip())
        bot_username = current_app.config.get("TELEGRAM_BOT_USERNAME", "")

        if not current_app.config.get("TESTING") and _attempts_exceeded("login", login_key):
            flash("Слишком много попыток. Попробуйте позже.", "error")
            return render_template("auth/login.html", telegram_bot_username=bot_username)

        if not phone or not password:
            flash("Введите номер и пароль", "error")
            return render_template("auth/login.html", telegram_bot_username=bot_username)

        try:
            user = User.authenticate(phone, password)
        except Exception:
            # Database timeout or a dropped Supabase socket: answer with a
            # readable message instead of an "Internal Server Error" page.
            current_app.logger.exception("login: authentication query failed")
            flash("Сервис временно недоступен. Попробуйте ещё раз через минуту.", "error")
            return render_template("auth/login.html", telegram_bot_username=bot_username)

        if not user:
            _record_failure("login", login_key)
            try:
                _candidate = User.get_by_phone(phone)
            except Exception:
                _candidate = None
            if _candidate is not None and getattr(_candidate, "is_banned", False):
                flash("Аккаунт заблокирован администратором. Обратитесь в поддержку.", "error")
                return render_template("auth/login.html", telegram_bot_username=bot_username)
            flash("Неверный номер или пароль", "error")
            return render_template("auth/login.html", telegram_bot_username=bot_username)

        _reset_rate_limit("login", login_key)

        data = user.to_dict()
        if data.get("totp_enabled") and data.get("totp_secret"):
            session["pending_2fa_user_id"] = user.id
            return redirect(url_for("auth.two_factor"))

        destination = _safe_next(session.get("post_login_next"))
        session.clear()
        session["user_id"] = user.id
        session["user_phone"] = user.phone
        _record_login_safely(user)
        flash(f"Добро пожаловать, {user.full_name()}!", "success")
        return redirect(destination or url_for("auth.profile"))

    return render_template("auth/login.html", telegram_bot_username=current_app.config.get("TELEGRAM_BOT_USERNAME", ""))


@bp.route("/2fa", methods=["GET", "POST"])
def two_factor():
    uid = session.get("pending_2fa_user_id")
    if not uid:
        return redirect(url_for("auth.login"))
    from app.models.user import User
    from app.services.totp import verify, verify_backup_code
    user = User.get_by_id(int(uid))
    if not user:
        session.pop("pending_2fa_user_id", None)
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        if not current_app.config.get("TESTING") and _rate_limited("totp", str(uid)):
            flash("Слишком много попыток. Подождите несколько минут.", "error")
            return redirect(url_for("auth.login"))
        code = request.form.get("code") or ""
        data = user.to_dict()
        conn = db_connect()
        try:
            backup_ok = verify_backup_code(conn, user.id, code)
        finally:
            conn.close()
        if backup_ok or verify(data.get("totp_secret"), code):
            _reset_rate_limit("totp", str(uid))
            session.pop("pending_2fa_user_id", None)
            session.clear()
            session["user_id"] = user.id
            session["user_phone"] = user.phone
            _record_login_safely(user)
            flash(f"Добро пожаловать, {user.full_name()}!", "success")
            return redirect(url_for("auth.profile"))
        flash("Неверный код", "error")
    return render_template("auth/two_factor.html")

@bp.route("/2fa/setup", methods=["GET", "POST"])
def two_factor_setup():
    if not g.user:
        return redirect(url_for("auth.login"))
    from app.models.user import User
    from app.services.totp import generate_secret, verify
    user = User.get_by_id(g.user["id"])
    data = user.to_dict()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "enable":
            secret = request.form.get("secret") or data.get("totp_secret")
            code = request.form.get("code") or ""
            if not secret:
                secret = generate_secret()
            if verify(secret, code):
                import hashlib
                import secrets as _s

                conn = db_connect(row_factory=False)
                try:
                    conn.execute(
                        "UPDATE users SET totp_secret = ?, totp_enabled = 1 WHERE id = ?",
                        (secret, user.id),
                    )
                    # generate backup codes
                    codes = [f"{_s.token_hex(2).upper()}-{_s.token_hex(2).upper()}" for _ in range(8)]
                    for c in codes:
                        h = hashlib.sha256(c.encode()).hexdigest()
                        conn.execute("INSERT INTO totp_backup_codes (user_id, code_hash) VALUES (?,?)", (user.id, h))
                    conn.commit()
                finally:
                    conn.close()
                return render_template("auth/two_factor_setup.html", secret=secret, enabled=True, backup_codes=codes, just_enabled=True, user=g.user.get("phone") if g.user else "user")
            flash("Неверный код", "error")
            return render_template("auth/two_factor_setup.html", secret=secret)
        if action == "disable":
            conn = db_connect(row_factory=False)
            try:
                conn.execute("UPDATE users SET totp_secret = NULL, totp_enabled = 0 WHERE id = ?", (user.id,))
                conn.commit()
            finally:
                conn.close()
            flash("2FA отключена", "success")
            return redirect(url_for("auth.profile"))
    # GET
    secret = data.get("totp_secret") or generate_secret()
    return render_template("auth/two_factor_setup.html", secret=secret, enabled=bool(data.get("totp_enabled")), user=g.user.get("phone") if g.user else "user")

@bp.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из системы", "info")
    return redirect(url_for("main.index"))


@bp.route("/profile")
def profile():
    if not g.user:
        flash("Требуется вход в систему", "error")
        return redirect(url_for("auth.login"))
    # load_user already fetched this row for the current request; reusing
    # it saves a second full SELECT on the hottest page in the app.
    user = getattr(g, "_current_user_obj", None) or User.get_by_id(g.user["id"])
    if not user:
        session.clear()
        flash("Пользователь не найден", "error")
        return redirect(url_for("auth.login"))
    data = user.to_dict()
    from app.services.cabinet import build_cabinet
    cabinet = build_cabinet(user.id, data)
    # Reputation rides along in the cabinet counters query, so the
    # profile page does not spend a separate round-trip on it.
    data["reputation"] = cabinet.get("reputation", 0)
    return render_template(
        "auth/profile.html",
        user=data,
        profile=build_profile_view(data),
        cabinet=cabinet,
        is_own=True,
    )


@bp.route("/users/<int:user_id>")
def user_profile(user_id):
    # The directory exposes phone numbers, so it is for signed-in members only.
    if not g.user:
        return redirect(url_for("auth.login"))
    user = User.get_by_id(user_id)
    if not user:
        flash("Пользователь не найден", "error")
        return redirect(url_for("auth.users_list"))
    is_own = bool(g.user and g.user["id"] == user_id)
    if is_own:
        return redirect(url_for("auth.profile"))
    data = user.to_public_dict()
    from app.services.reputation import get as get_rep
    data["reputation"] = get_rep(user.id)
    return render_template(
        "auth/profile.html",
        user=data,
        profile=build_profile_view(data),
        is_own=False,
    )


@bp.route("/users")
def users_list():
    # `User.all()` carries phone numbers: keep the member directory behind login.
    if not g.user:
        return redirect(url_for("auth.login"))
    return render_template("auth/users_list.html", users=User.all())
