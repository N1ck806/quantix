"""Shared pytest fixtures.

The suite runs against a throwaway SQLite file (``QUANTIX_DB``) instead of
``instance/quantix.db``, so a test run can never read or destroy real data.
Two identities are seeded because several modules log in by numeric id:
id 1 is a plain student, id 3 is an admin/coder.
"""
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest

from app import create_app
from app.models.user import User
from app.services.security import CSRF_SESSION_KEY

TEST_PASSWORD = "StrongPass123"
STUDENT_PHONE = "+998 90 000 00 90"
TEACHER_PHONE = "+998 90 000 00 91"
ADMIN_PHONE = "+998 90 000 00 92"


def csrf_token_for(client, token="test-csrf-token"):
    """Put a known CSRF token into the client session and return it.

    Every state-changing request must carry it now that the application
    validates CSRF globally; tests pass this value as ``csrf_token``.
    """
    with client.session_transaction() as s:
        s[CSRF_SESSION_KEY] = token
    return token


@pytest.fixture(scope="session", autouse=True)
def isolated_database(tmp_path_factory):
    path = tmp_path_factory.mktemp("quantix-test-db") / "quantix.db"
    os.environ["QUANTIX_DB"] = str(path)
    # Uploads must not land in the project's real static/ folder either.
    os.environ["QUANTIX_UPLOADS"] = str(tmp_path_factory.mktemp("quantix-uploads"))
    yield path
    os.environ.pop("QUANTIX_DB", None)
    os.environ.pop("QUANTIX_UPLOADS", None)


@pytest.fixture(scope="session")
def app(isolated_database):
    application = create_app()
    # CSRF is verified by tests/test_security.py against a real token; the rest
    # of the suite switches it off so form data stays readable.
    application.config.update(TESTING=True, CSRF_ENABLED=False)
    return application


@pytest.fixture(scope="session", autouse=True)
def seeded_identities(isolated_database):
    """Create the users the suite assumes exist, with stable ids 1..3.

    This deliberately does not depend on the ``app`` fixture: some modules
    override ``app`` with a function-scoped version, and a session fixture may
    not request a function-scoped one.
    """
    from app import init_db

    init_db()
    if User.get_by_phone(STUDENT_PHONE):
        return
    User.create("Test", "Student", None, STUDENT_PHONE, TEST_PASSWORD)
    User.create("Test", "Teacher", None, TEACHER_PHONE, TEST_PASSWORD)
    admin = User.create("Test", "Admin", None, ADMIN_PHONE, TEST_PASSWORD)
    if admin:
        admin.set_role("coder")


@pytest.fixture(scope="module")
def client(app, seeded_identities):
    with app.test_client() as test_client:
        yield test_client


@pytest.fixture()
def auth_client(client):
    with client.session_transaction() as s:
        s["user_id"] = 1
    return client


@pytest.fixture()
def admin_client(client):
    with client.session_transaction() as s:
        s["user_id"] = 3
    return client


@pytest.fixture()
def csrf(client):
    """Install a known CSRF token in the client session and return it.

    Usage: ``client.post(url, data={"csrf_token": csrf(), ...})``
    """

    def _inject(token="test-csrf-token"):
        with client.session_transaction() as s:
            s[CSRF_SESSION_KEY] = token
        return token

    return _inject
