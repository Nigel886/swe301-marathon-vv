from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3
from threading import Barrier

import pytest

from app import timeutil


@pytest.fixture
def form_token(csrf_token):
    return csrf_token()


@pytest.fixture
def race_data(db, seeded_event, fixed_now, monkeypatch):
    monkeypatch.setattr(timeutil, "utc_now", lambda: fixed_now)
    event_id = seeded_event["id"]
    category_id = db.execute(
        "SELECT id FROM race_categories WHERE event_id = ? ORDER BY id", (event_id,)
    ).fetchone()["id"]
    slot_id = db.execute(
        "SELECT id FROM collection_slots WHERE event_id = ? ORDER BY starts_at", (event_id,)
    ).fetchone()["id"]
    return event_id, category_id, slot_id


def submit(client, form_token, path, **fields):
    return client.post(path, data={"csrf_token": form_token, **fields})


def test_entry_and_booking_confirmation(client, login_as, user_factory, form_token, db, race_data):
    event, category, slot = race_data
    runner = user_factory()
    login_as(runner)
    assert b"5 KM" in client.get("/races").data
    response = submit(client, form_token, f"/races/{event}/entry", category_id=category)
    assert response.location == f"/my/race-entry/{event}"
    assert b"Confirmed" in client.get(response.location).data
    slots = client.get(f"/races/{event}/collection-slots")
    assert b"2027-03-19 09:00" in slots.data
    response = submit(client, form_token, f"/races/{event}/collection-booking", slot_id=slot)
    assert response.location == f"/my/collection-booking/{event}"
    assert b"Booked" in client.get(response.location).data
    record = db.execute("SELECT * FROM race_entries").fetchone()
    assert record["user_id"] == runner["id"]
    assert record["status"] == "Confirmed"
    booking = db.execute("SELECT * FROM bookings").fetchone()
    assert booking["race_entry_id"] == record["id"]
    assert booking["collection_slot_id"] == slot
    assert booking["status"] == "Booked"
    login_as(user_factory())
    assert client.get(f"/my/race-entry/{event}").status_code == 404
    assert client.get(f"/my/collection-booking/{event}").status_code == 404


def test_authentication_and_csrf(client, login_as, user_factory, form_token, db, race_data):
    event, category, slot = race_data
    for url, fields in (
        (f"/races/{event}/entry", {"category_id": category}),
        (f"/races/{event}/collection-booking", {"slot_id": slot}),
    ):
        assert submit(client, form_token, url, **fields).location == "/login"
    login_as(user_factory())
    assert client.post(f"/races/{event}/entry", data={"category_id": category}).status_code == 400
    assert client.post(
        f"/races/{event}/collection-booking", data={"slot_id": slot}
    ).status_code == 400
    assert db.execute("SELECT count(*) FROM race_entries").fetchone()[0] == 0


def test_race_capacity_and_duplicate(authenticated_client, form_token, db, race_data, login_as, user_factory):
    event, category, _ = race_data
    entry_url = f"/races/{event}/entry"
    other = db.execute("SELECT id FROM race_categories WHERE id <> ?", (category,)).fetchone()[0]
    db.execute("UPDATE race_categories SET remaining_capacity = 1 WHERE id = ?", (category,))
    assert submit(authenticated_client, form_token, entry_url, category_id=category).location.startswith("/my/")
    assert submit(authenticated_client, form_token, entry_url, category_id=other).location == entry_url
    login_as(user_factory())
    for invalid in ("bad", "9" * 30, 99999, category):
        assert submit(authenticated_client, form_token, entry_url, category_id=invalid).location == entry_url
    assert db.execute("SELECT count(*) FROM race_entries").fetchone()[0] == 1
    assert db.execute(
        "SELECT remaining_capacity FROM race_categories WHERE id = ?", (category,)
    ).fetchone()[0] == 0


def test_booking_rejects_ineligible_invalid_and_duplicate_requests(
    authenticated_client, form_token, db, race_data
):
    event, category, slot = race_data
    client = authenticated_client
    url = f"/races/{event}/collection-booking"
    slot_page = f"/races/{event}/collection-slots"
    assert submit(client, form_token, url, slot_id=slot).location == slot_page
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 0
    submit(client, form_token, f"/races/{event}/entry", category_id=category)
    assert submit(client, form_token, url, slot_id=99999).location == slot_page
    assert submit(client, form_token, url, slot_id=slot).location.startswith("/my/")
    another_slot = db.execute("SELECT id FROM collection_slots WHERE id <> ?", (slot,)).fetchone()[0]
    assert submit(client, form_token, url, slot_id=another_slot).location == slot_page
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 1
    assert db.execute(
        "SELECT remaining_capacity FROM collection_slots WHERE id = ?", (another_slot,)
    ).fetchone()[0] == 5


def test_booking_window_and_future_slot(authenticated_client, form_token, db, race_data, monkeypatch):
    event, category, slot = race_data
    client = authenticated_client
    submit(client, form_token, f"/races/{event}/entry", category_id=category)
    url = f"/races/{event}/collection-booking"
    slot_page = f"/races/{event}/collection-slots"
    monkeypatch.setattr(timeutil, "utc_now", lambda: timeutil.parse_utc("2027-03-18T16:00:00Z"))
    assert submit(client, form_token, url, slot_id=slot).location == slot_page
    db.execute("UPDATE events SET booking_closes_at = '2027-03-20T00:00:00Z' WHERE id = ?", (event,))
    monkeypatch.setattr(timeutil, "utc_now", lambda: timeutil.parse_utc("2027-03-19T01:00:00Z"))
    assert submit(client, form_token, url, slot_id=slot).location == slot_page
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 0


