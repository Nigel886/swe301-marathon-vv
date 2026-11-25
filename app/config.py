"""Application configuration for the Marathon booking system.

Everything deployment-specific is read from the local environment so that no
secret or credential is stored in source control. This project deliberately
does **not** depend on ``python-dotenv``: a ``.env`` file is only loaded by the
Flask CLI when python-dotenv is installed, so the supported local workflow sets
environment variables in the shell instead (see ``README.md``).
"""

from __future__ import annotations

import os

_TRUE_VALUES = {"1", "true", "yes", "on"}


def _env_flag(name: str) -> bool:
    """Return ``True`` when an environment variable holds a true-like value."""
    return os.environ.get(name, "").strip().lower() in _TRUE_VALUES


def environment_config() -> dict[str, object]:
    """Read environment-specific settings at application-creation time.

    Reading here (rather than at class definition time) keeps the values
    observable to tests and deployments that set the environment shortly
    before calling :func:`app.create_app`.
    """
    settings: dict[str, object] = {
        "SESSION_COOKIE_SECURE": _env_flag("MARATHON_COOKIE_SECURE"),
    }

    secret_key = os.environ.get("MARATHON_SECRET_KEY")
    if secret_key:
        settings["SECRET_KEY"] = secret_key

    database = os.environ.get("MARATHON_DATABASE")
    if database:
        settings["DATABASE"] = database

    return settings


class Config:
    """Secure default configuration.

    ``SECRET_KEY`` and ``DATABASE`` intentionally start empty here: the factory
    fills them from :func:`environment_config` and the instance folder, and
    refuses to start when no secret is configured.
    """

    SECRET_KEY = None
    DATABASE = None

    # Session cookie hardening. The MVP is served over local HTTP, so
    # ``Secure`` is opt-in through MARATHON_COOKIE_SECURE=1 for HTTPS hosting.
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False

    # CSRF protection is on for every request, including in tests: automated
    # tests must send a real token rather than run with protection disabled.
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = None
