# TECH-01 Database Design — DRAFT

**Status:** DRAFT; proposed schema for Yan Nachuan（严纳川） to review before migration or model code.

## Requirements baseline and limits

SRS v2.0 is not in this repository and has not been reviewed. The **MVP Development Baseline v1.0** is approved by the Technical Lead as a team implementation decision: one race category per participant per event; valid entries are `Confirmed`; booking needs that confirmed entry; one `Booked` slot per entry; category/slot capacity is enforced; categories/slots are preconfigured; and booking needs a future slot within the approved window. The source requirements remain SRS v1.0 provisional until SRS v2.0 reconciliation.

Approved demo values are XMUM Demo Marathon 2027 on 2027-03-21; category capacities 5 KM/10 KM/Half Marathon = 10/10/5; collection date 2027-03-19; five 09:00–14:00 hourly slots each capacity 5; and the documented local booking window. This schema is still a DRAFT design, not a migration.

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
| `events` | `id`, `name TEXT NOT NULL`, `event_date TEXT NOT NULL`, `timezone TEXT NOT NULL`, `booking_opens_at TEXT NOT NULL`, `booking_closes_at TEXT NOT NULL`, `status TEXT NOT NULL` | `CHECK(booking_opens_at < booking_closes_at)` under the chosen ISO convention. Exact values/statuses are **OPEN**. |
| `race_categories` | `id`, `event_id INTEGER NOT NULL`, `name TEXT NOT NULL`, `capacity INTEGER NOT NULL`, `remaining_capacity INTEGER NOT NULL`, `status TEXT NOT NULL` | FK to `events`; `UNIQUE(event_id, name)`; `CHECK(capacity >= 0)`, `CHECK(remaining_capacity BETWEEN 0 AND capacity)`; unique `(id, event_id)` supports cross-event composite FKs. |
| `race_entries` | `id`, `user_id INTEGER NOT NULL`, `event_id INTEGER NOT NULL`, `race_category_id INTEGER NOT NULL`, `status TEXT NOT NULL`, `created_at TEXT NOT NULL` | FK to `users`/`events`; composite FK `(race_category_id, event_id)` to category; `UNIQUE(user_id, event_id)` implements one category per event; unique `(id, event_id)` supports booking consistency. Valid entries use `Confirmed`. |
| `collection_slots` | `id`, `event_id INTEGER NOT NULL`, `starts_at TEXT NOT NULL`, `ends_at TEXT NOT NULL`, `capacity INTEGER NOT NULL`, `remaining_capacity INTEGER NOT NULL`, `status TEXT NOT NULL` | FK to `events`; `CHECK(starts_at < ends_at)`, non-negative/bounded capacity checks, `UNIQUE(event_id, starts_at)` if approved as the slot identity, and unique `(id, event_id)` for composite FKs. Slot must be preconfigured and future/in-window at booking time. |
| `bookings` | `id`, `race_entry_id INTEGER NOT NULL`, `event_id INTEGER NOT NULL`, `collection_slot_id INTEGER NOT NULL`, `status TEXT NOT NULL`, `created_at TEXT NOT NULL` | Composite FKs `(race_entry_id, event_id)` and `(collection_slot_id, event_id)`; `UNIQUE(race_entry_id)` implements one booking in the MVP without cancellation/rebooking. Successful bookings use `Booked`. |

## Relationships, access control and indexes

- One event owns categories and collection slots. Composite foreign keys make a category/slot from one event impossible to combine with an entry/booking for another event.
- Query a participant's entry/booking through `users.id` from the server session. Foreign keys record ownership, but route/service queries must constrain every read/write to that authenticated `user_id`.
- Enable `PRAGMA foreign_keys = ON` on every `sqlite3` connection; SQLite otherwise does not enforce declared FKs.
- SQLite automatically indexes primary keys and `UNIQUE` constraints. Do **not** add redundant indexes for `race_entries(user_id, event_id)` or `bookings(race_entry_id)` because their unique constraints already cover those lookups.
- Proposed non-redundant indexes are `race_categories(event_id, status)` and `collection_slots(event_id, status, starts_at)` for selecting configured, available records. Add more only after a measured need.

## Capacity and transaction strategy

Both category and collection-slot capacity use the same invariant: `0 <= remaining_capacity <= capacity`. Each capacity-sensitive write transaction uses `BEGIN IMMEDIATE` so SQLite obtains its write reservation before capacity state is relied upon. If SQLite returns a locking/busy error, the request must fail safely without a write, roll back/close the transaction, and return the approved retry-safe generic/conflict feedback; it must not assume a reservation or retry indefinitely.

For **Race Entry**, the transaction verifies authenticated user ownership, selected event/category consistency and approved date/status rules; conditionally updates the selected category only where `remaining_capacity > 0`; verifies that exactly one row was affected; inserts the unique `race_entries` row with the agreed confirmed MVP state in the same transaction; and commits only after all checks/inserts succeed. A duplicate, full category, validation, uniqueness, locking/busy or database failure rolls back the whole transaction, so it consumes no category capacity.

For **Kit Collection Booking**, the transaction verifies authenticated ownership of the confirmed entry, event/slot consistency, preconfigured slot status, approved UTC booking-window rules and a future UTC slot instant; conditionally updates the selected slot only where `remaining_capacity > 0`; verifies that exactly one row was affected; inserts the unique `bookings` row in the same transaction; and commits only after all checks/inserts succeed. Any validation, capacity, uniqueness, locking/busy or database failure rolls back the entire transaction, leaving neither a booking nor consumed slot capacity.

The `UNIQUE(race_entry_id)` design is intentionally simple for the MVP. If cancellation or rebooking is later introduced, a historical cancelled row would still block a new row. The team must then approve either a controlled update/reuse model or a schema change such as an active-booking representation; do not weaken the unique constraint prematurely.

## Seed-data validation

Initialization must validate every preconfigured record before it becomes selectable: `capacity >= 0`; initial `remaining_capacity == capacity`; `booking_opens_at` precedes `booking_closes_at`; each collection slot `starts_at` precedes `ends_at`; and every configured category/slot references a valid event. Timestamp values are parsed/validated in Python and converted to the selected UTC storage representation before insertion. Final event names, dates, capacities and account limits remain unspecified.

## Remaining OPEN item

- SRS v2.0 reconciliation remains pending. The approved baseline retains stored `remaining_capacity` for atomic decrement; any later redesign requires Technical Lead review.
