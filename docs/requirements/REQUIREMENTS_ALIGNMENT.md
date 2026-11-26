# Requirements Alignment — SRS v2.0 RECONCILED (DEV-01c)

**Status:** Reconciled against SRS v2.0 in DEV-01c. Local DEV-02/03 adds F01/F02 authentication; review/publication is pending. Business-route source remains separate.

**Primary source:** `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`, *Software Requirements Specification (SRS), Marathon Race Entry and Kit Collection Booking System*, Version 2.0 consolidated alignment edition, 13 November 2026. It preserves the FR/BR wording and identifiers of SRS v1.0 and lists the approved TECH-01 implementation decisions as explicit supplements. SRS v1.0 remains in `docs/requirements/` as historical material.

The source preserves the FR/BR IDs from v0.3, carried unchanged through v1.0 into v2.0. Requirement wording below is extracted from the SRS and is not paraphrased. “Required” means required by the approved baseline for its stated MVP/core scope.

## Architecture and ownership key

| Component | Primary owner | Verification style |
| --- | --- | --- |
| Shared database/configuration/test infrastructure | Yan Nachuan（严纳川） | Schema, seed-validation, transaction and integration tests |
| Authentication module | Hu Rui（胡瑞） | Flask-client registration/login/logout/access-control tests |
| Race Entry module | Jin Shihao（金世皓） | Flask-client category, duplicate, capacity and own-entry tests |
| Kit Collection Booking module | Jin Shihao（金世皓） | Flask-client eligibility/window/duplicate/capacity/rollback tests |
| Administrator read-only view, if later approved | Deferred from MVP; owner OPEN | Role/record-access tests and PR review if later introduced |

## Functional requirements

| ID | SRS v1.0 wording | Architecture component | Responsible Developer | Proposed verification | Priority / MVP treatment |
| --- | --- | --- | --- | --- | --- |
| FR-01 | The system shall allow participants to create an account with name, email address and password. | Authentication; `users` | Hu | Valid registration test; persisted account has required fields | Required / core F01 |
| FR-02 | The system shall reject missing mandatory fields, invalid email format and duplicate email addresses. | Authentication; validation and `UNIQUE(email)` | Hu | Equivalence/invalid-email/missing-field/duplicate-email tests | Required / core F01 |
| FR-03 | The system shall securely hash passwords rather than store them in plaintext. | Authentication; password utility | Hu | Controlled test database inspection; response does not expose hash | Required / core F01 |
| FR-04 | The system shall authenticate registered users using email address and password. | Authentication; server session | Hu | Valid login/session test | Required / core F02 |
| FR-05 | The system shall reject incorrect credentials and shall support logout. | Authentication | Hu | Unknown/wrong-password and logout/session-clear tests | Required / core F02 |
| FR-06 | The system shall restrict administrator-only records and operations to authorised administrator accounts. | Deferred administrator authorisation boundary | Deferred with F06 UI | Role/record-access tests if an administrator route is later introduced | Deferred in approved MVP; required if administrator operations exist |
| FR-07 | The system shall display race categories and remaining registration places from the predefined event configuration. | Race Entry; `race_categories` | Jin | Seed/listing test showing configured categories and remaining places | Required / core F03 |
| FR-08 | The system shall allow an authenticated participant to submit one entry for one available race category in an event. | Race Entry; `race_entries` | Jin | Authenticated valid-entry test | Required / core F03 |
| FR-09 | The system shall reject missing required entry details, full race categories and additional category entries for the same participant and event. | Race Entry; constraints and capacity transaction | Jin | Missing/full/duplicate-entry tests, including no consumed capacity on failure | Required / core F03 |
| FR-10 | A valid race entry shall be confirmed automatically in the initial implementation and linked to its participant and event. | Race Entry; entry status/relations | Jin | Valid entry confirmation and participant/event link test | Required / core F03 |
| FR-11 | The system shall display a participant’s own registered category and entry confirmation status. | Race Entry own-entry view | Jin | Owner can view own category/status test | Required / lightweight F04 |
| FR-12 | A participant shall not be able to view another participant’s registration record. | Authentication + Race Entry ownership checks | Hu/Jin | Cross-user direct-URL/request test | Required / lightweight F04 |
| FR-13 | The system shall display available collection dates, time slots and remaining places for the selected event. | Booking; `collection_slots` | Jin | Event-scoped slot listing and remaining-place test | Required / core F05 |
| FR-14 | Only participants with a confirmed entry shall be allowed to hold one active collection-slot booking per event. | Race Entry/Booking internal interface; `UNIQUE(race_entry_id)` | Jin | No-entry/unconfirmed/duplicate-booking eligibility tests | Required / core F05 |
| FR-15 | The system shall reject an additional booking for the same event, a full or invalid slot, or a slot outside the permitted booking window. | Booking; UTC window/capacity transaction | Jin | Duplicate/full/invalid/window boundary tests | Required / core F05 |
| FR-16 | For a successful booking, the system shall store the slot against the participant’s event entry and show a confirmation. | Booking confirmation; `bookings` | Jin | Persisted entry-slot relationship and confirmation-view test | Required / core F05 |
| FR-17 | If the planned basic administration view is implemented, authorised administrators shall be able to review participant entry and collection booking records. | Deferred read-only administration view | Deferred with F06 UI | Role-gated list/detail review test if implemented | Optional/deferred F06 |
| FR-18 | The system shall load predefined race categories, registration limits, collection times and slot capacities from predefined event configuration or seeded database records; no administrator configuration-editing interface is required for the MVP. | Shared seed/configuration; Race Entry and Booking display | Yan shared infrastructure; Jin consumes | Seed-data validation and configured-record listing tests | Required / MVP preconfiguration; admin editing excluded |

