# Developer Handover — Shared Infrastructure + Local DEV-02/03 Authentication

**Status:** DEV-01 infrastructure is implemented and tested. Hu's F01 registration and F02 login/logout are implemented and tested locally on `feature/dev-02-03-authentication`; reviewer approval/publication are pending. Jin's race/booking source remains separate and is validated through a disposable integration snapshot.

**Authoritative requirements:** `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`.
**Approved configuration:** `docs/requirements/MVP_CONFIGURATION.md` (v1.1).

## 1. File ownership

| Files | Owner | Rule |
| --- | --- | --- |
| `app/__init__.py`, `app/config.py`, `app/db.py`, `app/seed.py`, `app/timeutil.py`, `app/cli.py`, `app/errors.py` | Yan | Shared infrastructure. Do not edit without review. |
| `app/templates/base.html`, `app/templates/404.html`, `app/templates/500.html`, `app/static/css/style.css` | Yan | Shared layout and styles. Extend it; do not fork or duplicate it. |
| `tests/conftest.py`, `pytest.ini`, `requirements*.txt`, `README.md`, architecture docs | Yan | Shared test and dependency setup. |
| `app/auth.py`, `app/templates/auth/`, `tests/test_auth.py` | Hu Rui | F01 registration, F02 login/logout, authentication guards. |
| `app/race.py`, `app/templates/race/`, `tests/test_race.py` | Jin Shihao | F03 race entry, F04 own-entry view. |
| `app/booking.py`, `app/templates/booking/`, `tests/test_booking.py` | Jin Shihao | F05 kit collection booking. |

Add a blueprint named `bp` in your module; the factory registers it automatically. Do not edit the factory to register blueprints.

## 2. EXISTING interfaces — implemented and tested

These are stable contracts you may rely on today.

| Interface | Location | Contract |
| --- | --- | --- |
| `create_app(test_config=None)` | `app/__init__.py` | Builds the app; rejects a missing secret; installs CSRF, error handlers, CLI and discovered blueprints. |
| `get_db()` | `app/db.py` | Per-app-context SQLite connection, `Row` factory, foreign keys ON. Never open your own connection. |
| `init_db()` | `app/db.py` | Creates the six-table schema idempotently. |
| `immediate_transaction(connection=None)` | `app/db.py` | `BEGIN IMMEDIATE`; commit on success, rollback on any exception or failed commit. Required for capacity writes. |
| `seed_mvp_data(connection=None)` | `app/seed.py` | Idempotent approved seed; `SeedConflictError` on conflicting configuration. |
| `get_seeded_event(db)` | `app/seed.py` | Returns the configured demo event; raises when missing or ambiguous; never creates data. |
| `utc_now()`, `utc_now_iso()`, `parse_utc()`, `format_utc()`, `to_local()`, `format_local()` | `app/timeutil.py` | Canonical UTC storage and `Asia/Kuala_Lumpur` display. |
| `is_slot_in_future(starts_at, *, now=None)` | `app/timeutil.py` | Strict future check with an injectable clock. |
| `is_in_booking_window(moment, opens_at, closes_at)` | `app/timeutil.py` | `opens_at <= moment < closes_at`; closing boundary is exclusive. |
| `is_booking_window_open(opens_at, closes_at, *, now=None)` | `app/timeutil.py` | Convenience wrapper using the current (or injected) instant. |
| `DomainError`, `CapacityExceeded`, `DuplicateRecord`, `UnknownRecord`, `WindowClosed` | `app/errors.py` | Safe conflict types for expected failures. |
| `init-db`, `seed-db` | `app/cli.py` | Schema creation and approved seeding. |
| Session key | `session["user_id"]` | The authenticated user id. Only `app/auth.py` writes it in production code. |
| Base template | `app/templates/base.html` | Blocks `title`, `content`, `scripts`; flashes rendered centrally. Add pages with `{% extends "base.html" %}`. |

## 3. Authentication interfaces — implemented locally by Hu Rui

`app/auth.py` now implements the agreed names below. No database schema or factory-registration changes were needed. `current_user()` is canonical; the former `get_current_user()` wording is superseded.

| Implemented interface | Purpose |
| --- | --- |
| `bp` blueprint | Registration, login and logout routes. |
| `current_user_id() -> int \| None` | Return the verified persisted user's id, or `None`. |
| `current_user() -> sqlite3.Row \| None` | Request-cached safe user columns through `get_db()`; reject invalid/deleted identities. No password hash is exposed. |
| `login_required(view)` | Redirect anonymous users to `GET /login`; never trust a submitted user id. |
| `login_user(user_id)` / `logout_user()` | Establish and clear the session identity. |
| Password hashing | `werkzeug.security.generate_password_hash` / `check_password_hash`; never store or render plaintext. |

