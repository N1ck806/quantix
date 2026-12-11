"""Personal cabinet: profile editing, email and Telegram linking."""
import io
import json
import os
import sqlite3
import time
from functools import wraps
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    request,
    send_file,
    session,
    url_for,
)
from werkzeug.exceptions import HTTPException

from app.models.user import User, expires_string, normalize_phone
from app.services.account import (
    MAX_BIO,
    MAX_CITY,
    is_future,
    normalize_birth_date,
    normalize_email,
)
from app.services.mailer import send_email
from app.services.security import (
    code_matches,
    generate_email_code,
    generate_link_code,
    hash_code,
    validate_csrf,
    wants_json,
)
from app.services.uploads import static_dir

try:
    from PIL import Image, ImageOps
except Exception:  # pragma: no cover - Pillow is a declared dependency
    Image = None
    ImageOps = None

try:  # iPhone photos (HEIC/HEIF) need this plugin; optional on other installs.
    import pillow_heif

    pillow_heif.register_heif_opener()
except Exception:
    pass

bp = Blueprint("account", __name__)


ALLOWED_AVATAR_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
# The stored avatar is tiny (see _normalize_avatar), but the source photo
# from a phone camera is routinely 3-8 MB. The old 2 MB source limit was the
# main reason uploads failed with "Не удалось загрузить аватар": the browser
# rejected almost every real camera photo before the request even started.
MAX_AVATAR_SIZE = 2 * 1024 * 1024  # 2 MB, the size of the stored copy
MAX_AVATAR_SOURCE_SIZE = 20 * 1024 * 1024  # generous input bound, still < transport
AVATAR_MAX_DIMENSION = 640
# ~8K pixels; guards Pillow against decompression-bomb images.
_MAX_IMAGE_PIXELS = 50_000_000


def _allowed_avatar(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_AVATAR_EXTENSIONS


AVATAR_CONTENT_TYPES = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
}

# Raster formats Pillow can decode. The *contents* decide, never the file
# name or the MIME type the browser guessed: phones hand us files named
# IMG_1234.HEIC, screenshots without an extension, GIFs and photos whose
# declared type is empty. Anything decodable here becomes a small
# PNG/JPEG avatar; anything else is not an image at all.
_AVATAR_SOURCE_FORMATS = {"PNG", "JPEG", "WEBP", "GIF", "BMP", "AVIF", "TIFF"}


