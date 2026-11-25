"""Tests for configuration, secret handling and CSRF protection."""

import pytest
from flask import session
from flask_wtf.csrf import generate_csrf

from app import create_app

TEST_SECRET_KEY = "test-only-secret-key"


def test_missing_secret_key_is_rejected_at_startup(monkeypatch):
    monkeypatch.delenv("MARATHON_SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError, match="MARATHON_SECRET_KEY"):
        create_app()


def test_secret_key_is_read_from_the_environment(monkeypatch):
    monkeypatch.setenv("MARATHON_SECRET_KEY", "secret-from-environment")

    application = create_app()

    assert application.config["SECRET_KEY"] == "secret-from-environment"


def test_explicit_test_configuration_wins_over_the_environment(monkeypatch):
    monkeypatch.setenv("MARATHON_SECRET_KEY", "secret-from-environment")

    application = create_app({"TESTING": True, "SECRET_KEY": TEST_SECRET_KEY})

    assert application.config["SECRET_KEY"] == TEST_SECRET_KEY
    assert application.config["TESTING"] is True


def test_database_defaults_to_the_instance_folder(monkeypatch):
    monkeypatch.delenv("MARATHON_DATABASE", raising=False)

    application = create_app({"SECRET_KEY": TEST_SECRET_KEY})

    assert application.config["DATABASE"].endswith("marathon.sqlite3")


def test_database_path_can_be_overridden(tmp_path):
    target = tmp_path / "chosen.sqlite3"

    application = create_app(
        {"SECRET_KEY": TEST_SECRET_KEY, "DATABASE": str(target)}
    )

    assert application.config["DATABASE"] == str(target)


def test_secure_session_cookie_settings_are_applied():
    application = create_app({"SECRET_KEY": TEST_SECRET_KEY})

    assert application.config["SESSION_COOKIE_HTTPONLY"] is True
    assert application.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert application.config["SESSION_COOKIE_SECURE"] is False


def test_secure_cookie_can_be_enabled_for_https(monkeypatch):
    monkeypatch.setenv("MARATHON_COOKIE_SECURE", "1")

    application = create_app({"SECRET_KEY": TEST_SECRET_KEY})

    assert application.config["SESSION_COOKIE_SECURE"] is True


def test_csrf_protection_is_installed(app):
    assert "csrf" in app.extensions
    assert app.config["WTF_CSRF_ENABLED"] is True


def test_post_without_a_csrf_token_is_rejected(app, client):
    app.add_url_rule("/_test/csrf", "csrf_probe", lambda: "ok", methods=["POST"])

    response = client.post("/_test/csrf")

    assert response.status_code == 400


def test_post_with_a_valid_csrf_token_is_accepted(app, client):
    @app.post("/_test/csrf-ok")
    def csrf_probe_ok():
        return "ok"

    # Generate a token for a request context, then persist the matching raw
    # value in the test client's session cookie before submitting the form.
    with app.test_request_context():
        token = generate_csrf()
        raw_token = session["csrf_token"]

    with client.session_transaction() as client_session:
        client_session["csrf_token"] = raw_token

    response = client.post("/_test/csrf-ok", data={"csrf_token": token})

    assert response.status_code == 200