def test_entries_and_bookings_are_scoped_to_their_event(
    authenticated_client, form_token, db, race_data,
):
    event, category, slot = race_data
    client = authenticated_client
    other_event = db.execute(
        """
        INSERT INTO events (name, event_date, timezone, booking_opens_at, booking_closes_at, status)
        SELECT 'Second test race', event_date, timezone, booking_opens_at, booking_closes_at, status
        FROM events WHERE id = ?
        """,
        (event,),
    ).lastrowid
    other_category = db.execute(
        """
        INSERT INTO race_categories (event_id, name, capacity, remaining_capacity, status)
        SELECT ?, name, capacity, remaining_capacity, status FROM race_categories WHERE id = ?
        """,
        (other_event, category),
    ).lastrowid
    other_slot = db.execute(
        """
        INSERT INTO collection_slots
            (event_id, starts_at, ends_at, capacity, remaining_capacity, status)
        SELECT ?, starts_at, ends_at, capacity, remaining_capacity, status
        FROM collection_slots WHERE id = ?
        """,
        (other_event, slot),
    ).lastrowid

    entry_url = f"/races/{event}/entry"
    booking_url = f"/races/{event}/collection-booking"
    assert submit(client, form_token, entry_url, category_id=other_category).location == entry_url
    assert submit(client, form_token, entry_url, category_id=category).location.startswith("/my/")
    assert submit(client, form_token, booking_url, slot_id=other_slot).location.endswith("/collection-slots")
    assert submit(client, form_token, booking_url, slot_id=slot).location.startswith("/my/")
    assert submit(
        client, form_token, f"/races/{other_event}/entry", category_id=other_category
    ).location.startswith("/my/")
    assert submit(
        client, form_token, f"/races/{other_event}/collection-booking", slot_id=other_slot
    ).location.startswith("/my/")
    assert [row["event_id"] for row in db.execute("SELECT event_id FROM bookings ORDER BY id")] == [
        event, other_event,
    ]


def test_capacity_rolls_back_when_booking_insert_fails(db, user_factory, race_data):
    from app.booking import reserve_slot_for_entry
    from app.race import confirm_entry

    event, category, slot = race_data
    user_id = user_factory()["id"]
    entry = confirm_entry(user_id, event, category)
    db.execute(
        """
        CREATE TEMP TRIGGER reject_booking BEFORE INSERT ON bookings
        BEGIN SELECT RAISE(ABORT, 'test insert failure'); END
        """
    )
    with pytest.raises(sqlite3.IntegrityError, match="test insert failure"):
        reserve_slot_for_entry(entry, slot, user_id)
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 0
    assert db.execute(
        "SELECT remaining_capacity FROM collection_slots WHERE id = ?", (slot,)
    ).fetchone()[0] == 5


@pytest.mark.parametrize("feature", ["race", "booking"])
def test_busy_database_prompts_safe_retry(
    feature, app, db, authenticated_client, form_token, race_data,
):
    event, category, slot = race_data
    client = authenticated_client
    if feature == "booking":
        submit(client, form_token, f"/races/{event}/entry", category_id=category)
        url = f"/races/{event}/collection-booking"
        fields = {"slot_id": slot}
        inventory, records, row_id = "collection_slots", "bookings", slot
    else:
        url = f"/races/{event}/entry"
        fields = {"category_id": category}
        inventory, records, row_id = "race_categories", "race_entries", category

    def count_and_capacity():
        count = db.execute(f"SELECT count(*) FROM {records}").fetchone()[0]
        remaining = db.execute(
            f"SELECT remaining_capacity FROM {inventory} WHERE id = ?", (row_id,)
        ).fetchone()[0]
        return count, remaining

    before = count_and_capacity()
    db.execute("PRAGMA busy_timeout = 0")
    with closing(sqlite3.connect(app.config["DATABASE"], isolation_level=None)) as writer:
        writer.execute("BEGIN IMMEDIATE")
        try:
            response = submit(client, form_token, url, **fields)
            assert response.status_code == 503
            assert response.headers["Retry-After"] == "1"
            assert b"Please try again shortly" in response.data
            assert b"database is locked" not in response.data
            assert not db.in_transaction
            assert count_and_capacity() == before
        finally:
            writer.rollback()

    assert submit(client, form_token, url, **fields).location.startswith("/my/")
    assert count_and_capacity() == (before[0] + 1, before[1] - 1)


def test_two_concurrent_bookings_for_last_place(app, db, user_factory, race_data):
    from app.booking import reserve_slot_for_entry
    from app.errors import CapacityExceeded
    from app.race import confirm_entry

    event, category, slot = race_data
    users = [user_factory()["id"], user_factory()["id"]]
    entries = [confirm_entry(user, event, category) for user in users]
    db.execute("UPDATE collection_slots SET remaining_capacity = 1 WHERE id = ?", (slot,))
    start = Barrier(2)

    def book(entry, user):
        with app.app_context():
            start.wait(timeout=5)
            try:
                reserve_slot_for_entry(entry, slot, user)
            except CapacityExceeded:
                return False
            return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(book, entries, users)) == [False, True]
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 1
    assert db.execute(
        "SELECT remaining_capacity FROM collection_slots WHERE id = ?", (slot,)
    ).fetchone()[0] == 0
