# Open-source Reference Review

**Scope:** SWE301 SA3 Marathon Race Entry and Kit Collection Booking System

**Review date:** 10 November 2026

**Method:** each named repository was cloned into the separate local temporary directory `.research-temp/` and inspected at its checked-out `main`/default revision. This review did not copy third-party files or modify application source. Findings labelled **verified** come from the checked-out files; README statements are identified as such.

## Current project baseline and assessment criteria

The current repository is a deliberately minimal Python/Flask baseline: an application factory in `app/__init__.py`, placeholder `auth.py`, `race.py`, `booking.py`, and `models.py`, Flask `3.1.2`, Jinja/HTML/CSS/JS, SQLite, and pytest `8.4.2`. Only `GET /health` is implemented and tested. The README defines the initial SA3 scope as registration/authentication (F01/F02), marathon race entry (F03), and kit collection booking (F05). No approved SRS v2.0 or detailed DEV-01–DEV-06/TECH-01 definitions are present in the checked-out project; the allocation below is therefore a proposal, not a claim about approved requirements.

The appropriate comparison is consequently a small server-rendered Flask application with SQLite and pytest. Extra features such as maps, event discovery, payments, dashboards, ticket pricing, Docker deployment, or a SPA are out of scope unless the approved SRS later requires them.

## Repository overview and license verification