Requirements: FR-01–FR-05, BR-01, BR-08. Validation policy: `MVP_CONFIGURATION.md` account section. Protected views must call `login_required`; Jin's modules may import it only after Hu delivers it.

Registration redirects to `/login` without auto-login. Login redirects to
`race.list_races` only when that endpoint is registered; otherwise `/login`
renders the signed-in identity and CSRF-protected logout. No `/account` route
or arbitrary `next` redirect is introduced. Login and logout clear the old
session. All feature forms must fetch a current CSRF token after either action.

For local interoperability, run `python scripts/check_auth_integration.py`.
The runner records Jin's exact cached branch SHA and auth-overlay hashes,
then runs both suites and real form-driven cross-module tests in `.tmp/`.
This evidence is not a merge, PR review or approval of either branch.

## 4. PROPOSED interfaces — Jin Shihao must implement (none exists yet)

`app/race.py` and `app/booking.py` are placeholders.

| Proposed interface | Purpose |
| --- | --- |
| `bp` blueprint | Race listing/entry/own-entry routes. |
| `get_confirmed_entry_for_user(user_id, event_id) -> sqlite3.Row \| None` | Entry eligibility contract consumed by booking. |
| `reserve_slot_for_entry(...)` (internal) | Ownership/event/window checks plus atomic capacity reservation and booking insert. |

Requirements: FR-07–FR-16, BR-02–BR-07. Use `get_seeded_event(get_db())` rather than assuming `event_id = 1`. Capacity writes must follow the shared transaction contract:

```sql
UPDATE race_categories
SET remaining_capacity = remaining_capacity - 1
WHERE id = ? AND remaining_capacity > 0;
-- require cursor.rowcount == 1, then INSERT the entry in the same transaction
```

If `rowcount` is not 1, raise `CapacityExceeded` and let the transaction roll back. The same pattern applies to `collection_slots` for bookings. Do not compute capacity in Python before the update.

## 5. Integration rules

1. Identity comes only from `session["user_id"]`; never from a form field, query string or path segment.
2. Use parameterized SQL only; never build SQL with string formatting.
3. Do not create your own connection manager, configuration loader, CSRF setup, time helper or seed routine.
4. Do not seed data inside a request handler; run `flask seed-db` instead.
5. Every state-changing form is POST with a CSRF token and follows POST/Redirect/GET with flash feedback.
6. Store UTC via `format_utc()`/`utc_now_iso()`; display with `format_local()`.
7. Raise `app.errors` types for expected conflicts and map them to safe messages; unexpected errors reach the generic 500 page. Never expose SQL, paths, credentials or another participant's data.
8. Extend `base.html`; do not add CSS/JavaScript frameworks or duplicate layout markup.
9. Tests must not disable CSRF globally and must not depend on execution order.

## 6. Test fixtures (implemented)

| Fixture | Purpose |
| --- | --- |
| `app` | Isolated app with its own SQLite file and schema. |
| `client` | Flask test client. |
| `db` | Database connection inside an active app context. |
| `seeded_event` | Approved event seeded; returns the event row. |
| `user_factory` | Persists a user with a securely hashed password. |
| `login_as(user)` | Test-only: writes `session["user_id"]`. Never used by application code. |
| `authenticated_client` | Client with a session backed by a real user row. |
| `csrf_token()` | Valid token for the test client's session. |
| `fixed_now` | Deterministic instant inside the approved booking window. |

## 7. Definition of done for a feature PR

- Linked requirement IDs and a short acceptance note.
- Feature tests in your own test file, passing with CSRF enabled.
- `python -m pytest -q` output attached; no regressions.
- No secrets, generated databases, `.venv` content or `.pytest_tmp` files added.
- Shared interfaces unchanged, or the change reviewed by Yan.
- Traceability matrix row updated with test evidence.
- Self-review plus one reviewer approval (Yan for integration/quality).

## 8. Handover checklist

- [x] Shared database layer, seed, time utilities, errors, template and fixtures implemented and tested.
- [x] Session key agreed (`user_id`); test-only login helper documented.
- [x] Interface ownership and file boundaries recorded.
- [x] Hu Rui: local authentication blueprint, guards and tests implemented; publication/review pending.
- [ ] Jin Shihao: race entry and booking blueprints, capacity transactions and tests.
- [ ] Yan Nachuan: integration review, traceability evidence and PR approval.
