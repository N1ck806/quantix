"""Tests for the admin panel."""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from conftest import csrf_token_for

from app import create_app
from app.models.user import User

ADMIN_PHONE = "+998 90 000 00 01"
USER_PHONE = "+998 90 000 00 02"
PASSWORD = "StrongPass123"


def _delete(phone):
    user = User.get_by_phone(phone)
    if user:
        User.delete(user.id)


@pytest.fixture()
def admin_client():
    app = create_app()
    app.config.update(TESTING=True, CSRF_ENABLED=False)
    _delete(ADMIN_PHONE)
    _delete(USER_PHONE)
    with app.test_client() as client:
        token = csrf_token_for(client)
        # register admin
        client.post("/auth/register", data={
            "csrf_token": token,
            "first_name": "Admin",
            "last_name": "User",
            "phone": ADMIN_PHONE,
            "password": PASSWORD,
            "password2": PASSWORD,
        })
        admin = User.get_by_phone(ADMIN_PHONE)
        admin.set_role("admin")
        client.post("/auth/login", data={"csrf_token": token, "phone": ADMIN_PHONE, "password": PASSWORD})
        # register ordinary user directly
        _delete(USER_PHONE)
        User.create("Ordinary", "User", None, USER_PHONE, PASSWORD)
        yield client
    _delete(ADMIN_PHONE)
    _delete(USER_PHONE)


def test_admin_dashboard_requires_admin(admin_client):
    # logout and login as ordinary user
    admin_client.get("/auth/logout")
    admin_client.post("/auth/login", data={"phone": USER_PHONE, "password": PASSWORD})
    response = admin_client.get("/admin")
    assert response.status_code == 403


def test_admin_dashboard_ok(admin_client):
    response = admin_client.get("/admin")
    assert response.status_code == 200
    assert "Панель управления" in response.get_data(as_text=True)


def test_admin_users_list(admin_client):
    response = admin_client.get("/admin/users")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "Ordinary" in html


def test_admin_edit_user(admin_client):
    user = User.get_by_phone(USER_PHONE)
    response = admin_client.post(f"/admin/users/{user.id}/edit", data={
        "first_name": "Changed",
        "last_name": "Name",
        "phone": USER_PHONE,
        "role": "teacher",
    })
    assert response.status_code == 302
    updated = User.get_by_id(user.id)
    assert updated.first_name == "Changed"
    assert updated.role == "teacher"


def test_admin_change_role(admin_client):
    user = User.get_by_phone(USER_PHONE)
    response = admin_client.post(f"/admin/users/{user.id}/role", data={"role": "coder"})
    assert response.status_code == 302
    assert User.get_by_id(user.id).role == "coder"


def test_admin_delete_user(admin_client):
    user = User.get_by_phone(USER_PHONE)
    response = admin_client.post(f"/admin/users/{user.id}/delete")
    assert response.status_code == 302
    assert User.get_by_phone(USER_PHONE) is None


def test_admin_system_page(admin_client):
    response = admin_client.get("/admin/system")
    assert response.status_code == 200
