# TECH-01 Architecture Overview — DRAFT

**Status:** DRAFT for review by Yan Nachuan（严纳川） before implementation.

**Scope:** SWE301 SA3 Marathon Race Entry and Kit Collection Booking System.

**Confirmed baseline:** Flask 3.1.2, Jinja/HTML/CSS/JavaScript, SQLite and pytest. Only `/health` exists today.

## Purpose and limits

This design supports the confirmed initial scope: F01 user registration, F02 login/logout, F03 marathon race entry and F05 race-kit collection booking. It is a design proposal, not an approved SRS. SRS v2.0 is not present in the repository and has not been reviewed.

The **MVP Development Baseline v1.0** is approved by the Technical Lead as a team implementation decision: registration uses name, username, email, password and confirmation; login uses Email + Password; one category per participant/event is automatically `Confirmed`; one `Booked` collection slot per confirmed entry is allowed; capacities are preconfigured and enforced; booking uses a future slot within the approved window; participant access is own-record only; F06 administrator UI, payment, race timing, complex administration, cancellation, modification and rebooking are excluded. These team decisions remain subject to future SRS v2.0 reconciliation.

No third-party code is adopted. The open-source review informs the patterns only: server-side identity, database uniqueness, short transactions and isolated pytest databases.

## Proposed architecture

Use a **Flask modular monolith**: one deployable Flask application, one SQLite database, server-rendered Jinja pages and small modules arranged by responsibility. This preserves a small learning surface and lets each developer make independently reviewable contributions.

```mermaid
flowchart LR
    Browser["Browser\nHTML / CSS / small JavaScript"] --> Flask["Flask application factory"]
    Flask --> Auth["Authentication module\nauth"]
    Flask --> Race["Race Entry module\nrace"]
    Flask --> Booking["Kit Collection module\nbooking"]
    Flask --> Shared["Shared configuration\nand database access"]
    Auth --> DB[("SQLite database")]
    Race --> DB
    Booking --> DB
    Tests["pytest\nisolated test database"] --> Flask
    Tests --> DB
```

### Component responsibilities

| Component | Responsibility | Must not own |
| --- | --- | --- |
| Application factory / configuration | Create Flask app, load environment/test configuration, initialise database access, register blueprints and error handling. | Feature-specific validation or SQL embedded in configuration. |
| Authentication module | Register account, authenticate credentials, establish/remove session and expose current authenticated identity. | Race/booking business rules or trusting a supplied user ID. |
| Race Entry module | Show races/categories, validate a runner's selected category, create/view that runner's entry. | Password/session implementation or slot-capacity mutation. |
| Kit Collection Booking module | Show eligible slots, verify entry ownership and event consistency, reserve capacity and create/view booking. | Client-supplied identity or cross-module data assumptions not checked server-side. |
| Shared database access | Python built-in `sqlite3` connection lifecycle, `PRAGMA foreign_keys = ON`, schema/setup and short transaction boundary. | Template rendering decisions. |
| Jinja templates/static assets | Render server-provided data and submit forms. | Authorization, capacity and duplicate decisions. |
| pytest | Verify requirements, integration boundaries, integrity errors and rollback behaviour using isolated data. | Shared mutable developer database state. |

## Interaction flow

```mermaid
sequenceDiagram
    participant R as Runner browser
    participant A as Auth
    participant E as Race Entry
    participant B as Booking
    participant D as SQLite

    R->>A: Register / log in
    A->>D: Create user / verify password hash
    A-->>R: Session with user_id
    R->>E: Submit race category
    E->>D: Verify category and create one entry
    E-->>R: Entry confirmation
    R->>B: Submit collection slot
    B->>D: Verify ownership/event and atomically reserve capacity + create booking
    B-->>R: Booking confirmation or safe conflict message
```

## Cross-cutting rules

- Routes obtain the runner identity from the signed server session, never from an HTML hidden field or path value.
- State-changing forms use POST, server-side validation and Flask-WTF `CSRFProtect`. Successful submissions use POST/Redirect/GET plus flash feedback. The approved dependency is not installed until TECH-02.
- Parameterized SQL is required. Passwords are only stored as secure hashes.
- Database constraints are the final integrity authority; friendly pre-validation cannot replace them.
- Category entry capacity, booking capacity and their respective inserts are protected by short SQLite transactions. An unsuccessful request must not leave a partial reservation or consume capacity.
- All implementation work occurs on short-lived feature branches with tests and PR evidence; this document does not authorise coding directly on `main`.

## Deliberately excluded from the MVP

Online payments, race timing, complex administration and booking modification are excluded by the agreed team baseline. Ticket pricing, maps, public participant lists, dashboards, email delivery, exports, SPA/API split, microservices, Docker deployment and external authentication are also excluded unless a later approved SRS explicitly adds them.

## Open review questions

1. SRS v2.0 verification/reconciliation remains pending; no authoritative-requirements claim is made until it is reviewed.