| Repository | Verified implementation and history | License verification | Reuse position |
| --- | --- | --- | --- |
| [TicketShow](https://github.com/saiamrutha-18/TicketShow) | Flask 2.2, Jinja, SQLite, SQLAlchemy; `app.py`/`model.py`; two commits (`Initial commit`, `Add files via upload`). Its README describes shows, venues and tickets. | **MIT file present**, copyright 2023 `saiamrutha-18`. | Individual material could legally be adapted with the MIT notice, but it is not safe or appropriate to copy for SA3. Use only the general concepts below. |
| [Event-Registration-System](https://github.com/mibrahim-O2/Event-Registration-System) | Flask/Jinja/SQLite in `app.py` and `database.py`; 12 visible commits, predominantly initial/upload and README presentation updates. README claims duplicate prevention and a simple event flow. | **No current root license file exists.** README says “All rights reserved.” A historical commit mentions adding MIT, but the checked-out current tree contains no license; that history does not grant permission for the current code. | Do not copy or adapt source. Concepts may be independently reimplemented from requirements. |
| [EventEase--Event-Booking-System](https://github.com/Eneuss/EventEase--Event-Booking-System) | Node/Express API + React/Vite SPA + SQLite, separate route/service/DAO layers; active feature/fix/test commits (including rate limiting, audit fixes and concurrent booking work). | **MIT file present**, copyright 2026 Enea Rina. | MIT permits adaptation with notice, but its code and architecture are incompatible with the chosen Flask/Jinja MVP. Use transaction and test ideas only; do not port/copy. |

Public availability is not a substitute for a licence or academic permission. Even for the two MIT repositories, substantial code reuse would weaken evidence of each developer's own SA3 contribution. Keep the repository links and this review as attribution/design-reference evidence; write original Flask code and tests.

## Verified source-code findings

### TicketShow

Relevant verified files are `model.py` (users, venues, shows and bookings) and `app.py` (forms, login and booking routes). It demonstrates useful high-level relationships: a user owns bookings, a venue/event has a capacity, and Flask-Login gates authenticated routes. It uses Flask-WTF forms and bcrypt password verification.

It should not be used as an implementation template:

- `app.py` hard-codes `SECRET_KEY='secretkey'`; `adminlogin` accepts the literal `admin`/`admin` credentials and creates that account. This is a critical authentication/authorization flaw.
- Several routes use a user ID in the URL (for example, `/booking_shows/<id>` and `/usr_bookings/<id>`) without checking that it is `current_user.id`; an authenticated user can potentially view or create another user's bookings.
- `model.py` makes `User.username` unique, but `register` inserts directly and has no `IntegrityError` handling. A duplicate produces a server error rather than a controlled response.
- Booking capacity is calculated in Python by summing existing bookings and then inserting. The availability check and insert are not atomic, so concurrent requests can oversell. The capacity is also divided by `len(v.s_rel)`, which is an unsuitable model for independent race categories/collection slots.
- Raw form values are converted without robust validation; broad `except:` blocks suppress useful failures; no automated test files were found. Its pinned stack is old relative to this project (Flask `2.2.3`, SQLAlchemy `1.4.35`, Werkzeug `2.2.3`) and includes unnecessary REST, plotting and CORS packages for this MVP.

**Conceptual reference only:** use password hashing, server-side logged-in identity and relational booking ownership. Do not reuse its routes, capacity calculation, administrator flow, dependency list or authorization logic.

### Event-Registration-System

Relevant verified files are `database.py` and `app.py`. Its plain `sqlite3` pattern uses parameterized SQL, a separate connection helper, flash feedback, an event detail page, and a pre-insert lookup for `(event_id, email)`. These are understandable examples of a simple server-rendered registration flow.

Limitations and security issues are material:

- The checked-out schema has no `UNIQUE(event_id, email)` constraint. The select-then-insert check in `app.py` races under concurrent requests, so duplicate prevention is not guaranteed.
- The schema has no capacity or kit-slot model, no transaction around validation plus insert, and no authentication. The README explicitly lists authentication as a future improvement.
- `app.py` hard-codes `eventhub_secret_2026`, enables `debug=True`, exposes every event's participant list, and permits deletion of any registration by numeric ID without authorization or CSRF protection.
- Email validation is only an `@` check. No tests were found. `requirements.txt` contains unpinned `flask`, so repeatable builds are not assured.

**Conceptual reference only:** preserve the simple event/category detail → POST → redirect-with-feedback interaction and parameterized SQL. Independently implement database constraints, authorization and tests; do not use or adapt its source because no current licence authorizes it.

### EventEase--Event-Booking-System

Relevant verified files include `backend/src/db/schema.sql`, `daos/bookingsDao.js`, `services/bookingService.js`, `routes/bookingRoutes.js`, `routes/userRoutes.js`, authentication middleware, and `backend/test/booking.test.js`. The README's claims are supported by source structure and tests: route → service → DAO separation, bcrypt-backed passwords, session identity, role middleware, login rate limiting, and backend/frontend automated tests.

Its most valuable pattern is the verified atomic reservation in `bookingsDao.js`: within `BEGIN IMMEDIATE`/`COMMIT`, a conditional `UPDATE tickets SET availability = availability - ? ... AND availability >= ?` reserves capacity, and `INSERT ... SELECT ... WHERE changes() = 1` creates the booking only after that reservation. Its test suite includes a concurrent overselling case. That is the right *idea* for race-category capacity or a collection-slot remaining-capacity update.

It is nevertheless not the MVP architecture:

- It replaces Flask/Jinja with Node 22+, Express, React 19, Vite, nginx and Docker, adding two runtimes, a JSON API, proxying and package-lock maintenance for features outside SA3 scope.
- It models purchasable tickets and city/map discovery rather than one authenticated runner's race entry and kit appointment; it does not enforce a one-registration-per-user-per-race/category database constraint.
- Verified limitations recorded in its README include in-memory sessions/rate-limit counters, `secure: false` session cookies for local HTTP, no CSRF mechanism shown in the Express application, no end-to-end tests, and its own reported `npm audit` findings in the sqlite3 build toolchain. The audit count is a README claim, not independently rerun here.
- Its schema does not show `PRAGMA foreign_keys = ON`; SQLite foreign keys must be explicitly enabled per connection if the Flask implementation relies on them.

**Conceptual reference:** adapt the design principle, not code: conditional capacity update plus booking insertion in one short transaction; authenticated identity from the session rather than posted form data; clear conflict responses; isolated test databases; and a concurrency test.

## Pattern comparison and SA3 fit

| Need | Useful reference insight | Flask-native SA3 decision |
| --- | --- | --- |
| Registration and authentication | TicketShow/ EventEase use password hashing and session identity. | Use Werkzeug's password-hash helpers, Flask signed session with `user_id`, secret from environment/test config, generic login error, logout by POST, and CSRF protection for forms. No hard-coded credentials or URL-supplied user IDs. |
| Race event and category entry | EventHub has a small parent-event/registration relation; TicketShow has venue/show relations. | Define explicit `races` and `race_categories`; `race_entries` references both and the logged-in user. Seed only approved MVP race/category data. |
| Kit time slots | None exactly matches. EventEase's availability entity is the closest abstraction. | Define `collection_slots` with `capacity` and `remaining_capacity`, and `kit_bookings` referencing the runner and slot. Keep one booking per entry (or the exact SRS rule). |
| Duplicate prevention | EventHub pre-checks but lacks a database constraint; EventEase has unique usernames. | Database is authoritative: unique user email, `UNIQUE(user_id, race_id)` or the approved equivalent, and `UNIQUE(race_entry_id)` for a single kit booking. Catch `sqlite3.IntegrityError`/SQLAlchemy integrity error and return a friendly conflict page. |
| Capacity and transactions | EventEase's conditional update is robust. TicketShow's calculate-then-insert is unsafe. | In one SQLite transaction, conditionally decrement `remaining_capacity` only where it is sufficient, then insert the booking only on success; roll back on any failure. Use `BEGIN IMMEDIATE` or an equivalent carefully scoped database transaction. |
| Testing | EventEase's test isolation and concurrent-capacity test are strong; current project already has pytest fixture structure. | Extend pytest with app/database fixtures and tests for valid/invalid registration, login, duplicate entries, full slot, concurrent contenders, authorization, and CSRF/form validation. Do not add a React test stack. |

## Recommended MVP architecture

Continue with an original, lightweight Flask application. Keep the application factory and split it into three small Flask blueprints: `auth`, `race`, and `booking`; retain `models`/database access as the only place that knows schema details. Jinja templates render all pages; POST handlers validate server-side, derive the user from the session, use POST/Redirect/GET and flash messages. SQLite remains suitable for coursework-scale local use when transactions are short and write contention is tested.

Minimal tables, subject to the approved SRS, are: `users`, `races`, `race_categories`, `race_entries`, `collection_slots`, and `kit_bookings`. Add unique and foreign-key constraints in the schema rather than relying on route-level checks. Enable SQLite foreign-key enforcement on every connection. Avoid an ORM unless the team already chooses one; parameterized `sqlite3` in a compact repository is enough and matches the present dependency footprint. If an ORM is selected later, keep the same database-level constraints and transaction behaviour.

Security baseline for the MVP: secret key outside version control; password hashing; session-based authentication; authorization derived from session state; CSRF token validation on state-changing forms; input validation and explicit error handling; no debug mode in shared/testable configuration; and tests that demonstrate access control. Rate limiting is optional only if it is in the approved non-functional scope; do not add it merely because EventEase has it.

## Suggested responsibility allocation and impact on DEV/TECH work

The current README assigns Hu Rui to authentication, Jin Shihao to race entry and collection booking, and Yan Nachuan to testing/traceability. To preserve individual contribution evidence, implement independently owned, reviewable branches and tests—not copied reference code.

| Proposed item | Owner / reviewer | Change prompted by this review |
| --- | --- | --- |
| DEV-01: application/database foundation | Jin Shihao implements; Yan Nachuan reviews testability | Keep factory/Jinja/SQLite; establish schema, connection lifecycle, foreign keys and isolated test database. |
| DEV-02: account registration | Hu Rui implements; Jin Shihao reviews | Original password hashing, unique email constraint, validation and duplicate-conflict handling. |
| DEV-03: login/logout and authorization | Hu Rui implements; Yan Nachuan reviews security tests | Session-derived identity, protected routes, POST logout and CSRF; reject TicketShow's credentials/URL-ID model. |
| DEV-04: race/category entry | Jin Shihao implements; Hu Rui reviews | Use explicit race/category relations and an entry uniqueness constraint; do not inherit ticket/show abstractions. |
| DEV-05: kit collection booking | Jin Shihao implements; Hu Rui reviews | Add slot capacity and the atomic conditional-update-plus-insert transaction pattern, written originally in Python/SQLite. |
| DEV-06: verification/handover | Yan Nachuan leads; feature owners supply evidence | Expand pytest coverage, including duplicate, full-slot, authorization and concurrent-capacity tests; update traceability and handover evidence. |
| TECH-01: architecture/security decision record | Yan Nachuan owns record; all developers approve | Record Flask/Jinja/SQLite/pytest as the retained stack, database constraints/transactions, session and CSRF controls, and the three repositories as conceptual references only. Do not approve React/Express/Docker/maps or copied source. |

If the actual DEV-01–DEV-06 or TECH-01 definitions differ from these labels, retain the listed controls but remap them in the requirements traceability matrix before implementation.

## Final recommendation

**Do not adapt existing implementations. Continue developing the team's own lightweight Flask + Jinja + SQLite application, using the references solely as documented design guidance.** TicketShow is license-compatible but technically unsafe; Event-Registration-System is simple but unlicensed in its current tree and lacks required safeguards; EventEase supplies the best conceptual model for atomic capacity handling and tests but would introduce an incompatible, unnecessary stack. This approach protects academic integrity, preserves individual contributions, and meets the SA3 MVP with the least complexity.
