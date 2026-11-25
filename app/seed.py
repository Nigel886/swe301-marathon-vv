"""Approved MVP demo seed data and idempotent seeding.

Every value below is transcribed from ``docs/requirements/MVP_CONFIGURATION.md``
and the approved DEV-01b task instructions. No clock time or capacity is
invented here, and no participant account is created.

Seeding is idempotent by natural key:

* event by ``name``,
* race category by ``(event_id, name)``,
* collection slot by ``(event_id, starts_at)``.

A second run leaves matching records untouched. If a stored record differs from
the approved configuration, :class:`SeedConflictError` is raised and the whole
transaction is rolled back; existing rows are never silently modified.

Records that are not part of the approved configuration are reported in
:class:`SeedResult` as informational warnings. They are never deleted, and the
seed routine never removes participant data.

Idempotency is verified for *sequential* runs. It does not by itself prove that
two concurrent ``seed-db`` processes are safe; operators should not seed while
another seeding process or an administrator edit is in progress.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Any

from .db import immediate_transaction

# Technical status convention, NOT an SRS requirement. SRS v2.0 approves only
# the race-entry status ``Confirmed`` and the booking status ``Booked``. The
# users/events/race_categories/collection_slots status columns are NOT NULL, so
# they need a stable value; the seed uses this single convention. See
# docs/architecture/ARCHITECTURE_DECISIONS.md ADR-10.
CONFIGURED_STATUS = "Configured"

MVP_EVENT: dict[str, Any] = {
    "name": "XMUM Demo Marathon 2027",
    "event_date": "2027-03-21",
    "timezone": "Asia/Kuala_Lumpur",
    # 2026-11-15 00:00 Asia/Kuala_Lumpur; the opening instant is inclusive.
    "booking_opens_at": "2026-11-14T16:00:00Z",
    # The approved local closing time is 2027-03-18 23:59 Asia/Kuala_Lumpur and
    # the whole 23:59 minute is permitted, so the stored boundary is the
    # exclusive instant 2027-03-18T16:00:00Z (ADR-11). MVP_CONFIGURATION.md
    # v1.1 keeps the historical 15:59Z value in its change note.
    "booking_closes_at": "2027-03-18T16:00:00Z",
    "status": CONFIGURED_STATUS,
}

MVP_CATEGORIES: tuple[dict[str, Any], ...] = (
    {"name": "5 KM", "capacity": 10},
    {"name": "10 KM", "capacity": 10},
    {"name": "Half Marathon", "capacity": 5},
)

# Collection date 2027-03-19 Asia/Kuala_Lumpur (UTC+08:00), capacity 5 each.
# Local 09:00-10:00, 10:00-11:00, 11:00-12:00, 12:00-13:00, 13:00-14:00.
MVP_COLLECTION_SLOTS: tuple[dict[str, Any], ...] = (
    {
        "starts_at": "2027-03-19T01:00:00Z",
        "ends_at": "2027-03-19T02:00:00Z",
        "capacity": 5,
    },
    {
        "starts_at": "2027-03-19T02:00:00Z",
        "ends_at": "2027-03-19T03:00:00Z",
        "capacity": 5,
    },
    {
        "starts_at": "2027-03-19T03:00:00Z",
        "ends_at": "2027-03-19T04:00:00Z",
        "capacity": 5,
    },
    {
        "starts_at": "2027-03-19T04:00:00Z",
        "ends_at": "2027-03-19T05:00:00Z",
        "capacity": 5,
    },
    {
        "starts_at": "2027-03-19T05:00:00Z",
        "ends_at": "2027-03-19T06:00:00Z",
        "capacity": 5,
    },
)


class SeedConflictError(RuntimeError):
    """Raised when stored configuration conflicts with the approved seed data."""


@dataclass(frozen=True)
class SeedResult:
    """Summary of one idempotent seeding run."""

    event_id: int
    event_created: bool
    categories_created: int
    categories_existing: int
    slots_created: int
    slots_existing: int
    # Extra configured rows outside the approved set; reported, never deleted.
    unexpected_categories: tuple[str, ...] = ()
    unexpected_slots: tuple[str, ...] = ()


def seed_mvp_data(connection: sqlite3.Connection | None = None) -> SeedResult:
    """Insert or verify the approved MVP demo configuration idempotently.

    All checks and writes happen in one short ``BEGIN IMMEDIATE`` transaction.
    Any conflict or failure rolls the whole transaction back, so a partial
    seed is never left behind. ``remaining_capacity`` of existing rows is live
    application state (bookings reduce it) and is deliberately not treated as a
    configuration conflict.
    """
    with immediate_transaction(connection) as db:
        event_id, event_created = _ensure_event(db)
        categories_created, categories_existing = _ensure_categories(db, event_id)
        slots_created, slots_existing = _ensure_slots(db, event_id)
        unexpected_categories = _unexpected_category_names(db, event_id)
        unexpected_slots = _unexpected_slot_starts(db, event_id)

    return SeedResult(
        event_id=event_id,
        event_created=event_created,
        categories_created=categories_created,
        categories_existing=categories_existing,
        slots_created=slots_created,
        slots_existing=slots_existing,
        unexpected_categories=unexpected_categories,
        unexpected_slots=unexpected_slots,
    )


def get_seeded_event(db: sqlite3.Connection) -> sqlite3.Row:
    """Return the configured demo event without creating or changing any row.

    The event is identified by its approved natural key (``name``). Missing or
    ambiguous configuration raises :class:`SeedConflictError`, so a normal HTTP
    request can never silently create seed data; operators run ``flask seed-db``
    instead.
    """
    rows = db.execute(
        "SELECT * FROM events WHERE name = ?", (MVP_EVENT["name"],)
    ).fetchall()

    if not rows:
        raise SeedConflictError(
            "The approved demo event is not configured. "
            "Run 'flask seed-db' before using the application."
        )

    if len(rows) > 1:
        raise SeedConflictError(
            f"{len(rows)} events named {MVP_EVENT['name']!r} exist; "
            "the demo configuration is ambiguous and must be resolved."
        )

    return rows[0]


def _unexpected_category_names(
    db: sqlite3.Connection, event_id: int
) -> tuple[str, ...]:
    """Return configured category names outside the approved set (sorted)."""
    approved = {category["name"] for category in MVP_CATEGORIES}
    rows = db.execute(
        "SELECT name FROM race_categories WHERE event_id = ?", (event_id,)
    ).fetchall()
    return tuple(sorted(row["name"] for row in rows if row["name"] not in approved))


def _unexpected_slot_starts(
    db: sqlite3.Connection, event_id: int
) -> tuple[str, ...]:
    """Return configured slot start instants outside the approved set (sorted)."""
    approved = {slot["starts_at"] for slot in MVP_COLLECTION_SLOTS}
    rows = db.execute(
        "SELECT starts_at FROM collection_slots WHERE event_id = ?", (event_id,)
    ).fetchall()
    return tuple(
        sorted(row["starts_at"] for row in rows if row["starts_at"] not in approved)
    )


def _ensure_event(db: sqlite3.Connection) -> tuple[int, bool]:
    """Return the approved event id, inserting it only when absent."""
    rows = db.execute(
        "SELECT * FROM events WHERE name = ?", (MVP_EVENT["name"],)
    ).fetchall()

    if len(rows) > 1:
        raise SeedConflictError(
            f"{len(rows)} events named {MVP_EVENT['name']!r} already exist; "
            "resolve the duplicate event configuration before seeding"
        )

    if not rows:
        cursor = db.execute(
            """
            INSERT INTO events
                (name, event_date, timezone, booking_opens_at,
                 booking_closes_at, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                MVP_EVENT["name"],
                MVP_EVENT["event_date"],
                MVP_EVENT["timezone"],
                MVP_EVENT["booking_opens_at"],
                MVP_EVENT["booking_closes_at"],
                MVP_EVENT["status"],
            ),
        )
        return int(cursor.lastrowid), True

    row = rows[0]
    differences = [
        f"{field}: stored={row[field]!r}, approved={approved!r}"
        for field, approved in MVP_EVENT.items()
        if row[field] != approved
    ]
    if differences:
        raise SeedConflictError(
            "existing event configuration conflicts with the approved seed data "
            f"({'; '.join(differences)}); it was not modified"
        )

    return int(row["id"]), False


