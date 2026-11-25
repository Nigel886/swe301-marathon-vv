"""Tests for application-level 404/500 handling and shared domain errors."""

from app import create_app
from app.errors import (
    CapacityExceeded,
    DomainError,
    DuplicateRecord,
    UnknownRecord,
    WindowClosed,
)


def test_unknown_route_renders_the_404_page(client):
    response = client.get("/no-such-page")

    assert response.status_code == 404
    assert response.content_type.startswith("text/html")
    assert b"Page not found" in response.data


def test_unhandled_errors_return_a_generic_500_page(app):
    server_app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-only-secret-key",
            "DATABASE": app.config["DATABASE"],
            "PROPAGATE_EXCEPTIONS": False,
        }
    )

    @server_app.get("/_test/boom")
    def boom():
        raise RuntimeError("sensitive internal detail")

    response = server_app.test_client().get("/_test/boom")

    assert response.status_code == 500
    assert b"Something went wrong" in response.data
    assert b"sensitive internal detail" not in response.data


def test_domain_errors_carry_safe_default_messages():
    for error_type in (CapacityExceeded, DuplicateRecord, UnknownRecord, WindowClosed):
        error = error_type()

        assert isinstance(error, DomainError)
        assert str(error) == error_type.default_message
        assert "sql" not in str(error).lower()
        assert "/" not in str(error)
        assert "\\" not in str(error)


def test_domain_errors_accept_a_safe_custom_message():
    error = WindowClosed("Bookings close on 18 March 2027.")

    assert str(error) == "Bookings close on 18 March 2027."
