# Requirements Traceability Matrix

> Status as of DEV-01c. Only shared infrastructure is implemented; participant features are not.

**Legend:** Implemented = code exists · Tested = automated evidence exists · Proposed = agreed but not built · Not implemented = no code yet.

| Requirement ID | Requirement summary | Design / module | Test case ID | Test status | Evidence |
| --- | --- | --- | --- | --- | --- |
| FR-01–FR-05 | Registration, password hashing, login/logout | `app/auth.py` (Hu) | — | **Not implemented** | Placeholder only |
| FR-06, FR-17 | Administrator restrictions / read-only view | Deferred (F06) | — | **Deferred** | Excluded from MVP |
| FR-07–FR-11 | Race categories, entry creation and own-entry view | `app/race.py` (Jin) | — | **Not implemented** | Placeholder only |
| FR-12 | Participant cannot view another participant's record | `app/auth.py` + `app/race.py` | — | **Not implemented** | Schema supports ownership; no route exists |
| FR-13–FR-16 | Collection slots, eligibility, booking, confirmation | `app/booking.py` (Jin) | — | **Not implemented** | Placeholder only |
| FR-18 | Predefined configuration / seeded records | `app/seed.py`, `app/cli.py` | `test_seed.py`, `test_cli.py` | **Implemented + Tested** | 12 seed tests, 4 CLI tests |
| BR-01 | Authentication required for entry/booking | `app/auth.py` (Hu) | — | **Not implemented** | Guard proposed |
| BR-02 | One category per participant/event | `db.py` `UNIQUE(user_id, event_id)` | `test_database.py` | **Constraint tested; flow not implemented** | Duplicate-entry test |
| BR-03 | Valid entry is `Confirmed`; only confirmed entries book | `db.py` status CHECK; `app/race.py` | `test_database.py` | **Constraint tested; flow not implemented** | Status CHECK test |
| BR-04 | One active booking per event | `db.py` `UNIQUE(race_entry_id)` | `test_database.py` | **Constraint tested; flow not implemented** | Duplicate-booking test |
| BR-05 | Slot capacity never exceeded | `db.py` CHECK + transaction contract | `test_database.py` | **Data-layer tested; flow not implemented** | Capacity + two-connection tests |
| BR-06 | Capacities predefined per event | `app/seed.py` | `test_seed.py` | **Implemented + Tested** | Capacity totals 10/10/5 |
| BR-07 | Future slot inside booking window | `app/timeutil.py` | `test_time.py` | **Implemented + Tested (utility)** | Boundary tests; route not implemented |
| BR-08 | Own records only | `app/auth.py` (Hu) | — | **Not implemented** | Proposed ownership rule |
| NFR-02 | Deny unauthenticated access and other users' records | `app/auth.py` | — | **Not implemented** | Proposed guard |
| NFR-03 | One-way password hashing | `app/auth.py` (Hu); test factory hashes | `test_fixtures.py` | **Partially tested** | Factory uses `generate_password_hash`; registration not implemented |
| NFR-05 | No overbooking under competing requests | `app/db.py` transaction contract | `test_database.py` | **Data-layer tested** | Two-connection test; feature rules pending |
| — | CSRF enforcement | `app/__init__.py` (`CSRFProtect`) | `test_config.py` | **Implemented + Tested** | Reject-without-token and accept-with-token tests |
| — | 404/500 handling | `app/errors.py`, templates | `test_errors.py` | **Implemented + Tested** | Rendered pages, no internal detail leaked |
| — | Base template / flash messages | `app/templates/base.html` | `test_templates.py` | **Implemented + Tested** | Blocks, accessibility, flash rendering |