def _normalize_avatar(data):
    """Decode any uploaded image, strip metadata, shrink it, re-encode.

    Returns ``(bytes, content_type)`` ready to store. Raises ValueError when
    the payload is not a decodable raster image. Re-encoding also removes
    EXIF/GPS data from phone photos and guarantees the stored copy fits
    MAX_AVATAR_SIZE no matter how large the source was.
    """
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as exc:
        raise ValueError("not an image") from exc
    if image.format not in _AVATAR_SOURCE_FORMATS:
        raise ValueError(f"unsupported image format: {image.format}")
    if image.width * image.height > _MAX_IMAGE_PIXELS:
        raise ValueError("image too large")

    # Animated images (GIF/WebP) become their first frame.
    if getattr(image, "n_frames", 1) > 1:
        image.seek(0)
    image = ImageOps.exif_transpose(image)
    image.thumbnail((AVATAR_MAX_DIMENSION, AVATAR_MAX_DIMENSION), Image.LANCZOS)

    has_alpha = image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    )
    if has_alpha:
        converted = image.convert("RGBA")
        out = io.BytesIO()
        converted.save(out, format="PNG", optimize=True)
        payload = out.getvalue()
        if len(payload) <= MAX_AVATAR_SIZE:
            return payload, "image/png"
        image = converted.convert("RGB")
        has_alpha = False
    else:
        image = image.convert("RGB")

    # JPEG: drop quality (then size) until the stored copy fits the limit.
    payload = b""
    for quality in (88, 80, 72, 64):
        out = io.BytesIO()
        image.save(out, format="JPEG", quality=quality, optimize=True)
        payload = out.getvalue()
        if len(payload) <= MAX_AVATAR_SIZE:
            break
        smaller = image.copy()
        smaller.thumbnail((smaller.width // 2, smaller.height // 2), Image.LANCZOS)
        image = smaller
    return payload, "image/jpeg"


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not g.user:
            # Script-driven callers (avatar upload/remove) must get a JSON 401:
            # a 302 to the login page makes fetch() parse HTML and report a
            # meaningless "upload failed" instead of "session expired".
            if wants_json():
                return jsonify({"ok": False, "error": "auth_required"}), 401
            flash("Требуется вход в систему", "error")
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped


def _validate_csrf_json():
    """CSRF check that answers JSON on the AJAX endpoints instead of HTML 400."""
    try:
        validate_csrf()
    except HTTPException as exc:
        # Only the token failure is a 400. Reading request.form on an oversized
        # body raises 413 here; swallowing it as "csrf_failed" would hide the
        # real reason from the cabinet.
        if exc.code == 400:
            return jsonify({"ok": False, "error": "csrf_failed"}), 400
        raise
    return None


def _current_user():
    return User.get_by_id(g.user["id"]) if g.user else None


def _settings_url(section):
    return url_for("main.settings") + "#" + section


def _flash_errors(errors):
    for error in errors:
        flash(error, "error")


def _code_ttl():
    return int(current_app.config.get("ACCOUNT_CODE_TTL_MINUTES", 15) or 15)


def _show_dev_codes():
    return bool(current_app.debug or current_app.config.get("ACCOUNT_SHOW_DEV_CODES"))


@bp.route("/account/profile", methods=["POST"])
@login_required
def update_profile():
    validate_csrf()
    user = _current_user()
    if not user:
        return redirect(url_for("auth.login"))

    first_name = (request.form.get("first_name") or "").strip()
    last_name = (request.form.get("last_name") or "").strip()
    patronymic = (request.form.get("patronymic") or "").strip() or None
    phone_raw = request.form.get("phone") or ""
    city = (request.form.get("city") or "").strip() or None
    bio = (request.form.get("bio") or "").strip() or None
    birth_date, birth_error = normalize_birth_date(request.form.get("birth_date"))

    errors = []
    if not first_name:
        errors.append("Имя обязательно")
    if not last_name:
        errors.append("Фамилия обязательна")
    if len(first_name) > 50 or len(last_name) > 50 or len(patronymic or "") > 50:
        errors.append("Имя, фамилия и отчество не должны быть длиннее 50 символов")
    if city and len(city) > MAX_CITY:
        errors.append(f"Город не должен быть длиннее {MAX_CITY} символов")
    if bio and len(bio) > MAX_BIO:
        errors.append(f"Текст «О себе» не должен быть длиннее {MAX_BIO} символов")
    if birth_error == "invalid":
        errors.append("Укажите корректную дату рождения")
    elif birth_error == "future":
        errors.append("Дата рождения не может быть в будущем")
    elif birth_error == "old":
        errors.append("Проверьте дату рождения")

    phone = normalize_phone(phone_raw)
    if not phone:
        errors.append("Укажите номер в формате +998 XX XXX XX XX")
    else:
        existing = User.get_by_phone(phone)
        if existing and existing.id != user.id:
            errors.append("Этот номер уже зарегистрирован")

    if errors:
        _flash_errors(errors)
        return redirect(_settings_url("account-profile"))

    try:
        user.update_profile(first_name, last_name, patronymic, phone, city, birth_date or None, bio)
    except sqlite3.IntegrityError:
        flash("Этот номер уже зарегистрирован", "error")
        return redirect(_settings_url("account-profile"))

    session["user_phone"] = phone
    flash("Профиль обновлён", "success")
    return redirect(_settings_url("account-profile"))


@bp.route("/account/password", methods=["POST"])
@login_required
def change_password():
    validate_csrf()
    user = _current_user()
    if not user:
        return redirect(url_for("auth.login"))

    current_password = request.form.get("current_password") or ""
    new_password = request.form.get("new_password") or ""
    confirm_password = request.form.get("confirm_password") or ""

    errors = []
    # Accounts created through Telegram have no known password yet, so the
    # first password can be set without the current one.
    if user.password_set and not user.check_password(current_password):
        errors.append("Текущий пароль неверен")
    if len(new_password) < 8:
        errors.append("Новый пароль должен быть не короче 8 символов")
    if new_password != confirm_password:
        errors.append("Пароли не совпадают")
    if (
        user.password_set
        and current_password
        and new_password
        and current_password == new_password
    ):
        errors.append("Новый пароль совпадает с текущим")

    if errors:
        _flash_errors(errors)
        return redirect(_settings_url("account-security"))

    user.set_password(new_password)
    # A password change is the standard reaction to a compromised account, so
    # the Mini App tokens issued earlier are revoked; otherwise a stolen
    # Telegram session keeps working after the password was rotated.
    try:
        from app.services.telegram import revoke_user_miniapp_sessions

        revoke_user_miniapp_sessions(user.id)
    except Exception:
        bp.logger.warning("could not revoke mini-app sessions", exc_info=True)
    flash("Пароль изменён", "success")
    return redirect(_settings_url("account-security"))


@bp.route("/account/email/request", methods=["POST"])
@login_required
def request_email_code():
    validate_csrf()
    user = _current_user()
    if not user:
        return redirect(url_for("auth.login"))

    email = normalize_email(request.form.get("email"))
    if not email:
        flash("Введите корректный email", "error")
        return redirect(_settings_url("account-contacts"))
    if User.email_in_use(email, exclude_id=user.id):
        flash("Этот email уже используется", "error")
        return redirect(_settings_url("account-contacts"))

    code = generate_email_code()
    user.set_pending_email(
        email,
        hash_code(code, current_app.secret_key),
        expires_string(_code_ttl()),
    )

    sent, error = send_email(
        email,
        "Quantix: подтверждение email",
        f"Код подтверждения Quantix: {code}\n\nКод действует {_code_ttl()} минут.\n"
        "Если вы не запрашивали привязку, просто проигнорируйте письмо.",
    )
    if sent:
        flash(f"Код отправлен на {email}", "success")
    elif _show_dev_codes():
        session["email_code_preview"] = code
        flash(
            f"Почтовый сервис не настроен. Код для разработки: {code}",
            "info",
        )
    else:
        user.clear_pending_email()
        current_app.logger.warning("Email confirmation could not be sent: %s", error)
        flash("Не удалось отправить письмо. Проверьте настройки почты.", "error")

    return redirect(_settings_url("account-contacts"))


@bp.route("/account/email/verify", methods=["POST"])
@login_required
def verify_email_code():
    validate_csrf()
    user = _current_user()
    if not user:
        return redirect(url_for("auth.login"))

    code = (request.form.get("code") or "").strip()
    if not user.pending_email:
        flash("Сначала укажите email и запросите код", "error")
        return redirect(_settings_url("account-contacts"))
    if not is_future(user.email_code_expires_at):
        flash("Код истёк. Запросите новый.", "error")
        return redirect(_settings_url("account-contacts"))
    if not code_matches(code, user.email_code_hash, current_app.secret_key):
        flash("Неверный или истёкший код", "error")
        return redirect(_settings_url("account-contacts"))
    if User.email_in_use(user.pending_email, exclude_id=user.id):
        flash("Этот email уже используется", "error")
        return redirect(_settings_url("account-contacts"))

    try:
        user.confirm_email(user.pending_email)
    except sqlite3.IntegrityError:
        flash("Этот email уже используется", "error")
        return redirect(_settings_url("account-contacts"))

    session.pop("email_code_preview", None)
    flash("Email успешно подтверждён", "success")
    return redirect(_settings_url("account-contacts"))


@bp.route("/account/email/cancel", methods=["POST"])
@login_required
def cancel_email_link():
    validate_csrf()
    user = _current_user()
    if user:
        user.clear_pending_email()
        session.pop("email_code_preview", None)
        flash("Привязка email отменена", "info")
    return redirect(_settings_url("account-contacts"))


@bp.route("/account/email/unlink", methods=["POST"])
@login_required
def unlink_email():
    validate_csrf()
    user = _current_user()
    if user:
        user.unlink_email()
        session.pop("email_code_preview", None)
        flash("Email отвязан", "success")
    return redirect(_settings_url("account-contacts"))


@bp.route("/account/telegram/link", methods=["POST"])
@login_required
def link_telegram():
    validate_csrf()
    user = _current_user()
    if not user:
        return redirect(url_for("auth.login"))

    if user.telegram_chat_id:
        flash("Telegram уже привязан", "info")
        return redirect(_settings_url("account-contacts"))

    code = generate_link_code()
    user.set_telegram_code(
        hash_code(code, current_app.secret_key),
        expires_string(_code_ttl()),
    )
    session["telegram_code_preview"] = code
    if current_app.config.get("TELEGRAM_BOT_USERNAME"):
        flash("Код привязки создан. Отправьте его боту.", "success")
    else:
        flash(
            "Код создан, но Telegram-бот не настроен: задайте TELEGRAM_BOT_USERNAME.",
            "info",
        )
    return redirect(_settings_url("account-contacts"))


@bp.route("/account/telegram/unlink", methods=["POST"])
@login_required
def unlink_telegram():
    validate_csrf()
    user = _current_user()
    if user:
        user.unlink_telegram()
        session.pop("telegram_code_preview", None)
        flash("Telegram отвязан", "success")
    return redirect(_settings_url("account-contacts"))


@bp.route("/account/telegram/status")
def telegram_status():
    if not g.user:
        return jsonify({"ok": False, "error": "auth_required"}), 401
    user = _current_user()
    if not user:
        return jsonify({"ok": False, "error": "auth_required"}), 401
    return jsonify(
        {
            "ok": True,
            "data": {
                "linked": bool(user.telegram_chat_id),
                "username": user.telegram_username,
                "linked_at": user.telegram_linked_at,
                "pending": bool(
                    user.telegram_link_code_hash
                    and is_future(user.telegram_link_expires_at)
                ),
            },
        }
    )


def _send_telegram_message(chat_id, text):
    token = current_app.config.get("TELEGRAM_BOT_TOKEN")
    if not token:
        return
    payload = urlencode({"chat_id": chat_id, "text": text}).encode("utf-8")
    endpoint = f"https://api.telegram.org/bot{token}/sendMessage"
    request_headers = {"Content-Type": "application/x-www-form-urlencoded"}
    try:
        urlopen(Request(endpoint, data=payload, headers=request_headers), timeout=5).read()
    except Exception as exc:  # the webhook must always answer Telegram quickly
        current_app.logger.warning("Telegram reply failed for %s: %s", chat_id, exc)


def _start_code(text):
    parts = (text or "").split()
    if len(parts) < 2:
        return None
    command = parts[0].split("@")[0].lower()
    if command not in ("/start", "/link"):
        return None
    return parts[1].strip().upper()


@bp.route("/api/telegram/webhook", methods=["POST"])
def telegram_webhook():
    expected_secret = current_app.config.get("TELEGRAM_WEBHOOK_SECRET")
    if expected_secret:
        provided = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if provided != expected_secret:
            return jsonify({"ok": False, "error": "forbidden"}), 403

    update = request.get_json(silent=True) or {}
    message = update.get("message") or {}
    text = (message.get("text") or "").strip()
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if not chat_id:
        return jsonify({"ok": True})

    username = (message.get("from") or {}).get("username") or ""
    code = _start_code(text)
    if code:
        user = User.find_by_telegram_code(hash_code(code, current_app.secret_key))
        if not user:
            _send_telegram_message(
                chat_id,
                "Код недействителен или истёк. Сгенерируйте новый код в настройках Quantix.",
            )
        elif User.telegram_chat_in_use(chat_id, exclude_id=user.id):
            _send_telegram_message(
                chat_id,
                "Этот Telegram уже привязан к другому аккаунту Quantix.",
            )
        else:
            try:
                user.link_telegram(chat_id, username)
            except sqlite3.IntegrityError:
                _send_telegram_message(
                    chat_id,
                    "Этот Telegram уже привязан к другому аккаунту Quantix.",
                )
            else:
                _send_telegram_message(
                    chat_id,
                    f"✅ Telegram привязан к Quantix, {user.first_name}.\n"
                    "Теперь уведомления и вход через бота доступны в личном кабинете.",
                )
        return jsonify({"ok": True})

    command = (text.split()[0].split("@")[0].lower() if text else "")
    if command in ("/start", "/help"):
        _send_telegram_message(
            chat_id,
            "Привет! Я бот Quantix.\n\n"
            "Чтобы привязать Telegram к аккаунту, откройте настройки Quantix → "
            "«Контакты и привязки» → «Привязать Telegram» и отправьте мне команду "
            "/start КОД.\n\n"
            "Команда /unlink отвязывает Telegram от аккаунта.",
        )
    elif command == "/unlink":
        user = User.get_by_telegram_chat(chat_id)
        if user:
            user.unlink_telegram()
            _send_telegram_message(chat_id, "Telegram отвязан от аккаунта Quantix.")
        else:
            _send_telegram_message(chat_id, "Этот Telegram ещё не привязан к Quantix.")
    else:
        _send_telegram_message(
            chat_id,
            "Отправьте /start КОД из настроек Quantix, чтобы привязать аккаунт.",
        )
    return jsonify({"ok": True})


# ============ Avatar upload ============

@bp.route("/account/avatar_file/<int:user_id>")
def avatar_file(user_id):
    from app.db import connect as _db_connect
    conn = _db_connect()
    try:
        row = conn.execute(
            "SELECT data, content_type FROM user_avatars WHERE user_id=?", (user_id,)
        ).fetchone()
    finally:
        conn.close()
    if not row:
        return ("Not found", 404)
    data, content_type = row[0], row[1]
    response = send_file(
        io.BytesIO(bytes(data)), mimetype=content_type or "application/octet-stream"
    )
    # Avatars are replaced in place under one URL, so a browser cache would
    # keep showing the previous picture after a successful upload.
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@bp.route("/account/avatar", methods=["POST"])
@login_required
def upload_avatar():
    csrf_error = _validate_csrf_json()
    if csrf_error:
        return csrf_error
    user = _current_user()
    if not user:
        return jsonify({"ok": False, "error": "auth_required"}), 401

    if "avatar" not in request.files:
        return jsonify({"ok": False, "error": "no_file"}), 400

    file = request.files["avatar"]
    if not file.filename:
        return jsonify({"ok": False, "error": "no_file"}), 400

    # Judge the bytes, not the name: camera photos arrive as .heic, .gif or
    # without an extension, and a .png name over HTML was never an image.
    raw = file.stream.read(MAX_AVATAR_SOURCE_SIZE + 1)
    if not raw:
        return jsonify({"ok": False, "error": "no_file"}), 400
    if len(raw) > MAX_AVATAR_SOURCE_SIZE:
        return jsonify({"ok": False, "error": "file_too_large"}), 400

    if Image is None:
        # Pillow missing (should not happen): fall back to the old rules.
        if not _allowed_avatar(file.filename):
            return jsonify({"ok": False, "error": "invalid_type"}), 400
        if len(raw) > MAX_AVATAR_SIZE:
            return jsonify({"ok": False, "error": "file_too_large"}), 400
        ext = file.filename.rsplit(".", 1)[1].lower() if "." in file.filename else ""
        content_type = AVATAR_CONTENT_TYPES.get(ext, file.mimetype or "image/png")
        data = raw
    else:
        try:
            data, content_type = _normalize_avatar(raw)
        except ValueError:
            return jsonify({"ok": False, "error": "invalid_type"}), 400

    # Store in DB (survives ephemeral FS on Render). One upsert, no prior
    # SELECT, so SQLite and PostgreSQL take the same single path.
    from app.db import connect as _db_connect

    avatar_url = f"/account/avatar_file/{user.id}?v={int(time.time())}"
    try:
        conn = _db_connect()
        try:
            conn.execute(
                "INSERT OR REPLACE INTO user_avatars (user_id, data, content_type) "
                "VALUES (?, ?, ?)",
                (user.id, data, content_type),
            )
            conn.commit()
        finally:
            conn.close()
        user.update_avatar(avatar_url)
    except Exception as exc:
        current_app.logger.error("Avatar save failed: %s", exc, exc_info=True)
        return jsonify({"ok": False, "error": "upload_error"}), 500

    return jsonify({"ok": True, "avatar_url": avatar_url})


@bp.route("/account/avatar/remove", methods=["POST"])
@login_required
def remove_avatar():
    csrf_error = _validate_csrf_json()
    if csrf_error:
        return csrf_error
    user = _current_user()
    if not user:
        return jsonify({"ok": False, "error": "auth_required"}), 401

    try:
        from app.db import connect as _db_connect
        conn = _db_connect()
        try:
            conn.execute("DELETE FROM user_avatars WHERE user_id=?", (user.id,))
            conn.commit()
        finally:
            conn.close()
    except Exception:
        pass
    # Legacy file cleanup (avatars uploaded before DB storage)
    if user.avatar and user.avatar.startswith("/static/avatars/"):
        try:
            relative = user.avatar.split("?", 1)[0].lstrip("/")
            if relative.startswith("static/"):
                relative = relative[len("static/"):]
            path = os.path.normpath(os.path.join(static_dir(), relative))
            allowed = os.path.normpath(os.path.join(static_dir(), "avatars"))
            if path.startswith(allowed + os.sep) and os.path.isfile(path):
                os.remove(path)
        except OSError:
            pass

    user.update_avatar(None)
    return jsonify({"ok": True})


@bp.route("/account/preferences", methods=["GET", "POST"])
@login_required
def preferences():
    """Read or replace the account's personalization, used by every device."""
    from app.services import preferences as preferences_service

    if request.method == "GET":
        data, revision = preferences_service.load(g.user["id"])
        response = jsonify({"ok": True, "preferences": data, "rev": revision})
        response.headers["Cache-Control"] = "no-store"
        return response

    error = _validate_csrf_json()
    if error:
        return error
    payload = request.get_json(silent=True)
    if payload is None:
        try:
            payload = json.loads(request.form.get("preferences") or "{}")
        except ValueError:
            payload = None
    if isinstance(payload, dict) and isinstance(payload.get("preferences"), dict):
        payload = payload["preferences"]
    if not isinstance(payload, dict):
        return jsonify({"ok": False, "error": "invalid_payload"}), 400
    data, revision = preferences_service.save(g.user["id"], payload)
    response = jsonify({"ok": True, "rev": revision, "count": len(data)})
    response.headers["Cache-Control"] = "no-store"
    return response
