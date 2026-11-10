# TECH-01 Module Interfaces — DRAFT

**Status:** DRAFT interface contract. Proposed paths are not implemented. Pages are Jinja-rendered; successful form submissions follow POST/Redirect/GET (PRG). No SPA or public JSON API is proposed.

## Requirements baseline and shared response policy

The **MVP Development Baseline v1.0** is an approved team implementation decision: Email + Password login; registration collects `name`, `username`, `email`, password and password confirmation; valid entries are automatically `Confirmed`; booking requires that confirmed entry; one category and one `Booked` collection slot per participant per event; categories/slots are preconfigured with approved capacity; booking needs a future slot within the approved window; participants access only their own records; and F06 administration/cancellation/rebooking are deferred or excluded. SRS v2.0 reconciliation remains pending.

| Situation | Consistent form/page response | Data effect |
| --- | --- | --- |
| Successful POST | PRG to the user's confirmation/view page with flash feedback. | Commit once. |
| Unauthenticated request | Redirect to `GET /login`; preserve only a validated safe next destination if supported. | No write. |
| Unauthorised record | Return a non-disclosing 404 page for another participant's record; do not reveal its ownership/existence. | No write. |
| Invalid/missing input or unknown selectable record | Re-render/redirect with field-safe validation feedback. | No write. |
| Duplicate/full/window conflict | Re-render/redirect with a clear conflict message. | No write; rollback any started transaction. |
| Unexpected database/server error | Generic error page/message; log only non-secret diagnostic detail under approved practice. | Rollback. |

Every state-changing form has CSRF protection. User identity always comes from the server-side session as `current_user_id`; no form, query string or path value authorises acting for another user. Use parameterized SQL and server-side validation.

## Authentication module — Hu Rui（胡瑞）

| Proposed route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /register` | None | Registration form | Public Jinja page. |
| `POST /register` | `name`, `username`, `email`, `password`, `password_confirmation`, CSRF token | PRG to login/approved success page | Name: trimmed 1–100; username: 3–30 ASCII letters/digits/underscore and case-insensitively unique; email: trimmed, format-valid and case-insensitively unique; password: at least 8 chars with letters and digits; confirmation must match. Hash password; do not add further password restrictions. |
| `GET /login` | None | Email + Password form | Public Jinja page. |
| `POST /login` | `email`, `password`, CSRF token | PRG to safe destination/own page; session established | Look up normalised email; use generic failure feedback for unknown email/wrong password; session stores minimal `user_id`. Depends on `users`, password verification, session and CSRF. |
| `POST /logout` | CSRF token | PRG to public page | Clears authenticated session; no state-changing GET. |
| `get_current_user()` (internal) | Server session | Verified user identity or no identity | Shared protected-route check; modules never trust submitted user IDs. |

## Race Entry module — Jin Shihao（金世皓）

| Proposed route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /races` | None or approved display filter | Preconfigured available events/categories | Lists server-selected records only; exact display/status rules remain OPEN. |
| `GET /races/<event_id>/entry` | Event ID | Entry form or user's existing entry page | Login required; load categories belonging to that event only. |
| `POST /races/<event_id>/entry` | Category ID, CSRF token | PRG to own entry confirmation | Session user only; in a `BEGIN IMMEDIATE` transaction verify ownership/event/category and approved date/status rules, conditionally reserve category capacity where `remaining_capacity > 0`, require exactly one affected row, then insert entry and commit. Any failure rolls back. |
| `GET /my/race-entry/<event_id>` | Event ID | Current user's confirmed entry | Login required; query constrained to session user/event. |
| `get_confirmed_entry_for_user(user_id, event_id)` (internal) | Verified server user/event | Confirmed entry or typed no-entry result | Booking uses this contract; it does not accept client-claimed entry ownership. |

## Kit Collection Booking module — Jin Shihao（金世皓）

| Proposed route / internal interface | Input | Output | Rules and dependencies |
| --- | --- | --- | --- |
| `GET /races/<event_id>/collection-slots` | Event ID | Eligible preconfigured future slots | Login required; requires current user's confirmed entry; list only slots for the same event whose UTC instant is future and inside the approved UTC window; display converted to the event IANA timezone. |
| `POST /races/<event_id>/collection-booking` | Slot ID, CSRF token | PRG to own booking confirmation | Session user only; in a `BEGIN IMMEDIATE` transaction verify entry/slot event consistency, confirmed ownership and approved UTC future/window rule; conditionally reserve slot capacity where `remaining_capacity > 0`, require exactly one affected row, insert booking and commit. Any failure, including SQLite busy/lock, rolls back safely. |
| `GET /my/collection-booking/<event_id>` | Event ID | Current user's booking confirmation | Login required; join through entry owned by session user. |
| `reserve_slot_for_entry(entry_id, slot_id, user_id)` (internal) | Verified server IDs and transaction context | Booking ID or typed validation/conflict result | Owns entry ownership, event/window/future checks, capacity decrement, uniqueness and rollback. Never callable directly from browser input. |

## Module boundary sequence

1. Authentication validates Email + Password and establishes identity.
2. Race Entry uses that identity to create one confirmed category entry for the requested event and atomically consume category capacity.
3. Booking obtains the confirmed entry through the Race Entry internal contract, validates the same event/window/future UTC slot, then atomically consumes slot capacity and creates booking.
4. Shared database infrastructure is owned by Yan; Hu and Jin consume approved interfaces rather than duplicating session/connection/transaction helpers.

## OPEN interface choices

- Exact field validation limits, error wording and status vocabulary.
- Final route names and whether safe post-login return destinations are needed.
- Flask-WTF `CSRFProtect` configuration details for TECH-02 (approved dependency; not installed yet).
- SRS v2.0 reconciliation. Cancellation/rebooking remain excluded and intentionally not designed here.
