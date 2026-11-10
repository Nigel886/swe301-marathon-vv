# TECH-01 Developer Handover — DRAFT

**Status:** DRAFT for review by Yan Nachuan（严纳川） before feature implementation. This handover allocates responsibilities; it does not start business development or replace an approved SRS.

## Shared preparation and boundaries

| Shared item | Technical Lead / Test Leader: Yan Nachuan（严纳川） | Developer contribution boundary |
| --- | --- | --- |
| Architecture and interfaces | Maintain approved MVP Development Baseline v1.0, protect module contracts and record decisions/traceability. | Hu/Jin implement their own assigned module behavior; do not copy external code. |
| Shared infrastructure | May implement shared database infrastructure, configuration and common security/test utilities; records actual contribution through commits/tests. | Hu/Jin consume approved helpers rather than duplicate connection/session/security setup. |
| Integration/quality | Leads integration and acceptance; defines evidence, reviews PRs and coordinates cross-module tests/traceability. | Each developer supplies focused tests, test output, known limitations and self-review. |

## Hu Rui（胡瑞） — Authentication

| Item | Handover contract |
| --- | --- |
| Assigned modules/files | Future `app/auth.py`, its Jinja templates/static form assets, authentication-focused pytest tests and approved shared-interface integration. Do not change Jin's feature routes or Yan's shared infrastructure without review. |
| Required interfaces | Provide registration/login/logout routes and the shared `get_current_user()`-style contract described in [MODULE_INTERFACES.md](MODULE_INTERFACES.md). Protected modules need only a verified session user identity. |
| Dependencies | Approved `users` schema; Yan's shared configuration/database utilities; environment/test `SECRET_KEY`; proposed CSRF approach if approved; password-hash utility from Flask/Werkzeug or another approved mechanism. |
| Acceptance criteria | Password is hashed; duplicate account is safely handled; session identity is server-derived; logout clears it; protected access is rejected/redirected; no plaintext password/hash is rendered. |
| Minimum tests | Valid registration; duplicate registration; valid login; unknown/wrong-password generic failure; logout; protected route without login; no password/hash in response. |
| PR evidence | Linked Issue/requirement, changed-file summary, pytest command/output, test data/setup notes, security review of secrets/session/CSRF, traceability update and reviewer approval. |

## Jin Shihao（金世皓） — Race Entry and Kit Collection Booking

| Item | Race Entry | Kit Collection Booking |
| --- | --- | --- |
| Assigned modules/files | Future `app/race.py`, race templates, race pytest tests. | Future `app/booking.py`, booking templates, booking pytest tests. |
| Required interface | Consume authenticated identity; expose a confirmed entry for the current user/event. | Consume the confirmed-entry contract; own slot reservation and booking confirmation. |
| Dependencies | Yan's shared database/configuration utilities; approved events/categories/entries schema; Hu's session identity contract. | Yan's shared database/configuration utilities; approved entries/slots/bookings schema, Hu's identity contract and race-entry eligibility contract. |
| Acceptance criteria | Category matches event; entry belongs to session user; duplicate rule is database-enforced; own entry view only. | Slot belongs to entry event; booking belongs to session user; duplicate rule/capacity are transaction-safe; no partial state on failure. |
| Minimum tests | Login required; valid entry; invalid category/event; duplicate entry; another user's entry inaccessible. | Login required; entry ownership; valid booking; full slot; duplicate booking; cross-event slot rejection; rollback/capacity integrity. |
| PR evidence | Requirement and interface evidence, pytest output, database-constraint/error cases, traceability/handover update and review by Hu/Yan. | Transaction/rollback evidence, capacity test evidence, traceability/handover update and review by Hu/Yan. |

## Yan Nachuan（严纳川） — Technical Lead / Test Leader

| Area | Required action |
| --- | --- |
| Before implementation | Use approved MVP Development Baseline v1.0; record SRS v1.0 traceability; keep SRS v2.0 reconciliation pending; approve only remaining UX details. |
| During implementation | Implement shared database infrastructure, configuration and common security/test utilities where approved; review feature branches/PRs for scope, original authorship, module boundaries, database integrity, security and evidence. Record own coding contribution through commits/tests; do not take over Hu/Jin feature implementations. |
| Integration | Verify shared database setup and isolated test fixtures; run integration tests; ensure failed booking leaves no partial booking/capacity mutation; update testing handover/fix log as appropriate. |
| Acceptance | Confirm each PR links a requirement, has relevant passing tests, documents limitations and has no secrets/database artifacts/third-party code. |

## Suggested implementation order

1. Yan confirms the approved MVP Development Baseline v1.0 record and keeps SRS v2.0 reconciliation pending.
2. Agree and review shared database/setup contract and isolated pytest fixture approach.
3. Hu delivers authentication and its tests on a focused branch.
4. Jin delivers race entry using the agreed identity contract.
5. Jin delivers kit booking using the agreed entry contract and transaction design.
6. Yan coordinates integration, regression checks, traceability and handover evidence.

## Handover checklist

- [ ] SRS rule and acceptance criteria linked; unresolved assumptions stated.
- [ ] Feature branch/Issue/PR references recorded.
- [ ] Interface contract unchanged or approved by Yan and affected developer.
- [ ] Relevant pytest tests pass with isolated test data.
- [ ] Database constraints and expected error/rollback cases are tested.
- [ ] Secrets, personal data, databases, caches and third-party source are absent.
- [ ] Reviewer evidence and testing-handover checklist are complete.
