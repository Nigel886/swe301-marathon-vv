"""Tests for shared SQLite schema and transaction infrastructure."""

import sqlite3

import pytest

from app.db import get_db, immediate_transaction, init_db


UTC_NOW = "2026-11-10T00:00:00Z"


def insert_user(db, *, username="runner", email="runner@example.test"):
    """Insert synthetic user data required by foreign-key tests."""
    return db.execute(
        """
        INSERT INTO users (name, username, email, password_hash, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        ("Test Runner", username, email, "not-a-real-password-hash", "Active", UTC_NOW),
    ).lastrowid


def insert_event(db, *, name="Test Event"):
    """Insert one synthetic event with lexically ordered UTC timestamps."""
    return db.execute(
        """
        INSERT INTO events
            (name, event_date, timezone, booking_opens_at, booking_closes_at, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            "2027-03-21",
            "Asia/Kuala_Lumpur",
            "2026-11-14T16:00:00Z",
            "2027-03-18T15:59:00Z",
            "Configured",
        ),
    ).lastrowid


def insert_category(db, event_id, *, name="5 KM", capacity=5, remaining_capacity=5):
    """Insert a synthetic race category."""
    return db.execute(
        """
        INSERT INTO race_categories
            (event_id, name, capacity, remaining_capacity, status)
        VALUES (?, ?, ?, ?, ?)
        """,
        (event_id, name, capacity, remaining_capacity, "Configured"),
    ).lastrowid


