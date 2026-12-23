"""Run the shared full-flow auth cases in the normal pytest suite."""

from scripts.auth_integration_cases import (
    configured_event,
    post,
    sign_up_and_in,
    test_anonymous_real_business_routes_cannot_use_submitted_identity,
    test_real_registration_login_entry_booking_and_logout,
    test_two_real_accounts_cannot_access_or_replace_each_others_records,
)


def test_logout_then_register_and_switch_accounts_in_one_browser(client, configured_event):
    event, category, slot = configured_event
    sign_up_and_in(client, "first_runner")
    assert client.get("/races").cache_control.no_store
    response = post(client, "/races", "/logout")
    assert response.status_code == 303 and response.location == "/login"
    page = client.get(response.location)
    assert b"You have been signed out." in page.data
    assert b"first_runner" not in page.data and b'action="/logout"' not in page.data

    entry = f"/races/{event}/entry"
    for path in ("/races", entry, f"/races/{event}/collection-slots",
                 f"/my/race-entry/{event}", f"/my/collection-booking/{event}"):
        assert client.get(path).location == "/login"
    assert post(client, "/login", entry, category_id=category).location == "/login"
    assert post(client, "/login", f"/races/{event}/collection-booking", slot_id=slot).location == "/login"

    email = "second_runner@example.test"
    response = post(client, "/register", "/register", name="Second Runner", username="second_runner",
                    email=email, password="Password123", password_confirmation="Password123")
    assert response.status_code == 303 and response.location == "/login"
    page = client.get(response.location)
    assert b"Your account has been created." in page.data
    assert b"first_runner" not in page.data and b'action="/logout"' not in page.data
    assert client.get("/races").location == "/login"
    assert post(client, "/login", "/login", email=email, password="Password123").location == "/races"
    page = client.get("/races")
    assert b"Signed in as second_runner" in page.data and b"first_runner" not in page.data


def test_registration_replaces_signed_in_view_only_after_success(client, configured_event):
    sign_up_and_in(client, "first_runner")
    form = client.get("/register")
    assert b'data-submit-once' in form.data
    assert b'href="/login"' in form.data
    assert b'autocomplete="current-password"' in client.get("/login").data

    details = dict(name="Next Runner", username="first_runner", email="next@example.test",
                   password="Password123", password_confirmation="Password123")
    rejected = post(client, "/register", "/register", **details)
    assert b"That username is already registered." in rejected.data
    assert b"Signed in as first_runner" in client.get("/races").data

    details["username"] = "next_runner"
    created = post(client, "/register", "/register", **details)
    assert created.status_code == 303 and created.location == "/login"
    page = client.get(created.location)
    assert page.data.count(b"Your account has been created.") == 1
    assert b"first_runner" not in page.data and b"next@example.test" not in page.data
    assert b'autocomplete="current-password"' in page.data
    assert client.get("/races").location == "/login"
    assert post(client, "/login", "/login", email=details["email"], password=details["password"]).location == "/races"
    assert b"Signed in as next_runner" in client.get("/races").data
