"""Capacity boundaries and local collection times with isolated SQLite fixtures."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.booking import reserve_slot_for_entry
from app.errors import CapacityExceeded
from app.race import confirm_entry
from scripts.auth_integration_cases import configured_event, post


@pytest.mark.parametrize("name", ["Half Marathon", "5 KM", "10 KM"])
def test_final_entry_and_full_category(name, configured_event, client, login_as, db, user_factory):
    event = configured_event[0]
    category, capacity = db.execute(
        "SELECT id, capacity FROM race_categories WHERE event_id=? AND name=?", (event, name)
    ).fetchone()
    for _ in range(capacity - 1):
        confirm_entry(user_factory()["id"], event, category)

    def state():
        return tuple(db.execute(
            """SELECT remaining_capacity, (SELECT count(*) FROM race_entries
               WHERE race_category_id=? AND status='Confirmed') FROM race_categories WHERE id=?""",
            (category, category),
        ).fetchone())

    form = f"/races/{event}/entry"
    login_as(user_factory())
    assert state() == (1, capacity - 1)
    for path in ("/races", form):
        assert f"{name} · 1 places left" in client.get(path).get_data(as_text=True)
    response = post(client, form, form, category_id=category)
    page = client.get(response.location)
    print(name, "before", (1, capacity - 1), "after", state(), response.location,
          "full message", b"This race category is full." in page.data)
    assert response.location == f"/my/race-entry/{event}"
    assert b"Confirmed" in page.data
    assert state() == (0, capacity)
    assert f"{name} · 0 places left" in client.get("/races").get_data(as_text=True)
    login_as(user_factory())
    rejected = post(client, form, form, category_id=category)
    assert rejected.location == form
    assert b"This race category is full." in client.get(form).data
    assert state() == (0, capacity)


def test_two_runners_one_place(app, configured_event, db, user_factory):
    event = configured_event[0]
    category = db.execute(
        "SELECT id FROM race_categories WHERE event_id=? AND name='Half Marathon'", (event,)
    ).fetchone()[0]
    db.execute("UPDATE race_categories SET remaining_capacity=1 WHERE id=?", (category,))
    users = [user_factory()["id"] for _ in range(2)]
    start = Barrier(2)

    def enter(user):
        with app.app_context():
            start.wait(timeout=5)
            try:
                confirm_entry(user, event, category)
            except CapacityExceeded:
                return False
            return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = sorted(pool.map(enter, users))
    print("Concurrent race entry", outcomes)
    assert outcomes == [False, True]
    assert db.execute("SELECT count(*) FROM race_entries").fetchone()[0] == 1
    assert db.execute(
        "SELECT remaining_capacity FROM race_categories WHERE id=?", (category,)
    ).fetchone()[0] == 0


def test_final_kit_place_and_full_slot(configured_event, db, user_factory):
    event, category, slot = configured_event
    users = [user_factory()["id"] for _ in range(6)]
    entries = [confirm_entry(user, event, category) for user in users]
    for entry, user in zip(entries[:5], users[:5]):
        reserve_slot_for_entry(entry, slot, user)
    with pytest.raises(CapacityExceeded):
        reserve_slot_for_entry(entries[5], slot, users[5])
    assert db.execute("SELECT count(*) FROM bookings").fetchone()[0] == 5
    assert db.execute(
        "SELECT remaining_capacity FROM collection_slots WHERE id=?", (slot,)
    ).fetchone()[0] == 0


def test_collection_confirmation_local_time(configured_event, client, login_as, db, user_factory):
    event, category, slot = configured_event
    runner = user_factory()
    confirm_entry(runner["id"], event, category)
    login_as(runner)
    form = f"/races/{event}/collection-slots"
    label = "2027-03-19 09:00–10:00"
    assert label in client.get(form).get_data(as_text=True)
    result = post(client, form, f"/races/{event}/collection-booking", slot_id=slot)
    assert result.location == f"/my/collection-booking/{event}"
    assert db.execute("SELECT collection_slot_id FROM bookings").fetchone()[0] == slot
    page = client.get(result.location).get_data(as_text=True)
    print("Confirmation", next(line.strip() for line in page.splitlines() if "Asia/Kuala_Lumpur" in line))
    assert label + " (Asia/Kuala_Lumpur)" in page
