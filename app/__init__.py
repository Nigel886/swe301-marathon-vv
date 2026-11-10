"""Application factory for the Marathon booking system."""

from flask import Flask, jsonify


def create_app(test_config: dict | None = None) -> Flask:
    """Create and configure the Flask application.

    Business features are intentionally deferred until later iterations.
    """
    app = Flask(__name__, instance_relative_config=True)
    # A deployment must provide its own secret through local configuration.
    app.config.from_mapping(SECRET_KEY=None)

    if test_config is not None:
        app.config.update(test_config)

    @app.get("/health")
    def health() -> tuple[dict[str, str], int]:
        """Return a deterministic service-health response."""
        return jsonify(status="ok"), 200

    return app
