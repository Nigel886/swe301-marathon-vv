"""Focused tests for the shared pytest fixtures themselves."""

from app import timeutil
from app.seed import MVP_EVENT


def test_seeded_event_fixture_returns_the_approved_event(seeded_event):
    assert seeded_event["name"] == MVP_EVENT["name"]
    assert seeded_event["booking_opens_at"] == MVP_EVENT["booking_opens_at"]


def test_user_factory_persists_a_hashed_account(user_factory):
    user = user_factory(password="Password123")

    assert user["username"].startswith("runner_")
    assert user["password_hash"] != "Password123"
    assert user["password_hash"]


def test_login_as_sets_the_agreed_session_key(client, login_as, user_factory):
    user = user_factory()

    login_as(user)

    with client.session_transaction() as test_session:
        assert test_session["user_id"] == user["id"]


def test_authenticated_client_has_a_session_identity(authenticated_client):
    with authenticated_client.session_transaction() as test_session:
        assert test_session["user_id"] is not None


def test_csrf_token_fixture_generates_an_accepted_token(app, client, csrf_token):
    app.add_url_rule(
        "/_test/fixture-csrf", "fixture_csrf", lambda: "ok", methods=["POST"]
    )

    token = csrf_token()
    response = client.post("/_test/fixture-csrf", data={"csrf_token": token})

    assert response.status_code == 200


def test_fixed_now_is_inside_the_booking_window(fixed_now):
    assert timeutil.is_booking_window_open(
        MVP_EVENT["booking_opens_at"], MVP_EVENT["booking_closes_at"], now=fixed_now
    )
