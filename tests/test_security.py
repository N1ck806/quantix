"""Regression tests for the security and correctness audit fixes.

Each test maps to a defect that existed in the project before the audit:

* admin analytics/audit/backups/backup/exports had no role check at all, so an
  anonymous visitor could download the whole database;
* the member directory exposed phone numbers without a session;
* the global CSRF switch was never reached outside ``/account``;
* material uploads accepted any extension into ``static/uploads``;
* submitting a *static* test crashed with ``UnboundLocalError`` because
  ``sess_key`` was only bound on the generated-test branch.
"""
import io
import sqlite3

import pytest
from conftest import csrf_token_for

from app import create_app
from app.services.security import CSRF_SESSION_KEY


@pytest.fixture()
def secure_app(isolated_database):
    """An application with CSRF enforcement left switched on."""
    application = create_app()
    application.config.update(TESTING=True, CSRF_ENABLED=True)
    return application


def test_anonymous_cannot_reach_any_admin_page(client):
    paths = [
        "/admin",
        "/admin/",
        "/admin/users",
        "/admin/analytics",
        "/admin/audit",
        "/admin/backups",
        "/admin/backup",
        "/admin/system",
        "/admin/groups",
        "/admin/export/users.csv",
        "/admin/export/attempts.csv",
        "/admin/export/users.xlsx",
        "/admin/export/attempts.xlsx",
    ]
    for path in paths:
        response = client.get(path)
        assert response.status_code == 403, f"{path} returned {response.status_code}"


def test_anonymous_backup_does_not_leak_database_bytes(client):
    response = client.get("/admin/backup")
    assert response.status_code == 403
    assert b"SQLite format" not in response.get_data()


def test_student_cannot_reach_admin_but_admin_can(admin_client):
    assert admin_client.get("/admin/analytics").status_code == 200
    assert admin_client.get("/admin/audit").status_code == 200
    assert admin_client.get("/admin/export/users.csv").status_code == 200


def test_student_role_is_refused_admin_pages(auth_client):
    for path in ("/admin/analytics", "/admin/backup", "/admin/export/users.csv"):
        assert auth_client.get(path).status_code == 403, path


def test_admin_exports_return_parseable_files(admin_client):
    csv_response = admin_client.get("/admin/export/attempts.csv")
    assert csv_response.status_code == 200
    header = csv_response.get_data(as_text=True).splitlines()[0]
    assert header == "user_id,last_name,first_name,role,test,score,max_score,passed,started_at"

    users_csv = admin_client.get("/admin/export/users.csv")
    assert users_csv.status_code == 200
    assert users_csv.get_data(as_text=True).startswith("id,first_name,last_name,phone,")

    for path in ("/admin/export/attempts.xlsx", "/admin/export/users.xlsx"):
        blob = admin_client.get(path).get_data()
        assert blob[:2] == b"PK", f"{path} is not an xlsx container"

    backup = admin_client.get("/admin/backup")
    assert backup.status_code == 200
    assert backup.get_data()[:15] == b"SQLite format 3"


def test_member_directory_requires_login(app, auth_client):
    # A fresh client is needed for the anonymous leg: ``auth_client`` shares the
    # module-scoped client instance and has already put a user_id in its session.
    with app.test_client() as anonymous:
        response = anonymous.get("/auth/users")
        assert response.status_code == 302
        assert "+998" not in response.get_data(as_text=True)
    assert auth_client.get("/auth/users").status_code == 200


def test_public_profile_requires_login(client):
    response = client.get("/auth/users/1")
    assert response.status_code == 302
    assert "password_hash" not in response.get_data(as_text=True)


# --------------------------------------------------------------------------
# CSRF
# --------------------------------------------------------------------------

def test_missing_csrf_token_is_rejected(secure_app):
    with secure_app.test_client() as c:
        with c.session_transaction() as s:
            s["user_id"] = 1
        assert c.post("/bookmarks/add", data={"url": "https://example.com"}).status_code == 400


