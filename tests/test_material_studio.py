"""Studio regression tests: several attachments, per-file removal, covers.

Covers the defects fixed alongside the studio UI: the request limit used to be
smaller than a legal multi-file submission, removing an attachment deleted the
file before the row was written, Cyrillic file names were mangled, and deleting
a material (teacher or admin) left its files behind in ``static/uploads``.
"""
import io
import json
import os
import sqlite3

import pytest

from app.db import get_db_path
from app.models.user import User
from app.services.uploads import MAX_MATERIAL_FILES, static_dir

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 48


@pytest.fixture()
def teacher_client(client):
    user = User.get_by_id(2)
    previous = user.role
    user.set_role("teacher")
    with client.session_transaction() as s:
        s["user_id"] = 2
    yield client
    user.set_role(previous)


def _row(mid):
    conn = sqlite3.connect(str(get_db_path()))
    conn.row_factory = sqlite3.Row
    try:
        return conn.execute("SELECT * FROM learning_materials WHERE id = ?", (mid,)).fetchone()
    finally:
        conn.close()


def _attachments(mid):
    return json.loads(_row(mid)["attachments_json"] or "[]")


def _on_disk(relative_path):
    return os.path.isfile(os.path.join(static_dir(), relative_path))


def _create(client, files=None, cover=None, title="Studio probe"):
    data = {"title": title, "content": "body"}
    if files:
        data["files"] = files
    if cover:
        data["cover"] = cover
    response = client.post("/learning/studio/create", data=data, content_type="multipart/form-data")
    assert response.status_code == 302, response.status_code
    location = response.headers["Location"]
    assert "/learning/material/" in location, location
    return int(location.rstrip("/").rsplit("/", 1)[-1])


def test_material_accepts_several_files_and_keeps_names(teacher_client):
    mid = _create(teacher_client, files=[
        (io.BytesIO(b"first"), "конспект.txt"),
        (io.BytesIO(b"second"), "slides.pdf"),
    ])
    try:
        attachments = _attachments(mid)
        assert len(attachments) == 2
        assert {a["name"] for a in attachments} == {"конспект.txt", "slides.pdf"}
        assert all(_on_disk(a["path"]) for a in attachments)
    finally:
        teacher_client.post(f"/learning/studio/{mid}/delete")


def test_removing_one_attachment_deletes_only_that_file(teacher_client):
    mid = _create(teacher_client, files=[
        (io.BytesIO(b"keep"), "keep.txt"),
        (io.BytesIO(b"drop"), "drop.txt"),
    ])
    try:
        before = _attachments(mid)
        dropped = next(a for a in before if a["name"] == "drop.txt")
        kept = next(a for a in before if a["name"] == "keep.txt")

        response = teacher_client.post(
            f"/learning/studio/{mid}/edit",
            data={"title": "Studio probe", "content": "body", "remove_attachment": dropped["path"]},
        )
        assert response.status_code == 302

        after = _attachments(mid)
        assert [a["path"] for a in after] == [kept["path"]]
        assert not _on_disk(dropped["path"])
        assert _on_disk(kept["path"])
    finally:
        teacher_client.post(f"/learning/studio/{mid}/delete")


def test_cover_can_be_removed_from_the_studio(teacher_client):
    mid = _create(teacher_client, files=[(io.BytesIO(b"body"), "note.txt")],
                  cover=(io.BytesIO(PNG), "cover.png"))
    try:
        cover_path = _row(mid)["cover_path"]
        assert cover_path and _on_disk(cover_path)

        teacher_client.post(
            f"/learning/studio/{mid}/edit",
            data={"title": "Studio probe", "content": "body", "remove_cover": "1"},
        )
        assert _row(mid)["cover_path"] is None
        assert not _on_disk(cover_path)
    finally:
        teacher_client.post(f"/learning/studio/{mid}/delete")


def test_too_many_files_is_rejected_without_storing_anything(teacher_client):
    files = [(io.BytesIO(b"x"), f"file{index}.txt") for index in range(MAX_MATERIAL_FILES + 1)]
    response = teacher_client.post(
        "/learning/studio/create",
        data={"title": "Too many", "content": "body", "files": files},
        content_type="multipart/form-data",
    )
    assert response.status_code == 302

    conn = sqlite3.connect(str(get_db_path()))
    try:
        count = conn.execute(
            "SELECT COUNT(*) FROM learning_materials WHERE title = ?", ("Too many",)
        ).fetchone()[0]
    finally:
        conn.close()
    assert count == 0


def test_deleting_a_material_removes_its_files(teacher_client, admin_client):
    mid = _create(teacher_client, files=[(io.BytesIO(b"body"), "gone.txt")],
                  cover=(io.BytesIO(PNG), "cover.png"))
    paths = [a["path"] for a in _attachments(mid)] + [_row(mid)["cover_path"]]
    assert all(_on_disk(path) for path in paths)

    response = admin_client.post(f"/learning/studio/{mid}/delete")
    assert response.status_code == 302
    assert not any(_on_disk(path) for path in paths)
