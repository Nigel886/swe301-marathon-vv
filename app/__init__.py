"""Application factory for the Marathon booking system.

DEV-01 provides shared infrastructure only: configuration, database access,
CLI commands, error handling and CSRF protection. Feature blueprints are
registered when their owning module exposes one, so an empty feature module
never breaks application startup.
"""

from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify
from flask_wtf.csrf import CSRFProtect

from .config import Config, environment_config

csrf = CSRFProtect()

_FEATURE_MODULES = ("auth", "race", "booking")

_SECRET_KEY_ERROR = (
    "SECRET_KEY is not configured. Set the MARATHON_SECRET_KEY environment "
    "variable before starting the application; see README.md 'Local setup' for "
    "the PowerShell command. Automated tests must pass an explicit SECRET_KEY "
    "to create_app()."
)


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application.

    Configuration precedence is: :class:`Config` defaults, then environment
    overrides, then ``test_config``. A missing secret key is rejected with a
    clear error instead of failing later inside session or CSRF handling.
    """
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)
    app.config.update(environment_config())

    if not app.config.get("DATABASE"):
        app.config["DATABASE"] = str(Path(app.instance_path) / "marathon.sqlite3")

    if test_config is not None:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError(_SECRET_KEY_ERROR)

    csrf.init_app(app)

    from . import db

    db.init_app(app)

    from . import cli

    cli.init_app(app)

    from . import errors

    errors.register_error_handlers(app)

    _register_feature_blueprints(app)

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        """Return a deterministic service-health response."""
        return jsonify(status="ok"), 200

    return app


def _register_feature_blueprints(app: Flask) -> None:
    """Register a feature blueprint when its module provides one.

    ``app.auth``, ``app.race`` and ``app.booking`` are placeholders until their
    owners add a blueprint. Looking up ``bp`` defensively keeps startup working
    while they are empty and lets each owner attach a blueprint without editing
    this module.
    """
    from importlib import import_module

    for module_name in _FEATURE_MODULES:
        module = import_module(f".{module_name}", package=__name__)
        blueprint = getattr(module, "bp", None)
        if blueprint is not None:
            app.register_blueprint(blueprint)
