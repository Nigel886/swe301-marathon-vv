# TECH-01 Architecture Decision Log — DRAFT

**Status:** DRAFT. Approved entries are team implementation decisions by Yan Nachuan（严纳川）, Technical Lead / Test Leader, on 2026-11-10; they are not lecturer-provided requirements. SRS v2.0 reconciliation remains pending.

| ID | Decision | Status | Rationale | Consequence / follow-up |
| --- | --- | --- | --- | --- |
| ADR-01 | Use a Flask modular monolith. | Proposed | The confirmed repository already uses Flask and an application factory. Three small feature modules match team ownership without deployment/service complexity. | Keep one app and database; use focused modules/blueprints when features begin. No microservices. |
| ADR-02 | Use server-rendered Jinja templates with HTML/CSS and minimal JavaScript. | Proposed | Matches baseline and SA3 learning scope; forms/PRG are easy to test with Flask client. | No React/Vite/API split, nginx proxy or separate frontend test stack. |
| ADR-03 | Keep SQLite for MVP persistence through Python's built-in `sqlite3`. | Proposed | One local file and built-in Python support minimise setup. The coursework scope is suitable if transactions are short and tested. | Enable foreign keys per connection; test category/slot capacity contention. Do not add an ORM unless later repository evidence justifies it. PostgreSQL is out of scope unless requirements change. |
| ADR-04 | Treat database constraints and `BEGIN IMMEDIATE` transactions as integrity controls. | APPROVED team decision | Reference review found select-then-insert and Python-only capacity calculations unsafe. | For category entry and slot booking, validate ownership/consistency/date-window rules, conditionally decrement only when `remaining_capacity > 0`, require exactly one affected row, insert in the same transaction, commit last and roll back all validation/capacity/uniqueness/database/busy failures. |
| ADR-09 | Store timestamps as UTC ISO-8601 instants and display them in the event IANA timezone. | APPROVED team decision | UTC permits unambiguous future/window comparisons while preserving event-local display. | Parse/validate in Python before storage; compare booking windows and slots as UTC instants. `Asia/Kuala_Lumpur` is the approved demo timezone. |
| ADR-05 | Use Email + Password, secure password hashing and Flask server sessions. | APPROVED team decision | Matches the approved MVP baseline and allows session-derived identity without passing identity/credentials through templates or a custom client token layer. | Secret must come from environment/test config; no hard-coded accounts or plaintext passwords. Flask-WTF `CSRFProtect` is approved for TECH-02 but not installed in this documentation task. |
| ADR-06 | Keep feature branches short-lived and use PR review. | Confirmed by repository contribution guidance | Lightweight Agile–Incremental process requires small, traceable work, review and test evidence. | Hu and Jin implement separately owned work; Yan reviews shared interfaces/integrity/tests. Do not implement ordinary features on `main`. |
| ADR-07 | Use reviewed open-source work only as conceptual reference. | Confirmed by research decision | Licence/academic-integrity review permits learning patterns but rejects copying into the application. | No third-party source/dependencies are imported; maintain attribution/reference records. |
| ADR-08 | Exclude non-MVP functions. | APPROVED team decision | The baseline excludes online payment, race timing, complex administration, F06 admin UI, cancellation, modification and rebooking. | Do not add those functions, maps, ticket pricing, public participant lists, dashboards, exports, email, SPA/API split or containers without a future approved requirement/change record. |

## OPEN decisions

| ID | Decision needed | Why it cannot be finalised now | Owner for resolution |
| --- | --- | --- | --- |
| OPEN-01 | SRS v2.0 reconciliation. | SRS v1.0 is the available provisional source; no v2.0 has been verified. | Yan reviews SRS v2.0 when supplied and reconciles traceability/design. |
| OPEN-02 | Exact user-facing error wording and route-level UX details. | These implementation details were not fixed by the approved baseline. | Yan with Hu/Jin during TECH-02 review. |

## Reference influence

The review rejects TicketShow's hard-coded credentials, URL-user-ID trust and non-atomic capacity calculation. It rejects copying Event-Registration-System because its current tree has no verified licence and its duplicate check lacks a database constraint. EventEase contributes only concepts: route/service/data separation where useful, authenticated session identity, atomic conditional capacity reservation and isolated automated tests. No code or dependency is adopted.
