"""Regression tests for the sign-in flow.

The live site showed "Internal Server Error" and locked-out accounts around
the login form. These tests pin the three causes that were fixed:

* a database hiccup while updating the last-login counters turned a correct
  password into a 500 page;
* the attempt counter was keyed by address only and counted every form post,
  so five failures anywhere behind one proxy address blocked every account;
* an expired login form answered with a bare 400 page instead of a usable form.
"""
import pytest
from conftest import csrf_token_for

from app import create_app
from app.models.user import User

PASSWORD = "StrongPass123"
PHONE_A = "+998 90 777 00 01"
PHONE_B = "+998 90 777 00 02"


@pytest.fixture()
def secure_app(isolated_database):
    """An application with CSRF enforcement left switched on."""
    application = create_app()
    application.config.update(TESTING=True, CSRF_ENABLED=True)
    return application


@pytest.fixture()
def live_app(isolated_database):
    """An application with rate limiting active (TESTING is off)."""
    application = create_app()
    application.config.update(TESTING=False, CSRF_ENABLED=False)
    return application


def make_user(phone):
    user = User.get_by_phone(phone)
    if not user:
        user = User.create("Login", "Tester", None, phone, PASSWORD)
    return user


def test_successful_login_sets_the_session_and_redirects(app):
    make_user(PHONE_A)
    with app.test_client() as client:
        token = csrf_token_for(client)
        response = client.post(
            "/auth/login",
            data={"phone": PHONE_A, "password": PASSWORD, "csrf_token": token},
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/auth/profile")
        with client.session_transaction() as s:
            assert s.get("user_id") == User.get_by_phone(PHONE_A).id


def test_wrong_password_shows_the_form_not_a_server_error(app):
    make_user(PHONE_A)
    with app.test_client() as client:
        token = csrf_token_for(client)
        response = client.post(
            "/auth/login",
            data={"phone": PHONE_A, "password": "wrong-password", "csrf_token": token},
        )
    assert response.status_code == 200
    assert "Неверный номер или пароль" in response.get_data(as_text=True)


def test_last_login_write_failure_does_not_block_the_login(app, monkeypatch):
    make_user(PHONE_B)

    def boom(self):
        raise RuntimeError("database went away")

    monkeypatch.setattr(User, "record_login", boom)
    with app.test_client() as client:
        token = csrf_token_for(client)
        response = client.post(
            "/auth/login",
            data={"phone": PHONE_B, "password": PASSWORD, "csrf_token": token},
        )
        assert response.status_code == 302
        with client.session_transaction() as s:
            assert s.get("user_id") == User.get_by_phone(PHONE_B).id


def test_database_error_on_lookup_answers_with_a_friendly_message(secure_app, monkeypatch):
    def boom(phone, password):
        raise RuntimeError("pool timeout")

    monkeypatch.setattr(User, "authenticate", staticmethod(boom))
    with secure_app.test_client() as client:
        token = csrf_token_for(client)
        response = client.post(
            "/auth/login",
            data={"phone": PHONE_A, "password": PASSWORD, "csrf_token": token},
        )
    assert response.status_code == 200
    assert "Сервис временно недоступен" in response.get_data(as_text=True)


def test_shared_address_limit_only_counts_failures(live_app):
    # Five failures for account A from this address...
    for _ in range(5):
        with live_app.test_client() as client:
            client.post("/auth/login", data={"phone": PHONE_A, "password": "wrong"})
    # ...must not lock account B (or a correct password) out.
    make_user(PHONE_B)
    with live_app.test_client() as client:
        response = client.post("/auth/login", data={"phone": PHONE_B, "password": PASSWORD})
        assert response.status_code == 302, response.get_data(as_text=True)[:400]
        with client.session_transaction() as s:
            assert s.get("user_id"), "the successful login must keep its session"
    # A sixth failure for account A is still refused with the form.
    with live_app.test_client() as client:
        blocked = client.post("/auth/login", data={"phone": PHONE_A, "password": "wrong"})
    assert blocked.status_code == 200
    assert "Слишком много попыток" in blocked.get_data(as_text=True)


def test_stale_login_form_restarts_instead_of_400(secure_app):
    make_user(PHONE_A)
    with secure_app.test_client() as client:
        csrf_token_for(client)
        with client.session_transaction() as s:
            s["_csrf_token"] = "a-different-token"
        response = client.post(
            "/auth/login",
            data={"phone": PHONE_A, "password": PASSWORD, "csrf_token": "stale"},
        )
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/auth/login")
