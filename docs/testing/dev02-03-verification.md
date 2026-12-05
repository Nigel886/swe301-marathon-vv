# DEV-02/03 Local Verification — 26 November 2026

**Branch:** `feature/dev-02-03-authentication`.
**Feature implementation commit:** `fc385a3` (`feat(auth): implement DEV-02 registration and DEV-03 sessions`).
**Scope:** Issues #2 (registration) and #3 (login/logout/session identity).
**Status:** Implemented and verified locally; publication, PR review, Test Leader acknowledgement and merge are pending. Only the requested branch rename was performed remotely.

## Acceptance evidence

| Area | Verification | Result |
| --- | --- | --- |
| Registration | Required/omitted fields, length boundaries, ASCII usernames, email syntax, normalisation, case-insensitive duplicates and competing requests | Passed |
| Passwords | At least 8 characters with letters/digits, confirmation, no extra special-character restriction, unchanged whitespace, verifiable hash, no response/session disclosure | Passed |
| Database writes | Atomic registration, final database uniqueness safeguard, no partial rows on rejected input | Passed |
| Authentication | Email/password login, generic unknown/wrong-password feedback, old session cleared, verified persisted identity, invalid/deleted identities rejected | Passed |
| Logout and CSRF | POST-only logout, missing/invalid/stale token rejection, new CSRF token required after login, current client no longer authenticated after logout | Passed |
| Standalone destination | `/register` redirects to `/login`; standalone login displays signed-in state at `/login` without a redirect loop | Passed |
| Integrated destination | Existing `race.list_races` endpoint redirects to `/races` | Passed |
| Real business interoperability | Actual registration/login forms followed by entry/booking, logout, anonymous rejection and two-account ownership checks | Passed in disposable snapshot; business source not merged |
| Browser | Edge headless at 1280px and 390px; server-side rejection with native validation bypassed, field retention, password clearing, login/logout and no horizontal overflow | 6 checks passed; 4 screenshots visually inspected; no page errors |

The provisional Issue #2 special-character wording and Issue #3 Username/Email wording defer to the confirmed requirements. The implementation follows the approved SRS/MVP policy: letters plus digits, and Email + Password login.

## Commands and reports

Run from the repository root with the installed project environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -q --junitxml=.tmp/dev02-03/standalone-results.xml
.\.venv\Scripts\python.exe scripts/check_auth_integration.py --business-ref 14155f482dbbd04c4c6d00641a0d07bb1f4903ba
.\.venv\Scripts\python.exe -m pip check
git diff --check
```

- Standalone: **173 passed**, comprising the original 101 infrastructure cases and 72 authentication cases.
- Disposable integration: **184 passed**, combining shared/auth cases, 8 existing business cases and 3 real-account interoperability cases.
- `pip check` reports no broken requirements; the installed environment is saved locally in `.tmp/dev02-03/environment.txt`.
- Console/JUnit evidence is under ignored `.tmp/dev02-03/`. `latest-integration.json` identifies the current integration directory and includes business SHA, local baseline HEAD and overlay hashes. Overlay hashes identify the tested worktree even when the local commit has not yet been created.
- Browser evidence: `.tmp/dev02-03/browser-results.json` and `register-desktop.png`, `register-validation.png`, `signed-in-desktop.png`, `register-mobile.png` in the same directory. The normal browser tool was unavailable; the existing local Edge executable was used with an isolated headless profile and a localhost-only preview database.

The browser test used fictional `.test` accounts in an ignored temporary database. No secret, generated database, virtual environment, screenshots or local test artifacts are tracked in Git.

## Handover and limits

- Shared auth exports: `bp`, `current_user()`, `current_user_id()`, `login_required(view)`, `login_user(user_id)`, `logout_user()`.
- `current_user()` exposes safe user columns only and is rechecked on each request. Identity is `session["user_id"]`; submitted user IDs do not authorise access.
- Session behaviour uses the approved Flask signed-cookie model. Logout clears the current client session; server-side revocation of a separately copied historical cookie is not introduced by this work.
- Race/booking snapshot: `14155f482dbbd04c4c6d00641a0d07bb1f4903ba`. Its existing `require_participant()` consumes the same session key. This verification does not merge that code or replace its owner's review.
- Auth navigation and shared CSRF fixture corrections require review together with feature changes. The fixture clears request-local Flask-WTF caches between requests while keeping CSRF enforcement enabled.
- No administrator, password reset, Remember Me, email delivery, schema migration or deliberately inserted classroom defect is included.
- Personal work hours and Test Leader verification remain for the actual owner/reviewer to record. No approval is inferred from a test pass.
