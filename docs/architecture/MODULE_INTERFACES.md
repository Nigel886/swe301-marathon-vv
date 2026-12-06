# Module Interfaces

**Status:** DEV-01 provides shared infrastructure. DEV-02 and DEV-03 provide authentication. DEV-04 and DEV-05 provide the race and booking routes below. Pages use Jinja and successful submissions follow POST/Redirect/GET (PRG).

## Requirements baseline and shared response policy

The **MVP Development Baseline** is an approved team implementation decision: Email + Password login; registration collects `name`, `username`, `email`, password and password confirmation; valid entries are automatically `Confirmed`; booking requires that confirmed entry; one category and one `Booked` collection slot per participant per event; categories/slots are preconfigured with approved capacity; booking needs a future slot within the approved window; participants access only their own records; and F06 administration/cancellation/rebooking are deferred or excluded. SRS v2.0 reconciliation was completed in DEV-01c; the authoritative baseline is stored at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`.

| Situation | Consistent form/page response | Data effect |
| --- | --- | --- |
| Successful POST | PRG to the user's confirmation/view page with flash feedback. | Commit once. |
| Unauthenticated request | Redirect to `GET /login`; preserve only a validated safe next destination if supported. | No write. |
| Unauthorised record | Return a non-disclosing 404 page for another participant's record; do not reveal its ownership/existence. | No write. |
| Invalid/missing input or unknown selectable record | Re-render/redirect with field-safe validation feedback. | No write. |
| Duplicate/full/window conflict | Re-render/redirect with a clear conflict message. | No write; rollback any started transaction. |
| SQLite busy or locked on a race or booking route | HTTP 503 with `Retry-After: 1`, a friendly retry message and a link to the race list. | Rolls back any started transaction. The user can return and retry the action. |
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

## Authentication module — Hu Rui（胡瑞）

`app/auth.py` exports `bp`, `current_user_id()`, `current_user()`, `login_required(view)`, `login_user(user_id)` and `logout_user()`. The factory discovers `bp` automatically. `current_user()` caches only safe user columns for the current request, verifies the database row exists, and clears invalid session identities. `current_user_id()` returns that verified id or `None`. Only auth writes the production `session["user_id"]`; CSRF tokens/flash messages are separate session metadata. `current_user()` is the canonical helper name; there is no `get_current_user()` alias.

| Implemented route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /register` | None | Registration form | Public Jinja page. |
| `POST /register` | `name`, `username`, `email`, `password`, `password_confirmation`, CSRF token | 303 to `/login` on success; 200 form with errors otherwise | Trim name/username/email; normalise email and validate syntax without DNS. Name 1–100; username 3–30 ASCII letters/digits/underscore; case-insensitive username/email uniqueness. Password at least 8 chars with letters and digits, never trimmed; confirmation matches. Hash and insert atomically; duplicate failure leaves no partial row. No auto-login. |
| `GET /login` | None | Email + Password form, or signed-in state | Signed-in state displays only the current user's identity and sign-out button. |
| `POST /login` | `email`, `password`, CSRF token | 303 to `race.list_races` (`/races`) when registered; otherwise 303 to `/login` | Normalise email; verify password hash; generic unknown-account/wrong-password feedback. Clear old session before setting verified `user_id`. No client-supplied redirect destination is used. |
| `POST /logout` | CSRF token | PRG to public page | Clears authenticated session; no state-changing GET. |
| `current_user()` / `current_user_id()` | Signed session | Persisted identity or `None` | Reject non-integer, boolean, out-of-range and deleted-user identities. Never derive ownership from a submitted user ID. |
| `login_required(view)` | Decorated view | View result or 302 to `/login` | Recheck identity on every request. Business queries still constrain their records to this identity. |

All auth POSTs require CSRF; `GET /logout` returns 405. Login/logout replace the
current browser session, so forms from before login must obtain a new token.
Auth responses use `Cache-Control: no-store`.

## Race Entry module — Jin Shihao（金世皓）

Race and booking routes use DEV-03's `login_required` and `current_user()`. DEV-03 manages the authenticated session and serves `/login`.

| Implemented route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /races` | None | Preconfigured events, categories and remaining places | Login required. |
| `GET /races/<event_id>/entry` | Event ID | Entry form or user's existing entry page | Login required; load categories belonging to that event only. |
| `POST /races/<event_id>/entry` | `category_id`, CSRF token | PRG to own entry confirmation | Session user only. In one `BEGIN IMMEDIATE` transaction, check event/category consistency and duplicate entries, conditionally decrement capacity, then insert and commit the confirmed entry. |
| `GET /my/race-entry/<event_id>` | Event ID | Current user's confirmed entry | Login required; query constrained to session user/event. |
| `get_confirmed_entry_for_user(user_id, event_id)` (internal) | Verified server user/event | Confirmed entry or typed no-entry result | Booking uses this contract; it does not accept client-claimed entry ownership. |

## Kit Collection Booking module — Jin Shihao（金世皓）

| Implemented route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /races/<event_id>/collection-slots` | Event ID | Eligible future collection slots or booking status | Login required. Available choices require a confirmed event entry and an open booking window. Slot times are shown in the event timezone. |
| `POST /races/<event_id>/collection-booking` | `slot_id`, CSRF token | PRG to own booking confirmation | Session user only. In one `BEGIN IMMEDIATE` transaction, check confirmed ownership, event, window, future slot and duplicates, decrement remaining capacity conditionally, then insert and commit the booking. |
| `GET /my/collection-booking/<event_id>` | Event ID | Current user's booking confirmation | Login required; join through entry owned by session user. |
| `reserve_slot_for_entry(entry_id, slot_id, user_id)` (internal) | Verified server IDs and transaction context | Booking ID or typed validation/conflict result | Owns entry ownership, event/window/future checks, capacity decrement, uniqueness and rollback. Never callable directly from browser input. |

## Module boundary sequence

1. Authentication validates Email + Password and establishes identity.
2. Race Entry uses that identity to create one confirmed category entry for the requested event and atomically consume category capacity.
3. Booking obtains the confirmed entry through the Race Entry internal contract, validates the same event/window/future UTC slot, then atomically consumes slot capacity and creates booking.
4. Shared database infrastructure is owned by Yan; Hu and Jin consume approved interfaces rather than duplicating session/connection/transaction helpers.

## OPEN interface choices

- Registration limits are approved and implemented; auth messages/UX await review. Business-route validation/error wording remains with its feature review.
- Auth uses the agreed route names and the existing race-list endpoint; client-supplied post-login return destinations are not supported. Any later addition needs a documented safe-redirect policy.
- CSRF configuration details beyond the installed defaults.
- SRS v2.0 reconciliation is complete. Cancellation and rebooking remain deferred.
