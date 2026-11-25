# MVP Configuration — APPROVED (Baseline v1.1)

**Status:** APPROVED record of team implementation decisions for TECH-02 and DEV-01.

**Authority:** Approved by Yan Nachuan（严纳川）, Technical Lead / Test Leader, on 2026-11-10 as MVP Development Baseline v1.0; amended on 2026-11-25 (v1.1) as recorded in the change log below. These are team implementation decisions, not lecturer-provided requirements.

## Event

| Field | Approved value |
| --- | --- |
| Event | XMUM Demo Marathon 2027 — APPROVED team demo configuration |
| Event date | 2027-03-21 — APPROVED team demo configuration |
| Event timezone | `Asia/Kuala_Lumpur` — APPROVED team demo configuration |
| MVP event count | One preconfigured event; schema remains capable of multiple events — APPROVED team decision |

Timestamps are parsed/validated in Python, stored as UTC ISO-8601 instants, compared as UTC instants, and converted to the event timezone for display. `Asia/Kuala_Lumpur` is UTC+08:00 for this approved team demo configuration.

## Race categories

| Category | Capacity | Initial remaining capacity |
| --- | ---: | ---: |
| 5 KM | 10 | 10 |
| 10 KM | 10 | 10 |
| Half Marathon | 5 | 5 |

Race-category total capacity is **25**. Categories are preconfigured; valid entry is automatically `Confirmed`. Exactly one category entry is approved per user per event.

## Kit-collection configuration

**Collection date:** 2027-03-19, `Asia/Kuala_Lumpur`.

| Local collection slot | Capacity | Initial remaining capacity | Approved UTC interval |
| --- | ---: | ---: | --- |
| 09:00–10:00 | 5 | 5 | 2027-03-19T01:00:00Z–2027-03-19T02:00:00Z |
| 10:00–11:00 | 5 | 5 | 2027-03-19T02:00:00Z–2027-03-19T03:00:00Z |
| 11:00–12:00 | 5 | 5 | 2027-03-19T03:00:00Z–2027-03-19T04:00:00Z |
| 12:00–13:00 | 5 | 5 | 2027-03-19T04:00:00Z–2027-03-19T05:00:00Z |
| 13:00–14:00 | 5 | 5 | 2027-03-19T05:00:00Z–2027-03-19T06:00:00Z |

Collection-slot total capacity is **25**, matching the 25 approved race-category places. The five listed slots are approved team demo configuration. A booking requires a `Confirmed` race entry, and one `Booked` booking per confirmed entry is approved. Booking modification/cancellation/rebooking is excluded from the initial MVP.

## Booking window

| Boundary | Local value | Stored UTC instant |
| --- | --- | --- |
| Opens | 2026-11-15 00:00 `Asia/Kuala_Lumpur` | 2026-11-14T16:00:00Z — inclusive |
| Closes | 2027-03-18 23:59 `Asia/Kuala_Lumpur` | 2027-03-18T16:00:00Z — exclusive |

Booking implementation must compare the current instant and slot timestamps in UTC, ensure the selected slot is in the future, and use the short capacity transaction defined by the architecture documents. Window comparisons are `opens_at <= now < closes_at`.

> **Change note — approved amendment (v1.1, 2026-11-25).** Baseline v1.0 recorded
> the closing UTC instant as `2027-03-18T15:59:00Z`. That value would have
> excluded bookings made during the final 59 seconds of the approved local
> `23:59` minute. The approved interpretation is that the whole
> `2027-03-18 23:59` `Asia/Kuala_Lumpur` minute is permitted, so the exclusive
> upper boundary is **`2027-03-18T16:00:00Z`**. The historical `15:59:00Z` value
> is retained here for traceability and is superseded by this amendment.
> Recorded as ADR-11 in the architecture decision log.

## Account-validation policy

| Field / operation | Approved policy |
| --- | --- |
| Name | Required; trim surrounding whitespace; length 1–100. APPROVED. |
| Username | Required; length 3–30; ASCII letters, digits and underscore only; case-insensitive uniqueness. APPROVED. |
| Email | Required; trim surrounding whitespace; format validation; case-insensitive uniqueness. APPROVED. |
| Password | At least 8 characters; contains letters and digits; store only a secure hash. No additional password restrictions. APPROVED. |
| Confirm Password | Must match Password. APPROVED. |
| Login | Email + Password. APPROVED. |

Exact user-facing error wording and route-level UX remain OPEN. Do not store plaintext passwords, create built-in/demo accounts or add account restrictions beyond the approved policy.

## MVP decisions

| Decision | Disposition |
| --- | --- |
| Event model | One preconfigured event in MVP; retain multi-event schema support. APPROVED. |
| Race entries | Automatically `Confirmed`; one entry per user per event. APPROVED. |
| Kit booking | One `Booked` booking per confirmed race entry; cancellation/modification/rebooking excluded. APPROVED. |
| Administration | Basic administrator UI deferred. APPROVED. |
| CSRF | Flask-WTF `CSRFProtect` installed and enabled (Flask-WTF 1.3.0). APPROVED. |
| Time | Retain UTC storage and event-timezone display. APPROVED. |
| Seed data | `flask seed-db` inserts the approved configuration idempotently; conflicts are reported and never overwritten. APPROVED. |

## Technical conventions (not SRS requirements)

SRS v2.0 approves only the race-entry status `Confirmed` and the booking status
`Booked`. The remaining `status` columns are NOT NULL, so the approved seed uses
the technical conventions below. They are defined once in `app/seed.py` and
recorded as ADR-10 in the architecture decision log; they are implementation
conventions, not requirements or business rules.

| Table | `status` value | Note |
| --- | --- | --- |
| `users` | `Active` | No deactivation or account workflow in the MVP. |
| `events` | `Configured` | Event configuration is seeded; no event lifecycle in the MVP. |
| `race_categories` | `Configured` | Capacity is the enforced control, not status. |
| `collection_slots` | `Configured` | A slot is bookable while capacity remains and the window is open. |

## Remaining reconciliation

- [x] Reconcile these approved team decisions against SRS v2.0 when it is supplied and verified. SRS v2.0 was added at `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf` and reconciled in `docs/requirements/REQUIREMENTS_ALIGNMENT.md` (DEV-01c).
- [ ] Record implementation evidence in the requirements traceability matrix during feature development (DEV-02 onward).

## Change log

| Version | Date | Change | Approved by |
| --- | --- | --- | --- |
| v1.0 | 2026-11-10 | Initial approved demo configuration. | Yan Nachuan |
| v1.1 | 2026-11-25 | Approval labels corrected; booking-window closing boundary amended to the exclusive instant `2027-03-18T16:00:00Z`; SRS v2.0 reconciliation recorded; technical status conventions confirmed. | Yan Nachuan |
