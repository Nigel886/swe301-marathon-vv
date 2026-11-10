"""Shared pytest fixtures."""

import pytest

from app import create_app


@pytest.fixture
def app():
    """Create an isolated application instance."""
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    """Provide a Flask test client."""
    return app.test_client()
