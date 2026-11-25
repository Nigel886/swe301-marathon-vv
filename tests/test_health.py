"""Baseline application health tests."""

from flask import Flask

from app import create_app


def test_application_factory_creates_flask_app():
    application = create_app({"TESTING": True, "SECRET_KEY": "test-only-secret-key"})

    assert isinstance(application, Flask)


def test_health_endpoint_returns_deterministic_success(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == {"status": "ok"}
