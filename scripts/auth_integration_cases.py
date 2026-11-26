"""Copied into the disposable business snapshot by check_auth_integration.py.

These tests exercise real registration/login forms rather than login_as().
They are intentionally not collected by the standalone auth-only test suite.
"""

from html.parser import HTMLParser

import pytest

from app import timeutil


class TokenParser(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "input" and values.get("name") == "csrf_token":
            self.token = values["value"]


def post(browser, form_page, target, **fields):
    page = browser.get(form_page)
    assert page.status_code == 200
    parser = TokenParser()
    parser.feed(page.get_data(as_text=True))
    assert parser.token
    return browser.post(target, data={"csrf_token": parser.token, **fields})


def sign_up_and_in(browser, label):
    email = f"{label}@example.test"
    response = post(browser, "/register", "/register", name=f"Test {label}", username=label,
                    email=email, password="Password123", password_confirmation="Password123")
    assert response.status_code == 303 and response.location == "/login"
    response = post(browser, "/login", "/login", email=email, password="Password123")
    assert response.status_code == 303 and response.location == "/races"
    assert browser.get(response.location).status_code == 200
    return email


@pytest.fixture
def configured_event(db, seeded_event, fixed_now, monkeypatch):
    monkeypatch.setattr(timeutil, "utc_now", lambda: fixed_now)
    event = seeded_event["id"]
    category = db.execute("SELECT id FROM race_categories WHERE event_id=? ORDER BY id", (event,)).fetchone()[0]
    slot = db.execute("SELECT id FROM collection_slots WHERE event_id=? ORDER BY id", (event,)).fetchone()[0]
    return event, category, slot


def test_real_registration_login_entry_booking_and_logout(client, db, configured_event):
    event, category, slot = configured_event
    sign_up_and_in(client, "first_runner")
    entry_url = f"/races/{event}/entry"
    response = post(client, entry_url, entry_url, category_id=category)
    assert response.status_code == 303
    assert b"Confirmed" in client.get(response.location).data
    slots_url = f"/races/{event}/collection-slots"
    response = post(client, slots_url, f"/races/{event}/collection-booking", slot_id=slot)
    assert response.status_code == 303
    assert b"Booked" in client.get(response.location).data
    assert db.execute("SELECT remaining_capacity FROM collection_slots WHERE id=?", (slot,)).fetchone()[0] == 4
    assert post(client, "/races", "/logout").status_code == 303
    assert client.get("/races").location == "/login"
    assert client.get(f"/my/race-entry/{event}").location == "/login"
    assert client.get(f"/my/collection-booking/{event}").location == "/login"


def test_two_real_accounts_cannot_access_or_replace_each_others_records(app, client, db, configured_event):
    event, category, slot = configured_event
    first_email = sign_up_and_in(client, "first_runner")
    entry_url = f"/races/{event}/entry"
    slots_url = f"/races/{event}/collection-slots"
    post(client, entry_url, entry_url, category_id=category)
    post(client, slots_url, f"/races/{event}/collection-booking", slot_id=slot)
    first_id = db.execute("SELECT id FROM users WHERE email=?", (first_email,)).fetchone()[0]
    first_entry = db.execute("SELECT id FROM race_entries WHERE user_id=?", (first_id,)).fetchone()[0]
    second = app.test_client()
    second_email = sign_up_and_in(second, "second_runner")
    assert second.get(f"/my/race-entry/{event}", query_string={"user_id": first_id}).status_code == 404
    assert second.get(f"/my/collection-booking/{event}", query_string={"user_id": first_id}).status_code == 404
    # Both forged fields are ignored: the entry belongs to the logged-in user.
    assert post(second, entry_url, entry_url, category_id=category, user_id=first_id).status_code == 303
    response = post(second, slots_url, f"/races/{event}/collection-booking",
                    slot_id=slot, user_id=first_id, race_entry_id=first_entry)
    assert response.status_code == 303
    second_id = db.execute("SELECT id FROM users WHERE email=?", (second_email,)).fetchone()[0]
    rows = db.execute("SELECT race_entries.user_id FROM bookings JOIN race_entries ON race_entries.id=bookings.race_entry_id ORDER BY bookings.id").fetchall()
    assert [row[0] for row in rows] == [first_id, second_id]
    assert b"Confirmed" in client.get(f"/my/race-entry/{event}").data
    assert b"Booked" in client.get(f"/my/collection-booking/{event}").data


def test_anonymous_real_business_routes_cannot_use_submitted_identity(client, db, configured_event):
    event, category, slot = configured_event
    for path in ("/races", f"/races/{event}/entry", f"/races/{event}/collection-slots",
                 f"/my/race-entry/{event}", f"/my/collection-booking/{event}"):
        assert client.get(path, query_string={"user_id": 1}).location == "/login"
    for path, fields in (
        (f"/races/{event}/entry", {"category_id": category}),
        (f"/races/{event}/collection-booking", {"slot_id": slot}),
    ):
        assert post(client, "/login", path, user_id=1, **fields).location == "/login"
    assert db.execute("SELECT COUNT(*) FROM race_entries").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM bookings").fetchone()[0] == 0
