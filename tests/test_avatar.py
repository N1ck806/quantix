"""Regression tests for avatar upload in the personal cabinet.

The defects these lock in:
* MAX_CONTENT_LENGTH equalled the 2 MB file limit, so a file at the advertised
  maximum died with a raw HTML 413 before the handler could answer;
* every failure path (413, CSRF 400, expired-session 302) returned HTML, so the
  cabinet's fetch().json() threw and showed one meaningless "upload failed";
* remove_avatar kept the "?v=" cache-buster in the disk path and never deleted
  the file, orphaning it on every removal.
"""
import base64
import io
import os

import pytest
from conftest import csrf_token_for

from app.services.uploads import static_dir

# A real 1x1 transparent PNG.
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
)


def _avatars_dir():
    return os.path.join(static_dir(), "avatars")


def _padded_png(size):
    """A .png-named payload of exactly `size` bytes (server checks size, not pixels)."""
    return TINY_PNG + b"\x00" * max(0, size - len(TINY_PNG))


def _upload(client, token, payload, filename="photo.png"):
    return client.post(
        "/account/avatar",
        data={"avatar": (io.BytesIO(payload), filename)},
        content_type="multipart/form-data",
        headers={"X-CSRF-Token": token},
    )


def test_small_upload_succeeds_and_stores_file(auth_client):
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, TINY_PNG)
    assert response.status_code == 200
    body = response.get_json()
    assert body["ok"] is True and body["avatar_url"].startswith("/static/avatars/")
    name = body["avatar_url"].split("?")[0].rsplit("/", 1)[1]
    assert os.path.isfile(os.path.join(_avatars_dir(), name))


def test_upload_at_the_advertised_2mb_limit_succeeds(auth_client):
    """The headline bug: a file exactly at the promised limit used to 413."""
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, _padded_png(2 * 1024 * 1024))
    assert response.status_code == 200, response.get_data(as_text=True)[:120]
    assert response.get_json()["ok"] is True


def test_over_limit_returns_json_not_html(auth_client):
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, _padded_png(2 * 1024 * 1024 + 500_000))
    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["error"] == "file_too_large"


def test_over_transport_limit_returns_json_413(auth_client):
    token = csrf_token_for(auth_client)
    # The transport limit now covers a whole multi-file material request, so
    # derive the payload from the configured limit instead of a magic 3 MB.
    limit = auth_client.application.config["MAX_CONTENT_LENGTH"]
    response = _upload(auth_client, token, _padded_png(limit + 500_000))
    assert response.status_code == 413
    assert response.is_json, "413 must be parseable by the cabinet, not an HTML page"
    assert response.get_json()["error"] == "file_too_large"


@pytest.mark.parametrize("filename", ["photo.gif", "photo.html", "photo.svg", "noext"])
def test_wrong_type_is_rejected_with_json(auth_client, filename):
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, TINY_PNG, filename=filename)
    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["error"] == "invalid_type"


def test_missing_csrf_returns_json_400(auth_client):
    csrf_token_for(auth_client)  # token exists in session but is not sent
    response = auth_client.post(
        "/account/avatar",
        data={"avatar": (io.BytesIO(TINY_PNG), "photo.png")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["error"] == "csrf_failed"


def test_anonymous_upload_returns_json_401(app):
    with app.test_client() as anonymous:
        response = anonymous.post(
            "/account/avatar",
            data={"avatar": (io.BytesIO(TINY_PNG), "photo.png")},
            content_type="multipart/form-data",
            headers={"X-CSRF-Token": "whatever"},
        )
    assert response.status_code == 401
    assert response.is_json, "expired session must not redirect fetch() to an HTML login page"
    assert response.get_json()["error"] == "auth_required"


def test_remove_deletes_the_file_from_disk(auth_client):
    token = csrf_token_for(auth_client)
    uploaded = _upload(auth_client, token, TINY_PNG).get_json()
    name = uploaded["avatar_url"].split("?")[0].rsplit("/", 1)[1]
    path = os.path.join(_avatars_dir(), name)
    assert os.path.isfile(path)

    response = auth_client.post("/account/avatar/remove", headers={"X-CSRF-Token": token})
    assert response.status_code == 200
    assert response.get_json()["ok"] is True
    assert not os.path.exists(path), "the ?v= cache-buster used to orphan the file"


def test_switching_extension_removes_the_previous_file(auth_client):
    token = csrf_token_for(auth_client)
    first = _upload(auth_client, token, TINY_PNG, filename="a.png").get_json()
    old_name = first["avatar_url"].split("?")[0].rsplit("/", 1)[1]
    second = _upload(auth_client, token, TINY_PNG, filename="a.webp").get_json()
    new_name = second["avatar_url"].split("?")[0].rsplit("/", 1)[1]
    assert old_name != new_name
    assert not os.path.exists(os.path.join(_avatars_dir(), old_name))
    assert os.path.isfile(os.path.join(_avatars_dir(), new_name))