def test_forged_csrf_token_is_rejected(secure_app):
    with secure_app.test_client() as c:
        with c.session_transaction() as s:
            s["user_id"] = 1
            s[CSRF_SESSION_KEY] = "real-token"
        response = c.post("/bookmarks/add", data={"csrf_token": "guessed", "url": "https://e.com"})
        assert response.status_code == 400


def test_valid_csrf_token_is_accepted(secure_app):
    with secure_app.test_client() as c:
        with c.session_transaction() as s:
            s["user_id"] = 1
        token = csrf_token_for(c)
        response = c.post(
            "/bookmarks/add", data={"csrf_token": token, "url": "https://example.com", "title": "ok"}
        )
        assert response.status_code in (200, 302)


def test_stateless_calculation_api_stays_open(client):
    """The calculation endpoints hold no session state, so they need no token."""
    response = client.post("/api/matrix/determinant", json={"matrix": "1 2\n3 4"})
    assert response.status_code == 200
    assert response.get_json()["data"]["value"] == pytest.approx(-2.0)


# --------------------------------------------------------------------------
# Uploads
# --------------------------------------------------------------------------

@pytest.fixture()
def material_admin(secure_app):
    with secure_app.test_client() as c:
        with c.session_transaction() as s:
            s["user_id"] = 3
        yield c


def _create_material(client, filename, body):
    return client.post(
        "/learning/admin/material/create",
        data={
            "csrf_token": csrf_token_for(client),
            "title": "Upload probe",
            "content": "body",
            "file": (io.BytesIO(body), filename),
        },
        content_type="multipart/form-data",
    )


def test_html_upload_is_rejected(material_admin):
    before = _material_count()
    response = _create_material(material_admin, "evil.html", b"<script>alert(1)</script>")
    assert response.status_code == 302
    assert _material_count() == before, "a material with a disallowed file was stored"
    assert not _uploads_matching(".html")


def test_path_traversal_upload_is_neutralised(material_admin):
    response = _create_material(material_admin, "../../../escape.txt", b"payload")
    assert response.status_code == 302
    import os

    from app.services.uploads import ROOT, materials_dir, static_dir

    # Nothing may appear outside the materials folder — not in the temporary
    # static root, and certainly not in the real project tree.
    assert not os.path.exists(os.path.join(static_dir(), "escape.txt"))
    assert not os.path.exists(os.path.join(ROOT, "escape.txt"))
    assert not os.path.exists(os.path.join(ROOT, "..", "escape.txt"))
    stored = _uploads_matching(".txt")
    for name in stored:
        assert "/" not in name and "\\" not in name and ".." not in name
        assert os.path.isfile(os.path.join(materials_dir(), name))


def _material_count():
    conn = sqlite3.connect(str(_db_path()))
    try:
        return conn.execute("SELECT COUNT(*) FROM learning_materials").fetchone()[0]
    finally:
        conn.close()


def _uploads_matching(extension):
    import os

    from app.services.uploads import materials_dir

    directory = materials_dir()
    if not os.path.isdir(directory):
        return []
    return [n for n in os.listdir(directory) if n.endswith(extension)]


def _db_path():
    from app.db import get_db_path

    return get_db_path()


# --------------------------------------------------------------------------
# Appearance backgrounds
# --------------------------------------------------------------------------

def test_every_background_page_has_artwork_and_css():
    """Route -> page -> artwork must not silently disconnect.

    The page name is derived from the blueprint, so renaming a blueprint or
    deleting a file would otherwise leave a section on the plain fallback with
    no signal anywhere.
    """
    import os
    import re

    from app import create_app

    css_path = os.path.join(os.path.dirname(__file__), "..", "static", "css", "backgrounds.css")
    css = open(css_path, encoding="utf-8").read()
    referenced = set(re.findall(r'url\("\.\./img/bg/([a-z]+)\.png"\)', css))
    bg_dir = os.path.join(os.path.dirname(__file__), "..", "static", "img", "bg")
    on_disk = {f[:-4] for f in os.listdir(bg_dir) if f.endswith(".png")}
    assert referenced == on_disk, f"css references {sorted(referenced)}, disk has {sorted(on_disk)}"

    app = create_app()
    app.config.update(TESTING=True, CSRF_ENABLED=False)
    pages = set()
    with app.test_client() as c:
        with c.session_transaction() as s:
            s["user_id"] = 1
        for rule in app.url_map.iter_rules():
            if "<" in rule.rule or "GET" not in rule.methods:
                continue
            try:
                html = c.get(rule.rule).get_data(as_text=True)
            except Exception:
                continue
            match = re.search(r'data-page="([a-z]+)"', html)
            if match:
                pages.add(match.group(1))
    assert "other" not in pages, f"some page resolved to no artwork: {sorted(pages)}"
    assert pages <= referenced, f"pages without artwork: {sorted(pages - referenced)}"


