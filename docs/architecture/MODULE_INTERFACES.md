# Module Interfaces — IMPLEMENTED SHARED CONTRACT + PROPOSED FEATURE ROUTES

**Status:** The shared interfaces in the first section are implemented and tested (DEV-01c). The feature routes and helpers below are **proposed** and not implemented; `app/auth.py`, `app/race.py` and `app/booking.py` are still placeholders. Pages are Jinja-rendered; successful form submissions follow POST/Redirect/GET (PRG). No SPA or public JSON API is proposed.

## Requirements baseline and shared response policy

The **MVP Development Baseline** is an approved team implementation decision: Email + Password login; registration collects `name`, `username`, `email`, password and password confirmation; valid entries are automatically `Confirmed`; booking requires that confirmed entry; one category and one `Booked` collection slot per participant per event; categories/slots are preconfigured with approved capacity; booking needs a future slot within the approved window; participants access only their own records; and F06 administration/cancellation/rebooking are deferred or excluded. SRS v2.0 reconciliation was completed in DEV-01c; the authoritative baseline is stored at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`.

| Situation | Consistent form/page response | Data effect |
| --- | --- | --- |
| Successful POST | PRG to the user's confirmation/view page with flash feedback. | Commit once. |
| Unauthenticated request | Redirect to `GET /login`; preserve only a validated safe next destination if supported. | No write. |
| Unauthorised record | Return a non-disclosing 404 page for another participant's record; do not reveal its ownership/existence. | No write. |
| Invalid/missing input or unknown selectable record | Re-render/redirect with field-safe validation feedback. | No write. |
| Duplicate/full/window conflict | Re-render/redirect with a clear conflict message. | No write; rollback any started transaction. |
| Unexpected database/server error | Generic error page/message; log only non-secret diagnostic detail under approved practice. | Rollback. |

Every state-changing form has CSRF protection. User identity always comes from the server-side session as `session["user_id"]` (exposed by the proposed `current_user_id()` helper); no form, query string or path value authorises acting for another user. Use parameterized SQL and server-side validation.

## Shared interfaces implemented in DEV-01 (stable contracts)

| Interface | Location | Contract |
| --- | --- | --- |
| `create_app(test_config=None)` | `app/__init__.py` | Factory; configuration precedence defaults → environment → `test_config`; rejects a missing secret; installs CSRF, error handlers, CLI and any feature blueprint that exists. |
| `get_db()` | `app/db.py` | Per-app-context `sqlite3` connection with `Row` factory and `PRAGMA foreign_keys = ON`. |
| `init_db()` | `app/db.py` | Creates the six-table schema idempotently; never drops or overwrites data. |
| `immediate_transaction(connection=None)` | `app/db.py` | `BEGIN IMMEDIATE`; commits on success, rolls back on any exception or failed commit. |
| `seed_mvp_data(connection=None)` | `app/seed.py` | Idempotent approved seed; raises `SeedConflictError` on conflicting configuration; reports extra records without deleting them. |
| `get_seeded_event(db)` | `app/seed.py` | Returns the configured demo event by natural key; raises when missing or ambiguous; never creates seed data. |
| `utc_now()`, `parse_utc()`, `format_utc()`, `to_local()`, `format_local()` | `app/timeutil.py` | Canonical UTC storage and `Asia/Kuala_Lumpur` display; naive datetimes are rejected. |
| `is_slot_in_future(starts_at, *, now=None)`, `is_in_booking_window(moment, opens_at, closes_at)`, `is_booking_window_open(opens_at, closes_at, *, now=None)` | `app/timeutil.py` | Future and window predicates with an injectable clock; the closing boundary is exclusive. |
| `DomainError`, `CapacityExceeded`, `DuplicateRecord`, `UnknownRecord`, `WindowClosed` | `app/errors.py` | Safe, user-reportable conflict types for feature routes. |
| `init-db`, `seed-db` | `app/cli.py` | Flask CLI commands for schema creation and approved seeding. |
| Session identity | `session["user_id"]` | Agreed key holding the authenticated user id; only `app/auth.py` may write it in production code. |
| Templates | `app/templates/base.html` | Blocks `title`, `content`, `scripts`; flash messages are rendered centrally. |

Feature modules must not create their own SQLite connection managers, configuration loaders or CSRF setup.

## Authentication module — Hu Rui（胡瑞）— PROPOSED, NOT IMPLEMENTED

> **Proposed interfaces.** `session["user_id"]`, `current_user_id()`, `current_user()` and `login_required` are the agreed names, but none exists yet. Jin must not import them until Hu delivers them; tests may set the session key only through the pytest fixture.

| Proposed route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /register` | None | Registration form | Public Jinja page. |
| `POST /register` | `name`, `username`, `email`, `password`, `password_confirmation`, CSRF token | PRG to login/approved success page | Name: trimmed 1–100; username: 3–30 ASCII letters/digits/underscore and case-insensitively unique; email: trimmed, format-valid and case-insensitively unique; password: at least 8 chars with letters and digits; confirmation must match. Hash password; do not add further password restrictions. |
| `GET /login` | None | Email + Password form | Public Jinja page. |
| `POST /login` | `email`, `password`, CSRF token | PRG to safe destination/own page; session established | Look up normalised email; use generic failure feedback for unknown email/wrong password; session stores minimal `user_id`. Depends on `users`, password verification, session and CSRF. |
| `POST /logout` | CSRF token | PRG to public page | Clears authenticated session; no state-changing GET. |
| `get_current_user()` (internal) | Server session | Verified user identity or no identity | Shared protected-route check; modules never trust submitted user IDs. |

