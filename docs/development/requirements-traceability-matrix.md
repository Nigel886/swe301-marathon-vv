# Requirements Traceability Matrix

> Integrated DEV-02 through DEV-05 on the race-booking review branch.

**Legend:** Implemented = code exists · Tested = automated evidence exists · Proposed = agreed but not built · Not implemented = no code yet.

| Requirement ID | Requirement summary | Design / module | Test case ID | Test status | Evidence |
| --- | --- | --- | --- | --- | --- |
| FR-01–FR-03 | Registration, validation, password hashing | `app/auth.py` (Hu) | `test_auth.py`: registration, invalid/missing/boundary/password/duplicate/concurrent cases | **Implemented + Tested locally** | Hashed persisted record; no partial rows; CSRF-enabled real form tests |
| FR-04–FR-05 | Email/password login and logout | `app/auth.py` (Hu) | `test_auth.py`: login, generic failure, logout, CSRF rotation | **Implemented + Tested locally** | Verified identity, cleared old session, POST-only logout |
| FR-06, FR-17 | Administrator restrictions / read-only view | Deferred (F06) | — | **Deferred** | Excluded from MVP |
| FR-07–FR-11 | Race categories, entry creation and own-entry view | `app/race.py` (Jin) | `test_race_booking.py` | **Implemented + Tested** | Entry/confirmation, invalid category, duplicate and capacity |
| FR-12 | Participant cannot view another participant's record | `app/race.py`, `app/booking.py` | `test_race_booking.py`, `test_auth_integration.py` | **Implemented + Tested** | A second participant receives 404 on both confirmation views |
| FR-13–FR-16 | Collection slots, eligibility, booking, confirmation | `app/booking.py` (Jin) | `test_race_booking.py` | **Implemented + Tested** | Local slot display, rejected requests and persisted confirmation |
| FR-18 | Predefined configuration / seeded records | `app/seed.py`, `app/cli.py` | `test_seed.py`, `test_cli.py` | **Implemented + Tested** | 18 seed tests, 5 CLI tests |
| BR-01 | Authentication required for entry/booking | `app/auth.py` | `test_race_booking.py`, `test_auth_integration.py` | **Implemented + Tested** | Anonymous submissions redirect to `/login` |
| BR-02 | One category per participant/event | `app/race.py`, `app/db.py` | `test_database.py`, `test_race_booking.py` | **Implemented + Tested** | Duplicate and separate-event entries |
| BR-03 | Valid entry is `Confirmed` and only confirmed entries book | `app/race.py`, `app/booking.py` | `test_race_booking.py` | **Implemented + Tested** | Entry confirmation and ineligible booking rejection |
| BR-04 | One active booking per event | `app/booking.py`, `app/db.py` | `test_database.py`, `test_race_booking.py` | **Implemented + Tested** | Duplicate and separate-event bookings |
| BR-05 | Slot capacity never exceeded | `app/booking.py`, `app/db.py` | `test_race_booking.py` | **Implemented + Tested** | Concurrent last place and capacity rollback |
| BR-06 | Capacities predefined per event | `app/seed.py` | `test_seed.py` | **Implemented + Tested** | Capacity totals 10/10/5 |
| BR-07 | Future slot inside booking window | `app/timeutil.py`, `app/booking.py` | `test_time.py`, `test_race_booking.py` | **Implemented + Tested** | Rejects at exclusive close and at slot start |
| BR-08 | Own records only | `app/race.py`, `app/booking.py` | `test_race_booking.py`, `test_auth_integration.py` | **Implemented + Tested** | Both confirmation views scoped to session user |
| NFR-02 | Deny unauthenticated access and other users' records | `app/auth.py`, `app/race.py`, `app/booking.py` | `test_race_booking.py`, `test_auth_integration.py` | **Implemented + Tested** | Anonymous and different-user checks |
| NFR-03 | One-way password hashing | `app/auth.py` (Hu) | `test_auth.py`, `test_fixtures.py` | **Implemented + Tested locally** | Registration writes verifiable hash; hash/password excluded from views/session |
| NFR-05 | No overbooking under competing requests | `app/booking.py`, `app/db.py` | `test_database.py`, `test_race_booking.py` | **Implemented + Tested** | Two contenders for one remaining collection place |
| — | CSRF enforcement | `app/__init__.py` (`CSRFProtect`) | `test_config.py` | **Implemented + Tested** | Reject-without-token and accept-with-token tests |
| — | 404/500 handling | `app/errors.py`, templates | `test_errors.py` | **Implemented + Tested** | Rendered pages, no internal detail leaked |
| — | Base template / flash messages | `app/templates/base.html` | `test_templates.py` | **Implemented + Tested** | Blocks, accessibility, flash rendering |

## Reproducible local evidence

- Full suite: `python -m pytest -q`.
- Integrated participant flow: `python -m pytest -q tests/test_auth_integration.py`. Exercises registration, login, race entry, booking, logout and participant isolation with CSRF enabled.
- Busy and locked SQLite requests: `python -m pytest -q tests/test_race_booking.py -k busy`. A competing writer triggers a safe HTTP 503 and leaves records and capacity intact. Submitting again after the lock is released succeeds.
