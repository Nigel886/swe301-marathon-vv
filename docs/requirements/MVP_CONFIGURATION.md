# MVP Configuration — DRAFT

**Status:** DRAFT record of approved team implementation decisions for TECH-02.

**Authority:** Approved by Yan Nachuan（严纳川）, Technical Lead / Test Leader, on 2026-11-10 as MVP Development Baseline v1.0. These are team implementation decisions, not lecturer-provided requirements, and do not replace provisional SRS v1.0 or pending SRS v2.0 reconciliation.

## Proposed event

| Field | Proposed value |
| --- | --- |
| Event | XMUM Demo Marathon 2027 — APPROVED team demo configuration |
| Event date | 2027-03-21 — APPROVED team demo configuration |
| Event timezone | `Asia/Kuala_Lumpur` — APPROVED team demo configuration |
| MVP event count | One preconfigured event; schema remains capable of multiple events — APPROVED team decision |

Timestamps are parsed/validated in Python, stored as UTC ISO-8601 instants, compared as UTC instants, and converted to the event timezone for display. `Asia/Kuala_Lumpur` is UTC+08:00 for this approved team demo configuration.

## Proposed race categories

| Category | Capacity | Initial remaining capacity |
| --- | ---: | ---: |
| 5 KM | 10 | 10 |
| 10 KM | 10 | 10 |
| Half Marathon | 5 | 5 |

Race-category total capacity is **25**. Categories are preconfigured; valid entry is automatically `Confirmed`. Exactly one category entry is approved per user per event.

## Proposed kit-collection configuration

**Collection date:** 2027-03-19, `Asia/Kuala_Lumpur`.

| Local collection slot | Capacity | Initial remaining capacity | Proposed UTC interval |
| --- | ---: | ---: | --- |
| 09:00–10:00 | 5 | 5 | 2027-03-19T01:00:00Z–2027-03-19T02:00:00Z |
| 10:00–11:00 | 5 | 5 | 2027-03-19T02:00:00Z–2027-03-19T03:00:00Z |
| 11:00–12:00 | 5 | 5 | 2027-03-19T03:00:00Z–2027-03-19T04:00:00Z |
| 12:00–13:00 | 5 | 5 | 2027-03-19T04:00:00Z–2027-03-19T05:00:00Z |
| 13:00–14:00 | 5 | 5 | 2027-03-19T05:00:00Z–2027-03-19T06:00:00Z |

Collection-slot total capacity is **25**, matching the 25 approved race-category places. The five listed slots are approved team demo configuration. A booking requires a `Confirmed` race entry, and one `Booked` booking per confirmed entry is approved. Booking modification/cancellation/rebooking is excluded from the initial MVP.

## Proposed booking window

| Boundary | Local proposal | Proposed UTC instant |
| --- | --- | --- |
| Opens | 2026-11-15 00:00 `Asia/Kuala_Lumpur` | 2026-11-14T16:00:00Z |
| Closes | 2027-03-18 23:59 `Asia/Kuala_Lumpur` | 2027-03-18T15:59:00Z |

Booking implementation must compare the current instant and slot timestamps in UTC, ensure the selected slot is in the future, and use the short capacity transaction defined by the architecture drafts.

## Proposed account-validation policy

| Field / operation | Proposal |
| --- | --- |
| Name | Required; trim surrounding whitespace; length 1–100. APPROVED. |
| Username | Required; length 3–30; ASCII letters, digits and underscore only; case-insensitive uniqueness. APPROVED. |
| Email | Required; trim surrounding whitespace; format validation; case-insensitive uniqueness. APPROVED. |
| Password | At least 8 characters; contains letters and digits; store only a secure hash. No additional password restrictions. APPROVED. |
| Confirm Password | Must match Password. APPROVED. |
| Login | Email + Password. APPROVED. |

Exact user-facing error wording and route-level UX remain OPEN. Do not store plaintext passwords, create built-in/demo accounts or add account restrictions beyond the approved policy.

## Proposed MVP decisions

| Decision | Proposed disposition |
| --- | --- |
| Event model | One preconfigured event in MVP; retain multi-event schema support. APPROVED. |
| Race entries | Automatically `Confirmed`; one entry per user per event. APPROVED. |
| Kit booking | One `Booked` booking per confirmed race entry; cancellation/modification/rebooking excluded. APPROVED. |
| Administration | Basic administrator UI deferred. APPROVED. |
| CSRF | Flask-WTF `CSRFProtect` approved; dependency installation is deferred to TECH-02. |
| Time | Retain UTC storage and event-timezone display. APPROVED. |

## Remaining reconciliation

- [ ] Reconcile these approved team decisions against SRS v2.0 when it is supplied and verified.
- [ ] Record implementation evidence against SRS v1.0 traceability during TECH-02.
