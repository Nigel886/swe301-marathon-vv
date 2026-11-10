# Booking, Integrity and Testing Guide — Jin Shihao（金世皓） / Yan Nachuan（严纳川）

**Purpose:** implement and verify original kit-collection booking with duplicate prevention and capacity safety.

## Small reference set

| Source | Feature illustrated | Why it is useful | How SA3 must differ |
| --- | --- | --- | --- |
| EventEase [`bookingsDao.js`](https://github.com/Eneuss/EventEase--Event-Booking-System/blob/25317ed5a098a86729c3de3d505da56eff56031c/backend/src/daos/bookingsDao.js) — MIT | `BEGIN IMMEDIATE`, a conditional availability decrement, booking insert only after successful reservation, and an explanatory failure lookup. | It demonstrates the essential atomic invariant: capacity cannot go below zero and a booking exists only when capacity was reserved. | Learn the transaction idea; independently write Python `sqlite3` code. Map tickets to approved kit slots. Do not port Node code. |
| EventEase [`booking.test.js`](https://github.com/Eneuss/EventEase--Event-Booking-System/blob/25317ed5a098a86729c3de3d505da56eff56031c/backend/test/booking.test.js) — MIT | Tests for input, sold-out state, past events and concurrent overselling. | Makes transaction/capacity behaviour verifiable. | Rewrite as pytest tests for this system's SRS. Do not adopt ticket purchases or unrelated APIs. |
| TicketShow [`app.py`](https://github.com/saiamrutha-18/TicketShow/blob/e2e9587bd218928c1eb0b89d83eb80f4f5d1fdac/app.py) — MIT | A counterexample: it reads bookings, computes seats in Python and subsequently inserts. | Explains the race condition to avoid. | Never implement calculate-then-insert capacity logic; its user-ID authorization is also unsafe. |
| Current project [`tests/conftest.py`](../../../tests/conftest.py) | Existing Flask app/client pytest fixtures. | The starting point for isolated application/database fixtures. | Extend it only when implementation begins; this library changes no tests or application logic. |

## 中文学习说明

Kit collection booking 不是普通的 “先检查再插入” 操作。两个用户可能同时看见最后一个 time slot。如果代码先 `SELECT remaining_capacity`，之后才 `INSERT`，两人都可能成功，造成 overselling。

正确的思路是一个短的 **transaction**：在同一个 transaction 内，只有当 `remaining_capacity >= 1` 时才减少 capacity；确认这一步真的更新了一行后，才创建 booking；任一步失败就 rollback。数据库 `UNIQUE` constraint 也要保证一条 race entry 不能产生重复 kit booking（具体 constraint 以批准 SRS 为准）。

## Shared design checkpoints

1. **Jin:** define the original data relationship: `race_entry` → one approved `collection_slot` → `kit_booking`; specify capacity and remaining capacity only if this matches the SRS.
2. **Yan:** review primary keys, foreign keys, a `UNIQUE(race_entry_id)` (or approved alternative), `CHECK` constraints where appropriate, and enabling SQLite foreign keys per connection.
3. **Jin:** create the booking POST flow so identity is from the logged-in session and the entry belongs to that runner. Reject an unknown, full, duplicate or unauthorized selection safely.
4. **Jin:** implement an original short transaction that conditionally reserves capacity and creates the booking; rollback on every exception. Never decrement capacity outside this transaction.
5. **Yan:** prepare isolated temporary-database pytest fixtures and a deterministic capacity test. Add a concurrent-attempt test only when the SQLite test setup can make it reliable; its assertion is that successes never exceed capacity.
6. **Both:** record tests/results in the traceability matrix and testing handover checklist; review that an unsuccessful booking leaves neither a booking row nor reduced capacity.

## Minimum test matrix

| Case | Expected result |
| --- | --- |
| Unauthenticated runner posts a booking | Rejected/redirected; no data changes |
| Entry belongs to another runner | Rejected; no data changes |
| Valid free slot | One booking and capacity reduced once |
| Full slot | Clear conflict; no booking and no negative capacity |
| Duplicate booking for one entry | Clear conflict; no second booking/capacity decrement |
| Simultaneous requests for final capacity | Successful bookings never exceed available capacity |
| Database error after reservation | Transaction rollback restores capacity and creates no partial booking |

## Security reminders

No hard-coded secrets, test/demo credentials, databases, environment files or copied dependencies belong in this reference directory or `app/`. Use parameterized SQL and explicit error handling. CSRF protection applies to the booking POST form. The EventEase source is MIT-licensed, but the chosen use remains learning-only to preserve original authorship and our Flask stack.

