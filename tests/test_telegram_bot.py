"""Tests for Telegram linking, mini-app auth and the mini-app API."""

import hashlib
import hmac
import json
import os
import random
import sys
import time
from urllib.parse import urlencode

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.models.user import User, get_db, normalize_phone
from app.services.telegram import (
    confirm_link_request,
    create_link_request,
    create_miniapp_session,
    get_miniapp_session,
    issue_login_token,
    revoke_miniapp_session,
    upsert_bot_user,
    verify_init_data,
)

BOT_TOKEN = "123456:quantix-test-token"
PUBLIC_BASE = "https://quantix.test"
BOT_USERNAME = "matrixs_solver_bot"


def unique_phone():
    while True:
        digits = "998" + "".join(random.choice("0123456789") for _ in range(9))
        phone = normalize_phone(digits)
        if phone and not User.get_by_phone(phone):
            return phone


def unique_chat_id():
    while True:
        chat_id = random.randint(500000000, 599999999)
        if not User.get_by_telegram_chat(chat_id):
            return chat_id


def make_init_data(chat_id, token=BOT_TOKEN, auth_date=None, username="quantix_test"):
    telegram_user = json.dumps(
        {
            "id": chat_id,
            "first_name": "Тест",
            "last_name": "Пользователь",
            "username": username,
            "language_code": "ru",
        },
        separators=(",", ":"),
        ensure_ascii=False,
    )
    pairs = {
        "auth_date": str(auth_date if auth_date is not None else int(time.time())),
        "query_id": "AAHtest",
        "user": telegram_user,
    }
    check = "\n".join(f"{key}={value}" for key, value in sorted(pairs.items()))
    secret = hmac.new(b"WebAppData", token.encode("utf-8"), hashlib.sha256).digest()
    digest = hmac.new(secret, check.encode("utf-8"), hashlib.sha256).hexdigest()
    return urlencode({**pairs, "hash": digest})


def cleanup(user_id=None, chat_id=None):
    if chat_id is not None:
        conn = get_db()
        try:
            for table in (
                "telegram_bot_users",
                "telegram_link_requests",
                "telegram_login_tokens",
                "telegram_miniapp_sessions",
            ):
                conn.execute(
                    f"DELETE FROM {table} WHERE chat_id = ?", (str(chat_id),)
                )
            conn.commit()
        finally:
            conn.close()
    if user_id is not None and User.get_by_id(user_id):
        User.delete(user_id)


@pytest.fixture()
def app():
    application = create_app()
    application.config.update(
        TESTING=True,
        TELEGRAM_BOT_TOKEN=BOT_TOKEN,
        TELEGRAM_BOT_USERNAME=BOT_USERNAME,
        PUBLIC_BASE_URL=PUBLIC_BASE,
        TELEGRAM_INITDATA_MAX_AGE=86400,
        TELEGRAM_MINIAPP_SESSION_DAYS=7,
    )
    return application


@pytest.fixture()
def client(app):
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def linked():
    phone = unique_phone()
    chat_id = unique_chat_id()
    user = User.create("Тест", "Бот", None, phone, "TempPass123", password_set=False)
    assert user
    upsert_bot_user(chat_id, chat_id, "quantix_test", "Тест", "Бот", "ru")
    nonce = create_link_request(
        chat_id, chat_id, phone, mode="link", user_id=user.id, ttl_minutes=10
    )
    assert nonce
    linked_user, error = confirm_link_request(nonce, chat_id)
    assert linked_user and not error, (linked_user, error)
    try:
        yield linked_user, chat_id
    finally:
        cleanup(user.id, chat_id)


def test_verify_init_data_signature_and_age():
    valid = make_init_data(424242)
    payload = verify_init_data(valid, BOT_TOKEN)
    assert payload is not None
    assert payload["user"]["id"] == 424242
    assert payload["user"]["first_name"] == "Тест"

    assert verify_init_data(valid, "another-token") is None
    assert verify_init_data("", BOT_TOKEN) is None
    assert verify_init_data(valid + "&user=x", BOT_TOKEN) is None

    stale = make_init_data(424242, auth_date=int(time.time()) - 7200)
    assert verify_init_data(stale, BOT_TOKEN, max_age=3600) is None
    assert verify_init_data(stale, BOT_TOKEN, max_age=86400) is not None


def test_phone_link_confirmation(linked):
    user, chat_id = linked
    assert user.telegram_chat_id == str(chat_id)
    assert user.telegram_phone_verified_at
    assert User.get_by_telegram_chat(chat_id).id == user.id

    # A request cannot be confirmed twice.
    nonce = create_link_request(
        chat_id, chat_id, user.phone, mode="link", user_id=user.id, ttl_minutes=10
    )
    assert nonce
    confirmed, error = confirm_link_request(nonce, chat_id)
    assert confirmed and not error
    again, error = confirm_link_request(nonce, chat_id)
    assert again is None
    assert error == "already_processed"