## Business rules

| ID | SRS v1.0 wording | Architecture component | Responsible Developer | Proposed verification | Priority / MVP treatment |
| --- | --- | --- | --- | --- | --- |
| BR-01 | A participant must be authenticated to submit a race entry or book a collection slot. | Authentication guard; Race Entry; Booking | Hu provides guard; Jin consumes it | Anonymous entry/booking requests make no changes | Required / MVP |
| BR-02 | One participant may enter only one race category within the same marathon event. Additional entries in that event are rejected; entries in distinct events are treated separately. | `UNIQUE(user_id, event_id)`; Race Entry | Jin; Yan reviews constraint | Same-event duplicate rejected; different-event entry allowed in schema test | Required / MVP |
| BR-03 | A valid submitted entry is immediately Confirmed for the initial build; only Confirmed entries qualify for kit collection booking. | Race Entry status; Booking eligibility | Jin | Automatic-confirmation and unconfirmed/no-entry booking rejection tests | Required / MVP |
| BR-04 | A participant may hold at most one active kit collection booking per event. Duplicate bookings are rejected. | Booking; `UNIQUE(race_entry_id)` in one-entry MVP | Jin; Yan reviews constraint | Second booking rejected with unchanged capacity | Required / MVP |
| BR-05 | Slot booking is rejected at zero remaining capacity; confirmed bookings must not exceed configured slot capacity. | Booking capacity transaction | Jin; Yan reviews transaction tests | Last-place/full-slot and concurrent contender tests | Required / MVP |
| BR-06 | Race categories, registration limits, collection dates and slot capacities are predefined per event; sample values are test settings, not claims about any real marathon. | Seed/configuration | Yan shared infrastructure; Jin consumes | Seed validation and event-scoped configuration tests | Required / MVP; approved team demo values |
| BR-07 | Booking shall be restricted to valid future collection slots within the configured booking window. Event timezone and dates must be specified in the configuration. | Booking; UTC storage/event timezone display | Jin; Yan reviews time policy | Before/open/close/future/past-slot boundary tests | Required / MVP |
| BR-08 | Participants may access only their own records. Administrator review permissions are separate from participant permissions. | Authentication/authorisation; own-entry/booking views | Hu/Jin; Yan review | Cross-user and participant/admin permission tests | Required / MVP |

## Comparison with TECH-01 architecture

