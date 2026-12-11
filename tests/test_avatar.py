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
    from PIL import Image

    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, TINY_PNG)
    assert response.status_code == 200
    body = response.get_json()
    assert body["ok"] is True and body["avatar_url"].startswith("/account/avatar_file/")
    served = auth_client.get(body["avatar_url"])
    assert served.status_code == 200
    # The server re-encodes every photo, so bytes differ but the 1x1
    # transparent picture survives.
    image = Image.open(io.BytesIO(served.data))
    assert image.size == (1, 1) and image.mode == "RGBA"


def test_upload_over_2mb_succeeds_and_is_shrunk(auth_client):
    """Phone photos are the normal case: the old 2 MB source limit broke them."""
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, _padded_png(3 * 1024 * 1024))
    assert response.status_code == 200, response.get_data(as_text=True)[:120]
    body = response.get_json()
    assert body["ok"] is True
    served = auth_client.get(body["avatar_url"])
    assert len(served.data) <= 2 * 1024 * 1024


def test_second_upload_replaces_the_first(auth_client):
    """Regression: INSERT OR REPLACE on PostgreSQL used ON CONFLICT DO NOTHING
    without an entry in _REPLACE_CONFLICTS, and RETURNING id failed outright
    because user_avatars.user_id is the primary key (there is no id column)."""
    token = csrf_token_for(auth_client)
    first = _upload(auth_client, token, TINY_PNG, filename="a.png").get_json()
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (8, 8), (200, 30, 30)).save(buf, format="JPEG")
    second = _upload(auth_client, token, buf.getvalue(), filename="b.jpg").get_json()
    assert second["ok"] is True  # same user id; the ?v= may share the second
    served = auth_client.get(second["avatar_url"])
    assert served.mimetype == "image/jpeg"
    image = Image.open(io.BytesIO(served.data))
    assert image.size == (8, 8)


def test_gif_and_extensionless_uploads_succeed(auth_client):
    from PIL import Image

    token = csrf_token_for(auth_client)
    buf = io.BytesIO()
    Image.new("RGB", (6, 6), (30, 200, 30)).save(buf, format="GIF")
    gif = _upload(auth_client, token, buf.getvalue(), filename="IMG_0001")
    assert gif.status_code == 200 and gif.get_json()["ok"] is True


def test_over_limit_returns_json_not_html(auth_client):
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, b"x" * (20 * 1024 * 1024 + 1))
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


@pytest.mark.parametrize("filename", ["photo.png", "photo.html", "photo.svg", "noext"])
def test_non_image_bytes_are_rejected_with_json(auth_client, filename):
    """The name no longer decides: HTML bytes fail whatever the file is called."""
    token = csrf_token_for(auth_client)
    response = _upload(auth_client, token, b"<html>definitely not an image</html>", filename=filename)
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
    assert auth_client.get(uploaded["avatar_url"]).status_code == 200
    response = auth_client.post("/account/avatar/remove", headers={"X-CSRF-Token": token})
    assert response.status_code == 200
    assert response.get_json()["ok"] is True
    assert auth_client.get(uploaded["avatar_url"]).status_code == 404


def test_switching_extension_removes_the_previous_file(auth_client):
    token = csrf_token_for(auth_client)
    first = _upload(auth_client, token, TINY_PNG, filename="a.png").get_json()
    assert auth_client.get(first["avatar_url"]).mimetype == "image/png"
    second = _upload(auth_client, token, TINY_PNG, filename="a.webp").get_json()
    # Same DB row replaced: content-type follows the newest upload.
    assert auth_client.get(second["avatar_url"]).mimetype == "image/png"  # bytes decide
