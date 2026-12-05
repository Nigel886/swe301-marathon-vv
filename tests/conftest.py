"""Shared pytest fixtures.

Authentication is never faked through application code. Tests that need an
authenticated session use :func:`login_as`, which writes the agreed
``session["user_id"]`` key directly inside pytest; the production login flow in
``app/auth.py`` must establish the same key.
"""

import itertools
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pytest
from flask import g, session as flask_session
from flask_wtf.csrf import generate_csrf
from werkzeug.security import generate_password_hash

from app import create_app
from app.db import get_db, init_db
from app.seed import get_seeded_event, seed_mvp_data
from app.timeutil import utc_now_iso

# Explicit, obviously non-production secret used by automated tests only.
TEST_SECRET_KEY = "test-only-secret-key"

# Agreed session key holding the authenticated user id.
SESSION_USER_KEY = "user_id"

# Project-local, git-ignored root for per-test temporary directories.
_TMP_ROOT = Path(__file__).resolve().parent.parent / ".pytest_tmp"


@pytest.fixture
def tmp_path():
    """Provide an isolated temporary directory that also works on Windows.

    pytest's built-in ``tmp_path`` creates its base directory with mode 0o700.
    Some Windows sandboxed/anti-virus environments then deny the same process
    access to files inside it (``PermissionError`` / ``WinError 5``). Creating
    the directory with default permissions keeps one isolated directory per
    test without depending on the system temp folder. The root is git-ignored.
    """
    _TMP_ROOT.mkdir(parents=True, exist_ok=True)
    path = _TMP_ROOT / f"case-{uuid.uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)


@pytest.fixture
def app(tmp_path):
    """Create an isolated application instance with its own database file."""
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": TEST_SECRET_KEY,
            "DATABASE": str(tmp_path / "test.sqlite3"),
        }
    )
    with application.app_context():
        init_db()

    @application.teardown_request
    def clear_request_csrf_cache(_error):
        # The db fixture deliberately keeps an app context open. Flask-WTF
        # caches these flags on g; never let one test request authorise the
        # next request or reuse a token after login/logout clears the session.
        g.pop("csrf_token", None)
        g.pop("csrf_valid", None)

    return application


@pytest.fixture
def client(app):
    """Provide a Flask test client."""
    return app.test_client()


@pytest.fixture
def db(app):
    """Provide the application's database connection in an active app context."""
    with app.app_context():
        yield get_db()


@pytest.fixture
def seeded_event(db):
    """Seed the approved MVP configuration and return the event record."""
    seed_mvp_data(db)
    return get_seeded_event(db)


@pytest.fixture
def user_factory(db):
    """Return a factory that persists user rows for tests needing an account."""
    counter = itertools.count(1)

    def create(
        *,
        name="Test Runner",
        username=None,
        email=None,
        password="Password123",
        status="Active",
    ):
        index = next(counter)
        username = username or f"runner_{index}"
        email = email or f"runner{index}@example.test"
        cursor = db.execute(
            """
            INSERT INTO users
                (name, username, email, password_hash, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                username,
                email,
                generate_password_hash(password),
                status,
                utc_now_iso(),
            ),
        )
        return db.execute(
            "SELECT * FROM users WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()

    return create


@pytest.fixture
def login_as(client):
    """Return a test-only helper that writes the agreed session identity."""

    def login(user):
        with client.session_transaction() as test_session:
            test_session[SESSION_USER_KEY] = user["id"]
        return client

    return login


@pytest.fixture
def authenticated_client(client, user_factory, login_as):
    """Provide a client whose session is backed by a real persisted user row."""
    login_as(user_factory())
    return client


@pytest.fixture
def csrf_token(app, client):
    """Return a helper that produces a valid CSRF token for the test client."""

    def make():
        with client.session_transaction() as test_session:
            existing_raw_token = test_session.get("csrf_token")
        with app.test_request_context():
            g.pop("csrf_token", None)
            if existing_raw_token is not None:
                flask_session["csrf_token"] = existing_raw_token
            token = generate_csrf()
            raw_token = flask_session["csrf_token"]
        with client.session_transaction() as test_session:
            test_session["csrf_token"] = raw_token
        return token

    return make


@pytest.fixture
def fixed_now():
    """Return a deterministic instant inside the approved booking window."""
    return datetime(2027, 3, 1, 0, 0, tzinfo=timezone.utc)