def test_miniapp_guest_session_for_unlinked_telegram(client):
    chat_id = unique_chat_id()
    try:
        response = client.post(
            "/api/telegram/miniapp/session",
            json={"init_data": make_init_data(chat_id)},
        )
        assert response.status_code == 200
        data = response.get_json()["data"]
        assert data["linked"] is False
        assert data["telegram"]["id"] == chat_id
        assert data["bot_username"] == BOT_USERNAME
        assert "token" not in data
    finally:
        cleanup(None, chat_id)


def test_miniapp_rejects_invalid_init_data(client):
    response = client.post(
        "/api/telegram/miniapp/session",
        json={"init_data": "auth_date=1&hash=deadbeef"},
    )
    assert response.status_code == 401
    assert response.get_json()["error"] == "invalid_init_data"

    response = client.post("/api/telegram/miniapp/session", json={})
    assert response.status_code == 401
    assert response.get_json()["error"] == "init_data_required"


def test_miniapp_session_profile_password_and_logout(client, linked):
    user, chat_id = linked

    response = client.post(
        "/api/telegram/miniapp/session",
        json={"init_data": make_init_data(chat_id)},
    )
    assert response.status_code == 200
    data = response.get_json()["data"]
    assert data["linked"] is True
    assert data["profile"]["phone"] == user.phone
    token = data["token"]
    headers = {"Authorization": "Bearer " + token}

    response = client.get("/api/telegram/miniapp/me", headers=headers)
    assert response.status_code == 200
    assert response.get_json()["data"]["profile"]["id"] == user.id

    response = client.post(
        "/api/telegram/miniapp/profile",
        json={"first_name": "Мини", "last_name": "Приложение", "city": "Ташкент"},
        headers=headers,
    )
    assert response.status_code == 200
    profile = response.get_json()["data"]["profile"]
    assert profile["first_name"] == "Мини"
    assert profile["city"] == "Ташкент"

    # The first password can be set without the current one.
    response = client.post(
        "/api/telegram/miniapp/password",
        json={
            "current_password": "",
            "new_password": "StrongPass123",
            "confirm_password": "StrongPass123",
        },
        headers=headers,
    )
    assert response.status_code == 200
    assert response.get_json()["data"]["profile"]["password_set"] is True
    assert User.get_by_id(user.id).check_password("StrongPass123")

    response = client.post(
        "/api/telegram/miniapp/site-link", json={}, headers=headers
    )
    assert response.status_code == 200
    site_url = response.get_json()["data"]["url"]
    assert site_url.startswith(PUBLIC_BASE + "/telegram/login/")

    response = client.post("/api/telegram/miniapp/logout", json={}, headers=headers)
    assert response.status_code == 200
    assert response.get_json()["data"]["logged_out"] is True

    response = client.get("/api/telegram/miniapp/me", headers=headers)
    assert response.status_code == 401


def test_one_time_site_login(client, linked):
    user, chat_id = linked
    raw = issue_login_token(user.id, chat_id, purpose="site", ttl_minutes=10)

    response = client.get("/telegram/login/" + raw)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/profile")

    # The same link must not work a second time.
    response = client.get("/telegram/login/" + raw)
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")


def test_miniapp_page_has_telegram_meta(client):
    response = client.get("/telegram/app")
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    html = response.get_data(as_text=True)
    assert 'name="telegram-bot-username" content="' + BOT_USERNAME + '"' in html
    assert 'name="public-base-url" content="' + PUBLIC_BASE + '"' in html
    assert 'class="mini-shell"' in html


def test_settings_phone_block_for_unlinked_user(client):
    phone = unique_phone()
    user = User.create("Тест", "Настроек", None, phone, "TempPass123", password_set=False)
    assert user
    try:
        with client.session_transaction() as session:
            session["user_id"] = user.id
            session["user_phone"] = user.phone
        response = client.get("/settings")
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert "account-phone-link" in html
        assert f"https://t.me/{BOT_USERNAME}?start=link" in html
        assert "settings.password_not_set_note" in html
        assert 'name="current_password"' not in html
    finally:
        cleanup(user.id)


def test_settings_shows_verified_phone_for_linked_user(client, linked):
    user, _chat_id = linked
    with client.session_transaction() as session:
        session["user_id"] = user.id
        session["user_phone"] = user.phone
    response = client.get("/settings")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "account-phone-link" not in html
    assert "settings.telegram_phone_verified" in html


def test_miniapp_session_service_roundtrip(linked):
    user, chat_id = linked
    raw = create_miniapp_session(user.id, chat_id, days=1)
    stored = get_miniapp_session(raw)
    assert stored and stored["user_id"] == user.id
    revoke_miniapp_session(raw)
    assert get_miniapp_session(raw) is None
