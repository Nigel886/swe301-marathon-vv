# Requirements Traceability Matrix

> Shared infrastructure plus local DEV-04 and DEV-05 evidence. Race and booking tests use the agreed authenticated-session fixture pending the DEV-02 and DEV-03 integration.

**Legend:** Implemented = code exists · Tested = automated evidence exists · Proposed = agreed but not built · Not implemented = no code yet.

| Requirement ID | Requirement summary | Design / module | Test case ID | Test status | Evidence |
| --- | --- | --- | --- | --- | --- |
| FR-01–FR-05 | Registration, password hashing, login/logout | `app/auth.py` (Hu) | — | **Not implemented** | Placeholder only |
| FR-06, FR-17 | Administrator restrictions / read-only view | Deferred (F06) | — | **Deferred** | Excluded from MVP |
| FR-07–FR-11 | Race categories, entry creation and own-entry view | `app/race.py` (Jin) | `test_race_booking.py` | **Implemented + Tested** | Entry/confirmation, invalid category, duplicate and capacity |
| FR-12 | Participant cannot view another participant's record | `app/race.py`, `app/booking.py` | `test_race_booking.py` | **Implemented + Tested** | A second participant receives 404 on both confirmation views |
| FR-13–FR-16 | Collection slots, eligibility, booking, confirmation | `app/booking.py` (Jin) | `test_race_booking.py` | **Implemented + Tested** | Local slot display, rejected requests and persisted confirmation |
| FR-18 | Predefined configuration / seeded records | `app/seed.py`, `app/cli.py` | `test_seed.py`, `test_cli.py` | **Implemented + Tested** | 12 seed tests, 4 CLI tests |
| BR-01 | Authentication required for entry/booking | `app/participant.py` | `test_race_booking.py` | **Feature guard tested** | Anonymous submissions redirect to `/login` |
| BR-02 | One category per participant/event | `app/race.py`, `app/db.py` | `test_database.py`, `test_race_booking.py` | **Implemented + Tested** | Duplicate and separate-event entries |
| BR-03 | Valid entry is `Confirmed` and only confirmed entries book | `app/race.py`, `app/booking.py` | `test_race_booking.py` | **Implemented + Tested** | Entry confirmation and ineligible booking rejection |
| BR-04 | One active booking per event | `app/booking.py`, `app/db.py` | `test_database.py`, `test_race_booking.py` | **Implemented + Tested** | Duplicate and separate-event bookings |
| BR-05 | Slot capacity never exceeded | `app/booking.py`, `app/db.py` | `test_race_booking.py` | **Implemented + Tested** | Concurrent last place and capacity rollback |
| BR-06 | Capacities predefined per event | `app/seed.py` | `test_seed.py` | **Implemented + Tested** | Capacity totals 10/10/5 |
| BR-07 | Future slot inside booking window | `app/timeutil.py`, `app/booking.py` | `test_time.py`, `test_race_booking.py` | **Implemented + Tested** | Rejects at exclusive close and at slot start |
| BR-08 | Own records only | `app/race.py`, `app/booking.py` | `test_race_booking.py` | **Implemented + Tested** | Both confirmation views scoped to session user |
| NFR-02 | Deny unauthenticated access and other users' records | `app/participant.py`, `app/race.py`, `app/booking.py` | `test_race_booking.py` | **Feature guard tested** | Anonymous and different-user checks |
| NFR-03 | One-way password hashing | `app/auth.py` (Hu); test factory hashes | `test_fixtures.py` | **Partially tested** | Factory uses `generate_password_hash`; registration not implemented |
| NFR-05 | No overbooking under competing requests | `app/booking.py`, `app/db.py` | `test_database.py`, `test_race_booking.py` | **Implemented + Tested** | Two contenders for one remaining collection place |
| — | CSRF enforcement | `app/__init__.py` (`CSRFProtect`) | `test_config.py` | **Implemented + Tested** | Reject-without-token and accept-with-token tests |
| — | 404/500 handling | `app/errors.py`, templates | `test_errors.py` | **Implemented + Tested** | Rendered pages, no internal detail leaked |
| — | Base template / flash messages | `app/templates/base.html` | `test_templates.py` | **Implemented + Tested** | Blocks, accessibility, flash rendering |
