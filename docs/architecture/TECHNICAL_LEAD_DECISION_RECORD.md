# Technical Lead Decision Record — APPROVED BASELINE (v1.1)

**Status:** Approved record of team implementation decisions, extended through DEV-01c on 2026-11-25.

**Approver:** Yan Nachuan（严纳川）

**Role:** Technical Lead / Test Leader

**Decision date:** 2026-11-10

**Baseline:** MVP Development Baseline v1.1

**Requirements source:** SRS v2.0 (`docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`, Version 2.0 consolidated alignment edition, 13 November 2026) was reviewed in DEV-01c; FR/BR wording is unchanged from v1.0 and approved supplements are explicit. SRS v1.0 remains in `docs/requirements/` as historical material. These are approved team decisions, not lecturer-provided requirements.

## Decision summary

| Topic | Relevant SRS v1.0 / architecture basis | Proposed decision | Status | Decision needed before implementation |
| --- | --- | --- | --- | --- |
| Account fields and validation | SRS FR-01/02 requires name, email and password; username is an approved team addition. | Register name, username, email, password and confirmation; login by Email + Password. Apply the approved validation policy and case-insensitive username/email uniqueness. | APPROVED | Implement in TECH-02 without adding further password restrictions. |
| F06 basic administrator UI | SRS permits F06 deferral; FR-06 applies if administrator-only records/operations exist. | Defer administrator UI from initial MVP; expose no administrator-only record route. | APPROVED | Revisit only if F06 is later added. |
| Minimal entry/booking statuses | SRS initial states include Confirmed Entry and Collection Slot Booked. | Persist valid race entries as `Confirmed`; persist successful booking as `Booked`; represent no entry by absence of a row. | APPROVED | Do not add workflow states. |
| CSRF protection | Architecture requires CSRF on every state-changing form. | Use Flask-WTF `CSRFProtect`; install it during TECH-02, not this documentation task. | APPROVED | Add dependency/configuration only during TECH-02. |
| Demo event and collection capacity | SRS BR-05/06 requires configured capacity and no overbooking. | Use approved XMUM Demo Marathon 2027 configuration: category capacities 10/10/5 and five 2027-03-19 slots of capacity 5, total 25. | APPROVED | Seed/validate configuration in TECH-02. |
| Timezone and timestamps | SRS BR-07 requires event timezone/dates and future slots in booking window. | Use `Asia/Kuala_Lumpur`; store UTC ISO-8601 timestamps and display event-local time; use approved window 2026-11-15 00:00 to 2027-03-18 23:59 local time. | APPROVED | Retain documented UTC conversion convention. |
| Cancellation/rebooking | SRS calls collection-slot modification optional, not MVP. | Exclude cancellation, modification and rebooking; retain one booking per confirmed entry. | APPROVED | Do not add cancellation states or flows. |
| SRS v2.0 | SRS v2.0 is stored at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf` and was reviewed in DEV-01c. | Reconcile this baseline against SRS v2.0; FR/BR wording unchanged. | RESOLVED (DEV-01c) | Requirements alignment recorded in `REQUIREMENTS_ALIGNMENT.md`. |

## Shared database infrastructure readiness

The Flask modular monolith, built-in `sqlite3`, six core tables, foreign keys, UTC convention, `BEGIN IMMEDIATE` capacity transactions, approved field/configuration/status decisions and seed-validation strategy are implemented and tested in DEV-01. F06 administrator UI/role design remains deferred and does not block core participant infrastructure. SRS v2.0 reconciliation was completed in DEV-01c.

## Consistency and traceability check

- The requirements alignment extracts FR-01–FR-18 and BR-01–BR-08 from SRS v2.0 (FR/BR wording unchanged from v1.0) and maps them to modules, owners and tests.
- The architecture supports SRS automatic confirmation, one category per user/event, one booking per confirmed entry, predefined capacity and future/window validation.
- The five-slot configuration totals 25, matching approved category capacity 25.
- Username registration is an approved team addition beyond SRS v1.0. F06 administrator role/UI is deliberately deferred.

## Remaining OPEN item

- [x] Review SRS v2.0 when supplied and reconcile any changed FR/BR wording before making a formal authoritative-requirements claim. Completed in DEV-01c; SRS v2.0 is stored in `docs/requirements/`.
