# Authentication Learning Guide — Hu Rui（胡瑞）

**Assignment:** original registration, login, logout and authentication work for the Flask/Jinja application.  
**Read first:** [source attribution](../SOURCE_ATTRIBUTION.md) and the completed [research review](../../research/Open_Source_Reference_Review.md).

## Small reference set

| Source | What to inspect | Why it helps | Do not copy / known risk |
| --- | --- | --- | --- |
| EventEase [`userRoutes.js`](https://github.com/Eneuss/EventEase--Event-Booking-System/blob/25317ed5a098a86729c3de3d505da56eff56031c/backend/src/routes/userRoutes.js) and [`userService.js`](https://github.com/Eneuss/EventEase--Event-Booking-System/blob/25317ed5a098a86729c3de3d505da56eff56031c/backend/src/services/userService.js) — MIT | Follow the separation: validate request → check account → establish session; compare the same response for an unknown user and wrong password. | A compact example of keeping HTTP handling and authentication decisions distinct. | Node/Express code, not Flask. Its demo configuration and seed credentials are not acceptable for this project. |
| EventEase [`auth.test.js`](https://github.com/Eneuss/EventEase--Event-Booking-System/blob/25317ed5a098a86729c3de3d505da56eff56031c/backend/test/auth.test.js) — MIT | Read test intentions: bad login, generic response, no password hashes in returned data, session login/logout. | Turns security behaviour into observable tests. | Rewrite all tests in pytest; do not port JavaScript or test fixtures. |
| TicketShow [`model.py`](https://github.com/saiamrutha-18/TicketShow/blob/e2e9587bd218928c1eb0b89d83eb80f4f5d1fdac/model.py) — MIT | Notice the unique username field and login form validation. | Shows the relationships between user data and a login form. | TicketShow's `app.py` has a hard-coded secret and literal admin credentials. Do not follow its account/role flow. |

## 中文学习说明

不要把 authentication 当成一整段可以“搬过来”的代码。先理解 **input validation → password hashing → session → authorization → test** 这个流程，再用 Flask 的方式自己实现。浏览器提交 registration/login form；服务器验证输入；密码只保存为 hash；登录成功后把 `user_id` 放进 session；之后每个受保护的 route 都从 session 取得当前用户，而不是相信 URL 或 form 里的 user ID。

使用 English technical terms 时，请记住：`password hash` 不是 password；`session` 是服务器信任的登录状态；`authorization` 是“这个已登录用户是否有权访问这条数据”；`CSRF` 用于保护会改变数据的 form request。

## Learning checkpoints and original tasks

1. **Explain before coding:** write a short note in the DEV issue: why the database needs a unique email/username constraint even if the form checks duplicates.
2. **Design:** agree the `users` columns and the login/session contract with the team. The session should store only the minimum stable identifier, such as `user_id`.
3. **Implement originally:** add registration and login routes/templates using Flask/Jinja and Werkzeug password-hash helpers; configure the secret outside version control; use POST/Redirect/GET with flash feedback.
4. **Protect:** implement a small `login_required` check/decorator and use it on race-entry/booking pages. Logout must be a state-changing POST protected by CSRF, not a public URL that changes state on GET.
5. **Test with pytest:** valid registration/login/logout; duplicate account; incorrect password and unknown account return the same safe message; protected route redirects/rejects; password hash is not rendered; an authenticated user cannot act as another user.
6. **Handover:** give Yan Nachuan the test command/results and traceability links; ask Jin Shihao to review the interface needed by race entry and booking.

## Acceptance reminders

- Never hard-code `SECRET_KEY`, administrator accounts, passwords or API keys.
- Never store or display plaintext passwords.
- Never trust a submitted `user_id`; derive the identity from the session.
- Use original Python and tests. The linked sources are evidence of concepts, not a code template.