def insert_entry(db, user_id, event_id, category_id):
    """Insert a confirmed synthetic entry through the schema contract."""
    return db.execute(
        """
        INSERT INTO race_entries
            (user_id, event_id, race_category_id, status, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (user_id, event_id, category_id, "Confirmed", UTC_NOW),
    ).lastrowid


def insert_slot(db, event_id, *, starts_at="2027-03-19T01:00:00Z"):
    """Insert a synthetic collection slot."""
    return db.execute(
        """
        INSERT INTO collection_slots
            (event_id, starts_at, ends_at, capacity, remaining_capacity, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (event_id, starts_at, "2027-03-19T02:00:00Z", 5, 5, "Configured"),
    ).lastrowid


def test_initialization_creates_exactly_the_six_shared_tables(app):
    with app.app_context():
        tables = {
            row["name"]
            for row in get_db().execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }

    assert tables == {
        "users",
        "events",
        "race_categories",
        "race_entries",
        "collection_slots",
        "bookings",
    }


def test_foreign_keys_are_enabled_and_enforced(app):
    with app.app_context():
        db = get_db()
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1

        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO race_categories
                    (event_id, name, capacity, remaining_capacity, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (999, "Unknown event", 1, 1, "Configured"),
            )


def test_email_and_username_are_case_insensitively_unique(app):
    with app.app_context():
        db = get_db()
        insert_user(db, username="Runner_1", email="runner@example.test")

        with pytest.raises(sqlite3.IntegrityError):
            insert_user(db, username="runner_1", email="other@example.test")
        with pytest.raises(sqlite3.IntegrityError):
            insert_user(db, username="runner_2", email="RUNNER@example.test")


def test_duplicate_race_entry_is_prevented_per_user_and_event(app):
    with app.app_context():
        db = get_db()
        user_id = insert_user(db)
        event_id = insert_event(db)
        category_id = insert_category(db, event_id)
        insert_entry(db, user_id, event_id, category_id)

        with pytest.raises(sqlite3.IntegrityError):
            insert_entry(db, user_id, event_id, category_id)


def test_duplicate_booking_is_prevented_per_race_entry(app):
    with app.app_context():
        db = get_db()
        user_id = insert_user(db)
        event_id = insert_event(db)
        category_id = insert_category(db, event_id)
        entry_id = insert_entry(db, user_id, event_id, category_id)
        slot_id = insert_slot(db, event_id)
        db.execute(
            """
            INSERT INTO bookings
                (race_entry_id, event_id, collection_slot_id, status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (entry_id, event_id, slot_id, "Booked", UTC_NOW),
        )

        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO bookings
                    (race_entry_id, event_id, collection_slot_id, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (entry_id, event_id, slot_id, "Booked", UTC_NOW),
            )


def test_cross_event_category_and_slot_relationships_are_rejected(app):
    with app.app_context():
        db = get_db()
        user_id = insert_user(db)
        first_event = insert_event(db, name="First Event")
        second_event = insert_event(db, name="Second Event")
        first_category = insert_category(db, first_event)

        with pytest.raises(sqlite3.IntegrityError):
            insert_entry(db, user_id, second_event, first_category)

        entry_id = insert_entry(db, user_id, first_event, first_category)
        second_slot = insert_slot(db, second_event)
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO bookings
                    (race_entry_id, event_id, collection_slot_id, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (entry_id, first_event, second_slot, "Booked", UTC_NOW),
            )


@pytest.mark.parametrize(
    ("capacity", "remaining_capacity"),
    [(-1, 0), (2, -1), (2, 3)],
)
def test_capacity_checks_reject_invalid_values(app, capacity, remaining_capacity):
    with app.app_context():
        db = get_db()
        event_id = insert_event(db)

        with pytest.raises(sqlite3.IntegrityError):
            insert_category(
                db,
                event_id,
                capacity=capacity,
                remaining_capacity=remaining_capacity,
            )
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO collection_slots
                    (event_id, starts_at, ends_at, capacity, remaining_capacity, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    "2027-03-19T03:00:00Z",
                    "2027-03-19T04:00:00Z",
                    capacity,
                    remaining_capacity,
                    "Configured",
                ),
            )


def test_immediate_transaction_rolls_back_all_writes_on_failure(app):
    with app.app_context():
        db = get_db()
        with pytest.raises(RuntimeError, match="synthetic failure"):
            with immediate_transaction(db):
                insert_user(db)
                raise RuntimeError("synthetic failure")

        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    assert count == 0


def test_immediate_transaction_commits_on_success(app):
    with app.app_context():
        db = get_db()
        with immediate_transaction(db):
            insert_user(db)

        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    assert count == 1


def test_capacity_decrement_and_insert_roll_back_together(app):
    """The approved capacity write contract must be atomic end to end."""
    with app.app_context():
        db = get_db()
        user_id = insert_user(db)
        event_id = insert_event(db)
        category_id = insert_category(db, event_id, capacity=1, remaining_capacity=1)

        with pytest.raises(sqlite3.IntegrityError):
            with immediate_transaction(db):
                updated = db.execute(
                    """
                    UPDATE race_categories
                    SET remaining_capacity = remaining_capacity - 1
                    WHERE id = ? AND remaining_capacity > 0
                    """,
                    (category_id,),
                )
                assert updated.rowcount == 1
                insert_entry(db, user_id, event_id, category_id)
                # The duplicate entry aborts the transaction after decrementing.
                insert_entry(db, user_id, event_id, category_id)

        remaining = db.execute(
            "SELECT remaining_capacity FROM race_categories WHERE id = ?",
            (category_id,),
        ).fetchone()[0]
        entries = db.execute("SELECT COUNT(*) FROM race_entries").fetchone()[0]

    assert remaining == 1
    assert entries == 0


@pytest.mark.parametrize(
    "username",
    ["ab", "a" * 31, "bad-name", "bad name", "bad.name", "runn\u00e9r"],
)
def test_usernames_outside_the_approved_policy_are_rejected(app, username):
    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            insert_user(db, username=username, email="policy@example.test")


def test_usernames_at_the_policy_boundaries_are_accepted(app):
    with app.app_context():
        db = get_db()
        insert_user(db, username="abc", email="lower@example.test")
        insert_user(db, username="a" * 30, email="upper@example.test")
        insert_user(db, username="Runner_1", email="mixed@example.test")

        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    assert count == 3


@pytest.mark.parametrize("name", ["", "   ", "n" * 101])
def test_names_outside_the_approved_policy_are_rejected(app, name):
    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO users
                    (name, username, email, password_hash, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (name, "valid_user", "name@example.test", "hash", "Active", UTC_NOW),
            )


@pytest.mark.parametrize(
    "bad_timestamp",
    [
        "2026-11-10T00:00:00+08:00",
        "2026-11-10T00:00:00",
        "2026-11-10 00:00:00Z",
        "2026-11-10T00:00:00.000Z",
    ],
)
def test_non_canonical_utc_timestamps_are_rejected(app, bad_timestamp):
    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO users
                    (name, username, email, password_hash, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "Test Runner",
                    "valid_user",
                    "stamp@example.test",
                    "hash",
                    "Active",
                    bad_timestamp,
                ),
            )


def test_event_date_shape_is_enforced(app):
    with app.app_context():
        db = get_db()
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                """
                INSERT INTO events
                    (name, event_date, timezone, booking_opens_at,
                     booking_closes_at, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    "Bad Date Event",
                    "21-03-2027",
                    "Asia/Kuala_Lumpur",
                    "2026-11-14T16:00:00Z",
                    "2027-03-18T15:59:00Z",
                    "Configured",
                ),
            )


def _open_connection(path: str) -> sqlite3.Connection:
    """Open an independent connection to the same SQLite file."""
    connection = sqlite3.connect(path, isolation_level=None)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def test_init_db_preserves_existing_rows(app):
    with app.app_context():
        db = get_db()
        insert_user(db)

        init_db()

        count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    assert count == 1


def test_second_connection_cannot_take_the_last_place(app):
    """Data-layer contract only: feature booking rules are not implemented.

    Two independent connections target the same database file. The first
    reserves the final place with a conditional UPDATE plus insert in one
    transaction; the second connection's conditional UPDATE must affect no
    rows, so no overbooking is possible at this layer.
    """
    first = _open_connection(app.config["DATABASE"])
    second = _open_connection(app.config["DATABASE"])
    try:
        user_id = insert_user(first)
        event_id = insert_event(first)
        category_id = insert_category(
            first, event_id, capacity=1, remaining_capacity=1
        )

        with immediate_transaction(first):
            reserved = first.execute(
                """
                UPDATE race_categories
                SET remaining_capacity = remaining_capacity - 1
                WHERE id = ? AND remaining_capacity > 0
                """,
                (category_id,),
            )
            assert reserved.rowcount == 1
            insert_entry(first, user_id, event_id, category_id)

        with immediate_transaction(second):
            contended = second.execute(
                """
                UPDATE race_categories
                SET remaining_capacity = remaining_capacity - 1
                WHERE id = ? AND remaining_capacity > 0
                """,
                (category_id,),
            )
            assert contended.rowcount == 0

        remaining = second.execute(
            "SELECT remaining_capacity FROM race_categories WHERE id = ?",
            (category_id,),
        ).fetchone()[0]
        entries = second.execute("SELECT COUNT(*) FROM race_entries").fetchone()[0]
    finally:
        first.close()
        second.close()

    assert remaining == 0
    assert entries == 1


def test_sqlite_write_lock_blocks_a_competing_writer(app):
    """SQLite locking is the integrity mechanism; application rules are separate.

    With a zero busy timeout, a second ``BEGIN IMMEDIATE`` fails immediately
    while the first write transaction is open. This documents the locking
    behaviour that feature modules must handle as a safe conflict.
    """
    first = _open_connection(app.config["DATABASE"])
    second = _open_connection(app.config["DATABASE"])
    second.execute("PRAGMA busy_timeout = 0")
    try:
        first.execute("BEGIN IMMEDIATE")

        with pytest.raises(sqlite3.OperationalError, match="locked"):
            second.execute("BEGIN IMMEDIATE")
    finally:
        first.rollback()
        second.rollback()
        first.close()
        second.close()
