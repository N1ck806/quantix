"""Safe saving of material attachments and cover images.

Uploads land inside ``static/uploads`` and are therefore served back with the
content type Flask derives from the extension. Without a whitelist an attacker
could store a ``.html`` or ``.svg`` file and have it execute in the site's
origin, so only documents and images that cannot script are accepted.
"""
import os
import uuid

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PUBLIC_PREFIX = "uploads/materials/"
COVER_PREFIX = "uploads/covers/"

ALLOWED_EXTENSIONS = {
    ".txt", ".md", ".csv", ".pdf",
    ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".doc", ".docx", ".xls", ".xlsx",
}
ALLOWED_COVER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}
MAX_UPLOAD_BYTES = 2 * 1024 * 1024
MAX_COVER_BYTES = 4 * 1024 * 1024
# One material rarely needs more; the cap keeps a single request from filling
# the disk and keeps the studio list readable.
MAX_MATERIAL_FILES = 12
# One material rarely needs more; the cap keeps a single request from filling
# the disk and keeps the studio list readable.
MAX_MATERIAL_FILES = 12


def static_dir():
    """Root of the folder served as ``/static``.

    ``QUANTIX_UPLOADS`` redirects it; the test suite uses that so running
    pytest never writes into the project's real ``static/`` directory.
    """
    override = os.environ.get("QUANTIX_UPLOADS", "").strip()
    return os.path.abspath(override) if override else os.path.join(ROOT, "static")


def materials_dir():
    return os.path.join(static_dir(), "uploads", "materials")


def covers_dir():
    return os.path.join(static_dir(), "uploads", "covers")


class UploadError(ValueError):
    """Raised with a stable code the route can show to the user."""


def extension_of(filename):
    return os.path.splitext(filename or "")[1].lower()


def _display_name(filename):
    # Human-readable file name that keeps non-ASCII characters.
    # secure_filename is right for the stored name (a fresh uuid anyway), but it
    # strips Cyrillic, turning "конспект.pdf" into "_____.pdf" on the card. This
    # value is only rendered (escaped) by Jinja; it is never used as a path.
    name = os.path.basename((filename or "").replace(os.sep, "/")).strip()
    name = " ".join(name.split())
    return name[:120] or "файл"


def _save(file_storage, allowed, max_bytes, target_dir, prefix):
    if file_storage is None or not (file_storage.filename or "").strip():
        return None

    # The extension comes from the original name (path stripped): a traversal
    # like "../../../evil.html" still yields ".html", and secure_filename is
    # not used because it strips non-ASCII names down to "" — which used to
    # reject every file called "конспект.txt". The stored name is a fresh uuid.
    raw_name = (file_storage.filename or "").replace(os.sep, "/")
    ext = extension_of(os.path.basename(raw_name))
    if ext not in allowed:
        raise UploadError("invalid_type")

    file_storage.seek(0, os.SEEK_END)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > max_bytes:
        raise UploadError("file_too_large")

    os.makedirs(target_dir, exist_ok=True)
    name = f"{uuid.uuid4().hex}{ext}"
    file_storage.save(os.path.join(target_dir, name))
    return prefix + name


def save_material_upload(file_storage):
    """Persist an uploaded attachment and return its path relative to static/.

    Returns ``None`` when no file was submitted. Raises :class:`UploadError`
    for a disallowed extension or an oversized file.
    """
    return _save(
        file_storage,
        ALLOWED_EXTENSIONS,
        MAX_UPLOAD_BYTES,
        materials_dir(),
        PUBLIC_PREFIX,
    )


def save_material_cover(file_storage):
    """Persist a card cover image (png/jpeg/gif/webp only)."""
    return _save(
        file_storage,
        ALLOWED_COVER_EXTENSIONS,
        MAX_COVER_BYTES,
        covers_dir(),
        COVER_PREFIX,
    )


def save_material_uploads(file_storages):
    """Persist several attachments, returning ``[{"name", "path"}]`` entries.

    Files are validated one by one; when any of them is rejected the already
    saved files are removed again so a failed submission leaves no orphans.
    """
    saved = []
    try:
        for storage in file_storages or []:
            if not storage or not (storage.filename or "").strip():
                continue
            if len(saved) >= MAX_MATERIAL_FILES:
                raise UploadError("too_many_files")
            path = save_material_upload(storage)
            if not path:
                continue
            saved.append({"name": _display_name(storage.filename), "path": path})
    except UploadError:
        for item in saved:
            delete_material_upload(item["path"])
        raise
    return saved


def _delete_under(relative_path, prefix, directory):
    if not relative_path or not relative_path.startswith(prefix):
        return
    target = os.path.normpath(os.path.join(static_dir(), relative_path))
    if not target.startswith(os.path.normpath(directory)):
        return
    try:
        os.remove(target)
    except OSError:
        pass


def delete_material_upload(relative_path):
    """Remove a previously stored attachment or cover; silent about missing files."""
    if not relative_path:
        return
    if relative_path.startswith(COVER_PREFIX):
        _delete_under(relative_path, COVER_PREFIX, covers_dir())
        return
    _delete_under(relative_path, PUBLIC_PREFIX, materials_dir())


def delete_material_cover(relative_path):
    _delete_under(relative_path, COVER_PREFIX, covers_dir())