def _ensure_categories(db: sqlite3.Connection, event_id: int) -> tuple[int, int]:
    """Ensure the three approved categories exist; return (created, existing)."""
    created = 0
    existing = 0

    for category in MVP_CATEGORIES:
        row = db.execute(
            """
            SELECT * FROM race_categories
            WHERE event_id = ? AND name = ?
            """,
            (event_id, category["name"]),
        ).fetchone()

        if row is None:
            db.execute(
                """
                INSERT INTO race_categories
                    (event_id, name, capacity, remaining_capacity, status)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    category["name"],
                    category["capacity"],
                    category["capacity"],
                    CONFIGURED_STATUS,
                ),
            )
            created += 1
            continue

        differences = []
        if row["capacity"] != category["capacity"]:
            differences.append(
                f"capacity: stored={row['capacity']}, "
                f"approved={category['capacity']}"
            )
        if row["status"] != CONFIGURED_STATUS:
            differences.append(
                f"status: stored={row['status']!r}, "
                f"convention={CONFIGURED_STATUS!r}"
            )
        if differences:
            raise SeedConflictError(
                f"existing race category {category['name']!r} conflicts with the "
                f"approved seed data ({'; '.join(differences)}); it was not modified"
            )
        existing += 1

    return created, existing


def _ensure_slots(db: sqlite3.Connection, event_id: int) -> tuple[int, int]:
    """Ensure the five approved slots exist; return (created, existing)."""
    created = 0
    existing = 0

    for slot in MVP_COLLECTION_SLOTS:
        row = db.execute(
            """
            SELECT * FROM collection_slots
            WHERE event_id = ? AND starts_at = ?
            """,
            (event_id, slot["starts_at"]),
        ).fetchone()

        if row is None:
            db.execute(
                """
                INSERT INTO collection_slots
                    (event_id, starts_at, ends_at, capacity,
                     remaining_capacity, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    slot["starts_at"],
                    slot["ends_at"],
                    slot["capacity"],
                    slot["capacity"],
                    CONFIGURED_STATUS,
                ),
            )
            created += 1
            continue

        differences = []
        if row["ends_at"] != slot["ends_at"]:
            differences.append(
                f"ends_at: stored={row['ends_at']!r}, approved={slot['ends_at']!r}"
            )
        if row["capacity"] != slot["capacity"]:
            differences.append(
                f"capacity: stored={row['capacity']}, "
                f"approved={slot['capacity']}"
            )
        if row["status"] != CONFIGURED_STATUS:
            differences.append(
                f"status: stored={row['status']!r}, "
                f"convention={CONFIGURED_STATUS!r}"
            )
        if differences:
            raise SeedConflictError(
                f"existing collection slot {slot['starts_at']!r} conflicts with "
                f"the approved seed data ({'; '.join(differences)}); "
                "it was not modified"
            )
        existing += 1

    return created, existing
