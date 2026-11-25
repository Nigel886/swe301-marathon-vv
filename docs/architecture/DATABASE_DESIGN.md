# Database Design — IMPLEMENTED SCHEMA (DEV-01c)

**Status:** The six-table schema is implemented in `app/db.py` and covered by `tests/test_database.py`. This document remains the reference model; structural changes require Technical Lead review.

## Requirements baseline and limits

SRS v2.0 is stored at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf` and was reviewed in DEV-01c; it preserves the FR/BR wording and identifiers of v1.0 and lists the approved TECH-01 supplements explicitly. The **MVP Development Baseline** is approved by the Technical Lead as a team implementation decision: one race category per participant per event; valid entries are `Confirmed`; booking needs that confirmed entry; one `Booked` slot per entry; category/slot capacity is enforced; categories/slots are preconfigured; and booking needs a future slot within the approved window.

Approved demo values are XMUM Demo Marathon 2027 on 2027-03-21; category capacities 5 KM/10 KM/Half Marathon = 10/10/5; collection date 2027-03-19; five 09:00–14:00 hourly slots each capacity 5; and the booking window from 2026-11-15 00:00 to 2027-03-18 23:59 `Asia/Kuala_Lumpur` (closed exclusively at `2027-03-18T16:00:00Z`, ADR-11). These values are inserted by `flask seed-db` from `app/seed.py`.

## ERD

```mermaid
erDiagram
    USERS ||--o{ RACE_ENTRIES : creates
    EVENTS ||--o{ RACE_CATEGORIES : contains
    EVENTS ||--o{ COLLECTION_SLOTS : offers
    EVENTS ||--o{ RACE_ENTRIES : identifies
    RACE_CATEGORIES ||--o{ RACE_ENTRIES : selected_for
    RACE_ENTRIES ||--o| BOOKINGS : receives
    COLLECTION_SLOTS ||--o{ BOOKINGS : reserved_by

    USERS {
        integer id PK
        text name
        text username UK
        text email UK
        text password_hash
        text status
    }
    EVENTS {
        integer id PK
        text name
        text event_date
        text timezone
        text booking_opens_at
        text booking_closes_at
        text status
    }
    RACE_CATEGORIES {
        integer id PK
        integer event_id FK
        text name
        integer capacity
        integer remaining_capacity
        text status
    }
    RACE_ENTRIES {
        integer id PK
        integer user_id FK
        integer event_id FK
        integer race_category_id FK
        text status
    }
    COLLECTION_SLOTS {
        integer id PK
        integer event_id FK
        text starts_at
        text ends_at
        integer capacity
        integer remaining_capacity
        text status
    }
    BOOKINGS {
        integer id PK
        integer race_entry_id FK
        integer event_id FK
        integer collection_slot_id FK
        text status
    }
```

## Proposed tables and constraints

All identifiers are `INTEGER PRIMARY KEY`. Parse and validate timestamps in Python, store UTC instants in one consistent ISO-8601 representation, and compare booking windows/future slots as UTC instants. `events.timezone` stores an IANA timezone identifier and is used only to convert UTC timestamps for user-facing display. The approved demo timezone is `Asia/Kuala_Lumpur`.

| Table | Proposed fields | Integrity rules |
| --- | --- | --- |
| `users` | `id`, `name TEXT NOT NULL`, `username TEXT NOT NULL`, `email TEXT NOT NULL`, `password_hash TEXT NOT NULL`, `status TEXT NOT NULL`, `created_at TEXT NOT NULL` | `UNIQUE(username)` and `UNIQUE(email)`; trim and compare username/email case-insensitively. Name is 1–100; username is 3–30 ASCII letters/digits/underscore; password is at least 8 characters with letters and digits; never store plaintext passwords. |
| `events` | `id`, `name TEXT NOT NULL`, `event_date TEXT NOT NULL`, `timezone TEXT NOT NULL`, `booking_opens_at TEXT NOT NULL`, `booking_closes_at TEXT NOT NULL`, `status TEXT NOT NULL` | `CHECK(booking_opens_at < booking_closes_at)` under the chosen ISO convention. Approved values are seeded from `app/seed.py`; the `status` value is the ADR-10 technical convention, not an SRS state. |
| `race_categories` | `id`, `event_id INTEGER NOT NULL`, `name TEXT NOT NULL`, `capacity INTEGER NOT NULL`, `remaining_capacity INTEGER NOT NULL`, `status TEXT NOT NULL` | FK to `events`; `UNIQUE(event_id, name)`; `CHECK(capacity >= 0)`, `CHECK(remaining_capacity BETWEEN 0 AND capacity)`; unique `(id, event_id)` supports cross-event composite FKs. |
| `race_entries` | `id`, `user_id INTEGER NOT NULL`, `event_id INTEGER NOT NULL`, `race_category_id INTEGER NOT NULL`, `status TEXT NOT NULL`, `created_at TEXT NOT NULL` | FK to `users`/`events`; composite FK `(race_category_id, event_id)` to category; `UNIQUE(user_id, event_id)` implements one category per event; unique `(id, event_id)` supports booking consistency. Valid entries use `Confirmed`. |
| `collection_slots` | `id`, `event_id INTEGER NOT NULL`, `starts_at TEXT NOT NULL`, `ends_at TEXT NOT NULL`, `capacity INTEGER NOT NULL`, `remaining_capacity INTEGER NOT NULL`, `status TEXT NOT NULL` | FK to `events`; `CHECK(starts_at < ends_at)`, non-negative/bounded capacity checks, `UNIQUE(event_id, starts_at)` if approved as the slot identity, and unique `(id, event_id)` for composite FKs. Slot must be preconfigured and future/in-window at booking time. |
| `bookings` | `id`, `race_entry_id INTEGER NOT NULL`, `event_id INTEGER NOT NULL`, `collection_slot_id INTEGER NOT NULL`, `status TEXT NOT NULL`, `created_at TEXT NOT NULL` | Composite FKs `(race_entry_id, event_id)` and `(collection_slot_id, event_id)`; `UNIQUE(race_entry_id)` implements one booking in the MVP without cancellation/rebooking. Successful bookings use `Booked`. |

## Relationships, access control and indexes

- One event owns categories and collection slots. Composite foreign keys make a category/slot from one event impossible to combine with an entry/booking for another event.
- Query a participant's entry/booking through `users.id` from the server session. Foreign keys record ownership, but route/service queries must constrain every read/write to that authenticated `user_id`.
- Enable `PRAGMA foreign_keys = ON` on every `sqlite3` connection; SQLite otherwise does not enforce declared FKs.
- SQLite automatically indexes primary keys and `UNIQUE` constraints. Do **not** add redundant indexes for `race_entries(user_id, event_id)` or `bookings(race_entry_id)` because their unique constraints already cover those lookups.
- **Index decision (DEV-01c, ADR-13):** the previously proposed `race_categories(event_id, status)` and `collection_slots(event_id, status, starts_at)` indexes were **not added**. The natural-key `UNIQUE` constraints already index the lookup paths, a per-event query returns at most three categories and five slots, and no measured query evidence exists in the MVP. Add indexes only with measured evidence and a recorded decision.

## Capacity and transaction strategy

Both category and collection-slot capacity use the same invariant: `0 <= remaining_capacity <= capacity`. Each capacity-sensitive write transaction uses `BEGIN IMMEDIATE` so SQLite obtains its write reservation before capacity state is relied upon. If SQLite returns a locking/busy error, the request must fail safely without a write, roll back/close the transaction, and return the approved retry-safe generic/conflict feedback; it must not assume a reservation or retry indefinitely.

For **Race Entry**, the transaction verifies authenticated user ownership, selected event/category consistency and approved date/status rules; conditionally updates the selected category only where `remaining_capacity > 0`; verifies that exactly one row was affected; inserts the unique `race_entries` row with the agreed confirmed MVP state in the same transaction; and commits only after all checks/inserts succeed. A duplicate, full category, validation, uniqueness, locking/busy or database failure rolls back the whole transaction, so it consumes no category capacity.

For **Kit Collection Booking**, the transaction verifies authenticated ownership of the confirmed entry, event/slot consistency, preconfigured slot status, approved UTC booking-window rules and a future UTC slot instant; conditionally updates the selected slot only where `remaining_capacity > 0`; verifies that exactly one row was affected; inserts the unique `bookings` row in the same transaction; and commits only after all checks/inserts succeed. Any validation, capacity, uniqueness, locking/busy or database failure rolls back the entire transaction, leaving neither a booking nor consumed slot capacity.

The `UNIQUE(race_entry_id)` design is intentionally simple for the MVP. If cancellation or rebooking is later introduced, a historical cancelled row would still block a new row. The team must then approve either a controlled update/reuse model or a schema change such as an active-booking representation; do not weaken the unique constraint prematurely.

## Seed-data validation

Initialization must validate every preconfigured record before it becomes selectable: `capacity >= 0`; initial `remaining_capacity == capacity`; `booking_opens_at` precedes `booking_closes_at`; each collection slot `starts_at` precedes `ends_at`; and every configured category/slot references a valid event. Timestamp values are parsed/validated in Python and converted to the selected UTC storage representation before insertion. The approved event, capacities, slots and account limits are specified in `MVP_CONFIGURATION.md` and inserted by `app/seed.py`.

## Seed data, idempotency and status conventions

`flask seed-db` implements FR-18: it inserts the approved event, three race categories and five collection slots in one transaction, or verifies existing rows. Natural keys are the event `name`, `(event_id, name)` for categories and `(event_id, starts_at)` for slots. Matching rows are left untouched, including their live `remaining_capacity`. A conflicting field raises `SeedConflictError`, rolls back and does not modify the stored row.

Records outside the approved configuration are reported as informational warnings and are never deleted; the seed routine never removes participant data. Idempotency is tested for sequential runs only — it does not by itself prove that two concurrent seed processes are safe.

Only the race-entry (`Confirmed`) and booking (`Booked`) statuses come from the SRS. `users.status`, `events.status`, `race_categories.status` and `collection_slots.status` use the recorded technical convention (`Active`, `Configured`) from ADR-10; they are not business states and have no transitions.

## Remaining OPEN items

- ~~SRS v2.0 reconciliation~~ — resolved in DEV-01c; SRS v2.0 is stored at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf` and reconciled in `REQUIREMENTS_ALIGNMENT.md`.
- The approved baseline retains stored `remaining_capacity` for atomic decrement; any later redesign requires Technical Lead review.
- No extra indexes are defined for the MVP (ADR-13); revisit only with measured evidence.