def test_appearance_preset_is_applied_server_side(client):
    html = client.get("/").get_data(as_text=True)
    assert 'data-preset="graphite"' in html
    assert 'class="qx-bg"' in html and "qx-bg__art" in html
    assert "css/backgrounds.css" in html
    # the manual controls replaced by presets must not come back
    for removed in ("ui-glow", "ui-bg-style", "accent-color", "ui-radius", "bg-preset"):
        assert removed not in html, f"{removed} reappeared in the markup"


# --------------------------------------------------------------------------
# Learning: static test submission used to raise UnboundLocalError
# --------------------------------------------------------------------------

def test_static_test_submission_redirects_to_result(auth_client):
    conn = sqlite3.connect(str(_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(
            "INSERT INTO learning_tests (title, description, pass_score, is_public, test_type) "
            "VALUES ('Audit static test', '', 50, 1, 'static')"
        )
        test_id = cur.lastrowid
        conn.execute(
            "INSERT INTO learning_questions (test_id, text, qtype, correct_answer, points) "
            "VALUES (?, '2 + 2?', 'single', '4', 1)",
            (test_id,),
        )
        conn.commit()
    finally:
        conn.close()

    response = auth_client.post(
        f"/learning/test/{test_id}",
        data={f"q_{_question_id(test_id)}": "4"},
    )
    assert response.status_code == 302, "submitting a static test must not 500"
    assert "/result/" in response.headers["Location"]

    attempt = _latest_attempt(test_id)
    assert attempt is not None
    score, passed = attempt
    assert score == 1 and passed == 1
    _delete_test(test_id)


def _question_id(test_id):
    conn = sqlite3.connect(str(_db_path()))
    try:
        row = conn.execute(
            "SELECT id FROM learning_questions WHERE test_id = ? ORDER BY id LIMIT 1", (test_id,)
        ).fetchone()
        return row[0]
    finally:
        conn.close()


def _latest_attempt(test_id):
    conn = sqlite3.connect(str(_db_path()))
    try:
        row = conn.execute(
            "SELECT score, passed FROM learning_attempts WHERE test_id = ? ORDER BY id DESC LIMIT 1",
            (test_id,),
        ).fetchone()
        return tuple(row) if row else None
    finally:
        conn.close()


def test_private_test_without_group_is_not_open_to_everyone(auth_client):
    conn = sqlite3.connect(str(_db_path()))
    try:
        cur = conn.execute(
            "INSERT INTO learning_tests (title, pass_score, is_public, group_id, created_by, test_type) "
            "VALUES ('Private', 50, 0, NULL, 999, 'static')"
        )
        test_id = cur.lastrowid
        conn.commit()
    finally:
        conn.close()

    response = auth_client.get(f"/learning/test/{test_id}")
    assert response.status_code == 302
    assert "test" in response.headers["Location"]
    _delete_test(test_id)


def _delete_test(test_id):
    conn = sqlite3.connect(str(_db_path()))
    try:
        conn.execute("DELETE FROM learning_questions WHERE test_id = ?", (test_id,))
        conn.execute("DELETE FROM learning_attempt_answers WHERE attempt_id IN "
                     "(SELECT id FROM learning_attempts WHERE test_id = ?)", (test_id,))
        conn.execute("DELETE FROM learning_attempts WHERE test_id = ?", (test_id,))
        conn.execute("DELETE FROM learning_tests WHERE id = ?", (test_id,))
        conn.commit()
    finally:
        conn.close()
