# Race-entry Learning Guide — Jin Shihao（金世皓）

**Assignment:** original marathon race/category entry. This guide does not authorise copied code or new business features.

## Small reference set

| Source | What to inspect | Useful idea | Limitation / required difference |
| --- | --- | --- | --- |
| Event-Registration-System [`database.py`](https://github.com/mibrahim-O2/Event-Registration-System/blob/7d7497c317f089b980a3f747db7644070de74815/database.py) and [`app.py`](https://github.com/mibrahim-O2/Event-Registration-System/blob/7d7497c317f089b980a3f747db7644070de74815/app.py) — **no verified licence** | Read the parent `events` and child `registrations` relationship, parameterized SQL and POST/Redirect/GET feedback flow. | A simple way to think about selecting an event then submitting registration. | Link-only. Its select-then-insert duplicate check races; it has no authentication/capacity model. Do not copy. |
| TicketShow [`model.py`](https://github.com/saiamrutha-18/TicketShow/blob/e2e9587bd218928c1eb0b89d83eb80f4f5d1fdac/model.py) — MIT | Compare its user, venue/show and booking relationships. | A relational model can express ownership and a selected offering. | Its venue/show model and capacity division do not fit marathon categories; do not reuse it. |
| EventEase [`schema.sql`](https://github.com/Eneuss/EventEase--Event-Booking-System/blob/25317ed5a098a86729c3de3d505da56eff56031c/backend/src/db/schema.sql) — MIT | Look at explicit IDs, `NOT NULL`, `UNIQUE` user field and foreign-key declarations. | Database rules should enforce key invariants. | It is a JavaScript ticket application and does not contain our required race-entry uniqueness rule. |

## 中文学习说明

把 “event registration” 映射成我们的 **Marathon Race Entry**，但不要照搬 event/ticket 的名字或流程。建议先画出自己的关系：`user` 选择一个 `race` 的一个 `race_category`，形成一条 `race_entry`。这条 entry 之后才可以关联 kit collection booking。

最重要的是把规则放在 database：form validation 可以给用户友好提示，但不能单独保证正确性。若 SRS 规定一个 runner 只能报名一次，使用合适的 `UNIQUE` constraint（例如 `user_id` + `race_id`；最终字段以批准的 SRS 为准）。route 只从 session 读取当前 user，不接收并信任网页传来的 user ID。

## Learning checkpoints and original tasks

1. **Confirm vocabulary:** with the team, define `race`, `race_category` and `race_entry`; list only fields approved by the SRS.
2. **Sketch the schema:** show primary keys, foreign keys, `NOT NULL` fields and the proposed duplicate-entry `UNIQUE` constraint to Yan Nachuan before migration/setup work.
3. **Build the page flow:** authenticated runner opens race/category selection, submits a POST form, receives either confirmation or a clear validation/conflict message.
4. **Implement original validation:** category must belong to the chosen race; selection must exist; current runner comes from session; handle the database integrity exception rather than pre-checking only.
5. **Write pytest tests:** unauthenticated access, valid entry, invalid/mismatched category, second entry conflict, and no ability to create an entry for another user.
6. **Handover:** document the created entry ID/relationship contract for the kit-booking task, with test evidence and known SRS assumptions.

## Keep the MVP small

Do not add payments, event search, maps, rankings, ticket prices, administrator dashboards or export features unless the approved SRS explicitly requires them. Do not copy from Event-Registration-System because the current repository has no verified licence.

