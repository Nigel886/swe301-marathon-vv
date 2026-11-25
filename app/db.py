"""Shared SQLite connection, schema, and transaction utilities.

Capacity-sensitive feature code must use :func:`immediate_transaction` and,
within that transaction, conditionally decrement capacity with
``remaining_capacity > 0``. It must verify that exactly one row changed,
insert the related entry or booking in the same transaction, and allow any
validation, uniqueness, capacity, locking, or database failure to roll back
the complete operation. This module deliberately does not implement those
feature-specific checks or writes.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from flask import Flask, current_app, g


# UTC storage convention: timestamps are written as YYYY-MM-DDTHH:MM:SSZ.
# The GLOB check below is a *shape* check only -- in SQLite GLOB, '?' matches
# exactly one character -- so it rejects timezone offsets and fractional
# seconds that would break lexicographic UTC comparison. It does not prove a
# date is real (2027-02-31T00:00:00Z still matches the pattern), so semantic
# validation and UTC conversion stay in Python.
#
# The status columns of users/events/race_categories/collection_slots are
# deliberately left unconstrained: SRS v2.0 approves only the race-entry
# ("Confirmed") and booking ("Booked") statuses. Any further status convention
# and its seed values must be agreed before feature code relies on it, so none
# is frozen into the schema here.
_UTC_INSTANT_GLOB = "'????-??-??T??:??:??Z'"
_LOCAL_DATE_GLOB = "'????-??-??'"

SCHEMA_SQL = f"""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 100),
    username TEXT NOT NULL COLLATE NOCASE UNIQUE
        CHECK (length(username) BETWEEN 3 AND 30)
        CHECK (username NOT GLOB '*[^A-Za-z0-9_]*'),
    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL,
    status TEXT NOT NULL,
    created_at TEXT NOT NULL CHECK (created_at GLOB {_UTC_INSTANT_GLOB})
);

CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    event_date TEXT NOT NULL CHECK (event_date GLOB {_LOCAL_DATE_GLOB}),
    timezone TEXT NOT NULL,
    booking_opens_at TEXT NOT NULL CHECK (booking_opens_at GLOB {_UTC_INSTANT_GLOB}),
    booking_closes_at TEXT NOT NULL CHECK (booking_closes_at GLOB {_UTC_INSTANT_GLOB}),
    status TEXT NOT NULL,
    CHECK (booking_opens_at < booking_closes_at)
);

CREATE TABLE IF NOT EXISTS race_categories (
    id INTEGER PRIMARY KEY,
    event_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    capacity INTEGER NOT NULL,
    remaining_capacity INTEGER NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events (id),
    UNIQUE (event_id, name),
    UNIQUE (id, event_id),
    CHECK (capacity >= 0),
    CHECK (remaining_capacity >= 0 AND remaining_capacity <= capacity)
);

CREATE TABLE IF NOT EXISTS race_entries (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL,
    event_id INTEGER NOT NULL,
    race_category_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status = 'Confirmed'),
    created_at TEXT NOT NULL CHECK (created_at GLOB {_UTC_INSTANT_GLOB}),
    FOREIGN KEY (user_id) REFERENCES users (id),
    FOREIGN KEY (event_id) REFERENCES events (id),
    FOREIGN KEY (race_category_id, event_id)
        REFERENCES race_categories (id, event_id),
    UNIQUE (user_id, event_id),
    UNIQUE (id, event_id)
);

CREATE TABLE IF NOT EXISTS collection_slots (
    id INTEGER PRIMARY KEY,
    event_id INTEGER NOT NULL,
    starts_at TEXT NOT NULL CHECK (starts_at GLOB {_UTC_INSTANT_GLOB}),
    ends_at TEXT NOT NULL CHECK (ends_at GLOB {_UTC_INSTANT_GLOB}),
    capacity INTEGER NOT NULL,
    remaining_capacity INTEGER NOT NULL,
    status TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events (id),
    UNIQUE (event_id, starts_at),
    UNIQUE (id, event_id),
    CHECK (starts_at < ends_at),
    CHECK (capacity >= 0),
    CHECK (remaining_capacity >= 0 AND remaining_capacity <= capacity)
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY,
    race_entry_id INTEGER NOT NULL,
    event_id INTEGER NOT NULL,
    collection_slot_id INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status = 'Booked'),
    created_at TEXT NOT NULL CHECK (created_at GLOB {_UTC_INSTANT_GLOB}),
    FOREIGN KEY (race_entry_id, event_id)
        REFERENCES race_entries (id, event_id),
    FOREIGN KEY (collection_slot_id, event_id)
        REFERENCES collection_slots (id, event_id),
    UNIQUE (race_entry_id)
);
"""


def get_db() -> sqlite3.Connection:
    """Return the request/application-scoped SQLite connection.

    Autocommit mode keeps normal reads independent and ensures callers opt
    into writes through an explicit transaction boundary. Foreign key support
    is enabled for every connection because SQLite does not enable it by
    default.
    """
    if "db" not in g:
        connection = sqlite3.connect(
            current_app.config["DATABASE"],
            isolation_level=None,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


def close_db(_error: BaseException | None = None) -> None:
    """Close the current application-context database connection, if any."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    """Create the approved shared schema in the configured database."""
    database = current_app.config["DATABASE"]
    if database != ":memory:":
        Path(database).parent.mkdir(parents=True, exist_ok=True)
    get_db().executescript(SCHEMA_SQL)


@contextmanager
def immediate_transaction(
    connection: sqlite3.Connection | None = None,
) -> Generator[sqlite3.Connection, None, None]:
    """Provide a short ``BEGIN IMMEDIATE`` transaction for capacity writes.

    The caller owns feature validation and must commit no partial capacity
    reservation. A SQLite busy/locking error or any exception rolls back the
    entire transaction and is re-raised for the feature layer to handle.
    """
    active_connection = connection if connection is not None else get_db()
    try:
        active_connection.execute("BEGIN IMMEDIATE")
        yield active_connection
    except BaseException:
        active_connection.rollback()
        raise
    else:
        try:
            active_connection.commit()
        except BaseException:
            # A failed COMMIT must not leave the connection inside an open
            # transaction that later statements could silently extend.
            active_connection.rollback()
            raise


def init_app(app: Flask) -> None:
    """Register shared database cleanup with a Flask application."""
    app.teardown_appcontext(close_db)
