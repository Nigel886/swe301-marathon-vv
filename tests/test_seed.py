"""Tests for the approved MVP seed data and idempotent seeding."""

import pytest

from app import timeutil
from app.db import get_db
from app.seed import (
    MVP_COLLECTION_SLOTS,
    SeedConflictError,
    get_seeded_event,
    seed_mvp_data,
)


def row_counts(db):
    """Return the row counts relevant to seeding."""
    return {
        "events": db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
        "categories": db.execute(
            "SELECT COUNT(*) FROM race_categories"
        ).fetchone()[0],
        "slots": db.execute("SELECT COUNT(*) FROM collection_slots").fetchone()[0],
        "users": db.execute("SELECT COUNT(*) FROM users").fetchone()[0],
    }


def test_seed_creates_the_approved_event(app):
    with app.app_context():
        result = seed_mvp_data()
        event = get_db().execute(
            "SELECT * FROM events WHERE id = ?", (result.event_id,)
        ).fetchone()

    assert result.event_created is True
    assert event["name"] == "XMUM Demo Marathon 2027"
    assert event["event_date"] == "2027-03-21"
    assert event["timezone"] == "Asia/Kuala_Lumpur"
    assert event["booking_opens_at"] == "2026-11-14T16:00:00Z"
    assert event["booking_closes_at"] == "2027-03-18T16:00:00Z"
    assert event["status"] == "Configured"


def test_seed_creates_the_approved_category_capacities(app):
    with app.app_context():
        result = seed_mvp_data()
        rows = get_db().execute(
            """
            SELECT name, capacity, remaining_capacity
            FROM race_categories
            WHERE event_id = ?
            ORDER BY id
            """,
            (result.event_id,),
        ).fetchall()

    assert [
        (row["name"], row["capacity"], row["remaining_capacity"]) for row in rows
    ] == [("5 KM", 10, 10), ("10 KM", 10, 10), ("Half Marathon", 5, 5)]
    assert sum(row["capacity"] for row in rows) == 25


def test_seed_creates_exactly_five_collection_slots(app):
    with app.app_context():
        result = seed_mvp_data()
        rows = get_db().execute(
            """
            SELECT starts_at, ends_at, capacity, remaining_capacity
            FROM collection_slots
            WHERE event_id = ?
            ORDER BY starts_at
            """,
            (result.event_id,),
        ).fetchall()

    assert len(rows) == 5
    assert [row["starts_at"] for row in rows] == [
        slot["starts_at"] for slot in MVP_COLLECTION_SLOTS
    ]
    assert [row["ends_at"] for row in rows] == [
        slot["ends_at"] for slot in MVP_COLLECTION_SLOTS
    ]
    assert all(
        row["capacity"] == 5 and row["remaining_capacity"] == 5 for row in rows
    )
    assert sum(row["capacity"] for row in rows) == 25


def test_slots_convert_to_the_approved_local_hours(app):
    with app.app_context():
        result = seed_mvp_data()
        rows = get_db().execute(
            """
            SELECT starts_at, ends_at
            FROM collection_slots
            WHERE event_id = ?
            ORDER BY starts_at
            """,
            (result.event_id,),
        ).fetchall()

    local_hours = [
        (
            timeutil.format_local(row["starts_at"], fmt="%H:%M"),
            timeutil.format_local(row["ends_at"], fmt="%H:%M"),
        )
        for row in rows
    ]

    assert local_hours == [
        ("09:00", "10:00"),
        ("10:00", "11:00"),
        ("11:00", "12:00"),
        ("12:00", "13:00"),
        ("13:00", "14:00"),
    ]
    assert all(
        timeutil.format_local(row["starts_at"], fmt="%Y-%m-%d") == "2027-03-19"
        for row in rows
    )


def test_seeding_twice_is_idempotent(app):
    with app.app_context():
        first = seed_mvp_data()
        second = seed_mvp_data()
        counts = row_counts(get_db())

    assert second.event_id == first.event_id
    assert second.event_created is False
    assert second.categories_created == 0
    assert second.categories_existing == 3
    assert second.slots_created == 0
    assert second.slots_existing == 5
    assert counts == {"events": 1, "categories": 3, "slots": 5, "users": 0}


def test_seed_creates_no_participant_accounts(app):
    with app.app_context():
        seed_mvp_data()
        assert get_db().execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0


