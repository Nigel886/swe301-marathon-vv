# Requirements Traceability Matrix

> Local status as of 2026-11-26 (DEV-02/03). Shared infrastructure and F01/F02 authentication are implemented. Publication/reviewer approval is pending. Business-route integration evidence comes from a disposable snapshot, not a merge into this branch.

**Legend:** Implemented = code exists · Tested = automated evidence exists · Proposed = agreed but not built · Not implemented = no code yet.

| Requirement ID | Requirement summary | Design / module | Test case ID | Test status | Evidence |
| --- | --- | --- | --- | --- | --- |
| FR-01–FR-03 | Registration, validation, password hashing | `app/auth.py` (Hu) | `test_auth.py`: registration, invalid/missing/boundary/password/duplicate/concurrent cases | **Implemented + Tested locally** | Hashed persisted record; no partial rows; CSRF-enabled real form tests |
| FR-04–FR-05 | Email/password login and logout | `app/auth.py` (Hu) | `test_auth.py`: login, generic failure, logout, CSRF rotation | **Implemented + Tested locally** | Verified identity, cleared old session, POST-only logout |
| FR-06, FR-17 | Administrator restrictions / read-only view | Deferred (F06) | — | **Deferred** | Excluded from MVP |
| FR-07–FR-11 | Race categories, entry creation and own-entry view | `app/race.py` (Jin) | — | **Not implemented** | Placeholder only |
| FR-12 | Participant cannot view another participant's record | Auth identity + separate race branch | `scripts/auth_integration_cases.py`: two real accounts | **Tested in integration snapshot; business routes not merged** | Other account receives 404; submitted user IDs cannot replace ownership |
| FR-13–FR-16 | Collection slots, eligibility, booking, confirmation | `app/booking.py` (Jin) | — | **Not implemented** | Placeholder only |
| FR-18 | Predefined configuration / seeded records | `app/seed.py`, `app/cli.py` | `test_seed.py`, `test_cli.py` | **Implemented + Tested** | 18 seed tests, 5 CLI tests |
| BR-01 | Authentication required for entry/booking | `app/auth.py`; separate business session guard | `test_auth.py`; `scripts/auth_integration_cases.py` | **Auth guard implemented; real routes tested in snapshot** | Anonymous/invalid/deleted identity rejected; logout removes current client access |
| BR-02 | One category per participant/event | `db.py` `UNIQUE(user_id, event_id)` | `test_database.py` | **Constraint tested; flow not implemented** | Duplicate-entry test |
| BR-03 | Valid entry is `Confirmed`; only confirmed entries book | `db.py` status CHECK; `app/race.py` | `test_database.py` | **Constraint tested; flow not implemented** | Status CHECK test |
| BR-04 | One active booking per event | `db.py` `UNIQUE(race_entry_id)` | `test_database.py` | **Constraint tested; flow not implemented** | Duplicate-booking test |
| BR-05 | Slot capacity never exceeded | `db.py` CHECK + transaction contract | `test_database.py` | **Data-layer tested; flow not implemented** | Capacity + two-connection tests |
| BR-06 | Capacities predefined per event | `app/seed.py` | `test_seed.py` | **Implemented + Tested** | Capacity totals 10/10/5 |
| BR-07 | Future slot inside booking window | `app/timeutil.py` | `test_time.py` | **Implemented + Tested (utility)** | Boundary tests; route not implemented |
| BR-08 | Own records only | Verified session identity; business queries remain event/user scoped | `test_auth.py`: forged identity; integration two-account case | **Identity implemented; business ownership tested in snapshot** | No client-supplied identity authorises access |
| NFR-02 | Deny unauthenticated access and other users' records | `app/auth.py` + separate business routes | `test_auth.py`; integration cases | **Auth implemented; real routes tested in snapshot** | Invalid session types, deleted account, logout and cross-account cases |
| NFR-03 | One-way password hashing | `app/auth.py` (Hu) | `test_auth.py`, `test_fixtures.py` | **Implemented + Tested locally** | Registration writes verifiable hash; hash/password excluded from views/session |
| NFR-05 | No overbooking under competing requests | `app/db.py` transaction contract | `test_database.py` | **Data-layer tested** | Two-connection test; feature rules pending |
| — | CSRF enforcement | `app/__init__.py` (`CSRFProtect`) | `test_config.py` | **Implemented + Tested** | Reject-without-token and accept-with-token tests |
| — | 404/500 handling | `app/errors.py`, templates | `test_errors.py` | **Implemented + Tested** | Rendered pages, no internal detail leaked |
| — | Base template / flash messages | `app/templates/base.html` | `test_templates.py` | **Implemented + Tested** | Blocks, accessibility, flash rendering |

## Reproducible local evidence

- Standalone command: `.venv/Scripts/python.exe -m pytest -q`.
- Integration command: `.venv/Scripts/python.exe scripts/check_auth_integration.py`.
- The runner records business SHA `14155f482dbbd04c4c6d00641a0d07bb1f4903ba`, overlay hashes, console output and JUnit XML under ignored `.tmp/dev02-03/`; `latest-integration.json` locates the latest result.
- DEV-04/05 are not marked implemented on this branch. Integration checks do not substitute for business-code review or acceptance.