| Finding | Alignment or conflict | Required action before/with TECH-02 |
| --- | --- | --- |
| Flask/Jinja/SQLite modular monolith, preconfigured event data, session-derived identity, composite event consistency and `BEGIN IMMEDIATE` capacity transactions | Aligned with FR-07–18 and BR-01–08. | Retain architecture. Implement only after review/approval. |
| Automatic confirmed entry, one category per user/event, one booking per confirmed entry, future/window checks and ownership controls | Aligned with FR-08–16 and BR-02–08. | Retain constraints and tests defined in architecture drafts. |
| `users.username` and username validation | **Approved supplement (explicit in SRS v2.0), not original v1.0 requirement text.** SRS v1.0 required name, email and password; v2.0 lists the username policy as an approved TECH-01 supplement. | Implement the approved field/validation policy; do not add further password restrictions. |
| Administrator role/schema/interface | F06 is deferred in the approved MVP. FR-06/17 become applicable if administrator records/routes are later introduced. | No administrator UI/route in TECH-02 baseline; define role representation before any future F06 implementation. |
| Five collection slots, capacity 25 total, matching category capacity 25 | Aligned with BR-05/06 as approved team demo configuration. SRS calls sample values test settings, not real-marathon claims. | Seed/validate approved values in TECH-02. |
| No payment, race timing, configuration editor or booking modification | Aligned. SRS excludes payment/timing and says no config editor is required; slot modification is optional, not MVP. | Retain exclusions. |
| F06 treatment | SRS says F06 is planned read-only review and may be deferred; FR-17 is conditional. | Deferred in approved MVP. |

## Implementation status (local DEV-02/03)

Shared infrastructure and **F01 registration / F02 login/logout** are implemented locally. No business-route source is merged into this branch.

| Area | Status | Evidence |
| --- | --- | --- |
| Six-table schema and integrity constraints | Implemented and tested | `app/db.py`, `tests/test_database.py` |
| Approved predefined configuration and seeding (FR-18, BR-06) | Implemented and tested (sequential idempotency) | `app/seed.py`, `app/cli.py`, `tests/test_seed.py`, `tests/test_cli.py` |
| UTC storage, Asia/Kuala_Lumpur display, future/window checks (BR-07 foundation) | Implemented and tested | `app/timeutil.py`, `tests/test_time.py` |
| Application factory, configuration, secret handling, CSRF | Implemented and tested | `app/__init__.py`, `app/config.py`, `tests/test_config.py` |
| Domain error types, 404/500 pages, base template | Implemented and tested | `app/errors.py`, `app/templates/`, `tests/test_errors.py`, `tests/test_templates.py` |
| Shared pytest fixtures | Implemented and tested | `tests/conftest.py`, `tests/test_fixtures.py` |
| FR-01–FR-05 registration/authentication | Implemented and tested locally; review pending | `app/auth.py`, auth templates, `tests/test_auth.py` |
| FR-07–FR-16 race/booking features | Not merged on this branch; interoperability tested in disposable snapshot | `scripts/check_auth_integration.py`, `scripts/auth_integration_cases.py` |

FR-02 now has server-side validation and registration tests, including database uniqueness and rollback. FR-09/12/14 and BR-02–BR-05 still need the separate business routes for implementation; integration-snapshot evidence is labelled separately from this branch's implemented features.

## Requirements status and remaining blockers

- **Authoritative source:** SRS v2.0 aligned baseline, 13 November 2026, stored at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`. SRS v1.0 is retained as historical material.
- **Reconciled:** DEV-01c. FR/BR wording is unchanged from v1.0; approved supplements are explicit in the document.
- **Approved team decisions:** username/account policy, F06 deferral, `Confirmed`/`Booked` statuses, event configuration, cancellation/rebooking exclusion, timezone convention and Flask-WTF `CSRFProtect`.
- **Remaining:** review of the implemented auth messages/UX (OPEN-02), publication and integration of F01/F02, and business-module review/integration. Registration uses the approved letters-and-digits password policy; the provisional special-character wording in Issue #2 is not an extra requirement. Login uses Email + Password, as the baseline specifies despite provisional Username/Email wording in Issue #3.
- **Traceability:** infrastructure evidence is recorded in `docs/development/requirements-traceability-matrix.md`; feature evidence is attached as each feature is implemented.