def test_conflicting_event_configuration_is_rejected(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute("UPDATE events SET event_date = '2027-03-22'")

        with pytest.raises(SeedConflictError, match="event_date"):
            seed_mvp_data()

        stored = db.execute("SELECT event_date FROM events").fetchone()[0]

    # The conflicting row is never silently rewritten.
    assert stored == "2027-03-22"


def test_conflicting_category_capacity_is_rejected(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute(
            "UPDATE race_categories SET capacity = 9, remaining_capacity = 9 "
            "WHERE name = '5 KM'"
        )

        with pytest.raises(SeedConflictError, match="capacity"):
            seed_mvp_data()

        stored = db.execute(
            "SELECT capacity FROM race_categories WHERE name = '5 KM'"
        ).fetchone()[0]

    assert stored == 9


def test_conflicting_slot_capacity_is_rejected(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute(
            "UPDATE collection_slots SET capacity = 4, remaining_capacity = 4 "
            "WHERE starts_at = '2027-03-19T01:00:00Z'"
        )

        with pytest.raises(SeedConflictError, match="capacity"):
            seed_mvp_data()

        stored = db.execute(
            "SELECT capacity FROM collection_slots "
            "WHERE starts_at = '2027-03-19T01:00:00Z'"
        ).fetchone()[0]

    assert stored == 4


def test_duplicate_event_names_are_rejected_as_ambiguous(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute(
            """
            INSERT INTO events
                (name, event_date, timezone, booking_opens_at,
                 booking_closes_at, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "XMUM Demo Marathon 2027",
                "2028-03-21",
                "Asia/Kuala_Lumpur",
                "2027-11-14T16:00:00Z",
                "2028-03-18T16:00:00Z",
                "Configured",
            ),
        )

        with pytest.raises(SeedConflictError, match="already exist"):
            seed_mvp_data()


def test_reduced_remaining_capacity_is_state_not_a_conflict(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute(
            "UPDATE race_categories SET remaining_capacity = 9 WHERE name = '5 KM'"
        )
        db.execute(
            "UPDATE collection_slots SET remaining_capacity = 4 "
            "WHERE starts_at = '2027-03-19T01:00:00Z'"
        )

        result = seed_mvp_data()

        category_remaining = db.execute(
            "SELECT remaining_capacity FROM race_categories WHERE name = '5 KM'"
        ).fetchone()[0]
        slot_remaining = db.execute(
            "SELECT remaining_capacity FROM collection_slots "
            "WHERE starts_at = '2027-03-19T01:00:00Z'"
        ).fetchone()[0]

    assert result.categories_created == 0
    assert result.slots_created == 0
    assert category_remaining == 9
    assert slot_remaining == 4


def test_failed_seed_rolls_back_partial_writes(app, monkeypatch):
    from app import seed as seed_module

    def boom(db, event_id):
        raise RuntimeError("synthetic seed failure")

    monkeypatch.setattr(seed_module, "_ensure_categories", boom)

    with app.app_context():
        with pytest.raises(RuntimeError, match="synthetic seed failure"):
            seed_mvp_data()

        counts = row_counts(get_db())

    assert counts == {"events": 0, "categories": 0, "slots": 0, "users": 0}


def test_get_seeded_event_returns_the_approved_event(app):
    with app.app_context():
        seed_mvp_data()

        event = get_seeded_event(get_db())

    assert event["name"] == "XMUM Demo Marathon 2027"
    assert event["event_date"] == "2027-03-21"


def test_get_seeded_event_reports_missing_configuration_without_creating_rows(app):
    with app.app_context():
        with pytest.raises(SeedConflictError, match="not configured"):
            get_seeded_event(get_db())

        event_count = get_db().execute("SELECT COUNT(*) FROM events").fetchone()[0]

    assert event_count == 0


def test_get_seeded_event_reports_ambiguous_configuration(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute(
            """
            INSERT INTO events
                (name, event_date, timezone, booking_opens_at,
                 booking_closes_at, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "XMUM Demo Marathon 2027",
                "2028-03-21",
                "Asia/Kuala_Lumpur",
                "2027-11-14T16:00:00Z",
                "2028-03-18T16:00:00Z",
                "Configured",
            ),
        )

        with pytest.raises(SeedConflictError, match="ambiguous"):
            get_seeded_event(db)


def test_extra_records_are_reported_but_never_deleted(app):
    with app.app_context():
        first = seed_mvp_data()
        db = get_db()
        db.execute(
            """
            INSERT INTO race_categories
                (event_id, name, capacity, remaining_capacity, status)
            VALUES (?, 'Extra Category', 3, 3, 'Configured')
            """,
            (first.event_id,),
        )
        db.execute(
            """
            INSERT INTO collection_slots
                (event_id, starts_at, ends_at, capacity,
                 remaining_capacity, status)
            VALUES (?, '2027-03-19T07:00:00Z', '2027-03-19T08:00:00Z',
                    5, 5, 'Configured')
            """,
            (first.event_id,),
        )

        second = seed_mvp_data()

        category_count = db.execute(
            "SELECT COUNT(*) FROM race_categories"
        ).fetchone()[0]
        slot_count = db.execute("SELECT COUNT(*) FROM collection_slots").fetchone()[0]

    assert second.unexpected_categories == ("Extra Category",)
    assert second.unexpected_slots == ("2027-03-19T07:00:00Z",)
    assert category_count == 4
    assert slot_count == 6


def test_seeding_never_removes_participant_data(db, user_factory):
    user = user_factory()

    seed_mvp_data(db)

    stored = db.execute(
        "SELECT username FROM users WHERE id = ?", (user["id"],)
    ).fetchone()
    assert stored["username"] == user["username"]


def test_changed_status_is_reported_as_a_conflict(app):
    with app.app_context():
        seed_mvp_data()
        db = get_db()
        db.execute(
            "UPDATE race_categories SET status = 'Archived' WHERE name = '5 KM'"
        )

        with pytest.raises(SeedConflictError, match="status"):
            seed_mvp_data()

        stored = db.execute(
            "SELECT status FROM race_categories WHERE name = '5 KM'"
        ).fetchone()[0]

    assert stored == "Archived"