## Race Entry module — Jin Shihao（金世皓）— PROPOSED, NOT IMPLEMENTED

> **Proposed interfaces.** The routes below and `get_confirmed_entry_for_user()` do not exist yet; `app/race.py` is a placeholder.

| Proposed route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /races` | None or approved display filter | Preconfigured available events/categories | Lists server-selected records only; exact display/status rules remain OPEN. |
| `GET /races/<event_id>/entry` | Event ID | Entry form or user's existing entry page | Login required; load categories belonging to that event only. |
| `POST /races/<event_id>/entry` | Category ID, CSRF token | PRG to own entry confirmation | Session user only; in a `BEGIN IMMEDIATE` transaction verify ownership/event/category and approved date/status rules, conditionally reserve category capacity where `remaining_capacity > 0`, require exactly one affected row, then insert entry and commit. Any failure rolls back. |
| `GET /my/race-entry/<event_id>` | Event ID | Current user's confirmed entry | Login required; query constrained to session user/event. |
| `get_confirmed_entry_for_user(user_id, event_id)` (internal) | Verified server user/event | Confirmed entry or typed no-entry result | Booking uses this contract; it does not accept client-claimed entry ownership. |

## Kit Collection Booking module — Jin Shihao（金世皓）— PROPOSED, NOT IMPLEMENTED

> **Proposed interfaces.** The routes below and `reserve_slot_for_entry()` do not exist yet; `app/booking.py` is a placeholder. Mapping booking-specific SQLite errors to user-facing messages is part of Jin's feature work.

| Proposed route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /races/<event_id>/collection-slots` | Event ID | Eligible preconfigured future slots | Login required; requires current user's confirmed entry; list only slots for the same event whose UTC instant is future and inside the approved UTC window; display converted to the event IANA timezone. |
| `POST /races/<event_id>/collection-booking` | Slot ID, CSRF token | PRG to own booking confirmation | Session user only; in a `BEGIN IMMEDIATE` transaction verify entry/slot event consistency, confirmed ownership and approved UTC future/window rule; conditionally reserve slot capacity where `remaining_capacity > 0`, require exactly one affected row, insert booking and commit. Any failure, including SQLite busy/lock, rolls back safely. |
| `GET /my/collection-booking/<event_id>` | Event ID | Current user's booking confirmation | Login required; join through entry owned by session user. |
| `reserve_slot_for_entry(entry_id, slot_id, user_id)` (internal) | Verified server IDs and transaction context | Booking ID or typed validation/conflict result | Owns entry ownership, event/window/future checks, capacity decrement, uniqueness and rollback. Never callable directly from browser input. |

## Module boundary sequence

1. Authentication validates Email + Password and establishes identity.
2. Race Entry uses that identity to create one confirmed category entry for the requested event and atomically consume category capacity.
3. Booking obtains the confirmed entry through the Race Entry internal contract, validates the same event/window/future UTC slot, then atomically consumes slot capacity and creates booking.
4. Shared database infrastructure is owned by Yan; Hu and Jin consume approved interfaces rather than duplicating session/connection/transaction helpers.

## OPEN interface choices

- Exact field validation limits (implementation detail), error wording and any status vocabulary beyond the approved `Confirmed`/`Booked` states.
- Final route names and whether safe post-login return destinations are needed.
- CSRF configuration details beyond the installed defaults.
- Feature implementations for F01–F05 remain open. SRS v2.0 reconciliation is complete; cancellation/rebooking remain excluded and intentionally not designed here.
