# Authentication retest, 23 December 2026

Hu Rui, F01 and F02. Codex-assisted local verification of the 22 December interim report.
The hosted build ID was unavailable. Local testing started with `defect/F01-F05-merged`
at `4e8aa82`. On `codex/hu-rui-auth-retest`, `387e8b8` fixed logout, `9d99214`
added registration tests and `c48bb6e` recorded those results. The latest tested
application is `d148e63`, which fixes password comparison.

## MR-01 · Fixed locally, independent retest pending

Sign in, choose Sign out, use Back, open `/races` directly and register another
user in the same browser (AUTO04, BUG-SU-02, TC-10 and TC-11). The original
build displayed success while the first account remained visible and could
still load the race list. Logout popped `user` while login stored `user_id`.

Logout now clears the session and cached identity. Protected responses use
`Cache-Control: no-store`. On Edge, Back and direct navigation both led to
`/login`. Registration left the browser signed out. Signing in as the new
account, signing out and returning to the first account all succeeded.
The Flask tests also verify removal of the old CSRF token and authentication
checks for entry and booking forms, submissions and confirmations (FR-05, BR-01).
This covers the current client under Flask's signed-cookie model. A separately
copied historical cookie has no server-side revocation mechanism.

## Registration retest

The [approved account policy](../requirements/MVP_CONFIGURATION.md#account-validation-policy)
requires email format validation and permits 3–30 ASCII letters, digits or
underscores in usernames. No registration logic changed. The original 36 checks
covered 18 scenarios each on `4e8aa82` and `c48bb6e`. Repeating the same 18 on
`d148e63` produced identical form values, validation results, POSTs and stored
users. All 54 runs used separate databases. Only duplicate controls had a prior user.

| Report | Status | Input and result |
| --- | --- | --- |
| MR-03, FR-02 | Not Reproduced | Submit `michelle54@gmailcom` and `run01@gmailcom` separately. Both reached the server, returned HTTP 200 with the email format error and created zero rows. The corrected domain returned 303 and created one account. E4 shows the form before submission. |
| MR-05, FR-01/02 | Not Reproduced | Type or insert `run_7A` (MAN-SIGNUP-16). Both POSTs returned 303 and preserved all six characters. Login worked. A case-insensitive duplicate produced a separate error after submission. |

The E11 browser warning appeared before submission with a trailing ordinary,
non-breaking or zero-width space, or a fullwidth underscore. E11 cannot identify
the original characters. When browser validation was disabled, the server trimmed
ordinary and non-breaking spaces but rejected the other two variants. This separate
observation does not establish rejection of the exact username.

## Password comparison · Fixed locally (FR-04)

Registration hashed the exact password. Login stripped leading and trailing
whitespace before verification. On `c48bb6e`, an exact password containing
surrounding spaces failed and adding spaces to a plain password succeeded.
Commit `d148e63` verifies the original input. Email handling remains unchanged.

The nine cases in `test_login_preserves_password_spaces` cross leading, trailing
and both ends with exact, added and removed spaces. Six failed before the fix.
All nine pass afterwards. In Edge, exact spaced and plain credentials now both
reach `/races`. Adding or removing spaces returns a generic error, leaves no
authenticated session and denies access to `/races`.

## Regression

Run with Windows, Python 3.11.9, Flask 3.1.2, email-validator 2.4.0,
pytest 8.4.2 and Edge 159.0.4402.78. Each test uses an isolated SQLite
database. Browser checks used local databases and fictitious accounts.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_auth.py tests/test_auth_integration.py
.\.venv\Scripts\python.exe -m pytest -q
```

| Run | Passed | Failed |
| --- | ---: | ---: |
| Original suite on 4e8aa82 | 182 | 4 |
| 79 auth tests on a copy of 4e8aa82 | 75 | 4 |
| Same 79 auth tests on 9d99214 | 79 | 0 |
| Full suite on 9d99214 | 189 | 1 |
| 88 auth tests on a copy of c48bb6e | 82 | 6 |
| Same 88 auth tests on d148e63 | 88 | 0 |
| Full suite on d148e63 | 198 | 1 |

The 88 auth tests are included in the full suite. Browser checks are separate.
The sole remaining full-suite failure, `test_race_capacity_and_duplicate`,
also failed before the auth change (MR-04). This branch is for authentication
review. Performance handover remains pending.
