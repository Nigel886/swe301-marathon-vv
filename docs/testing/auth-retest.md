# Authentication retest, 23 December 2026

Hu Rui, F01 and F02. Codex-assisted local verification of the 22 December interim report.
The hosted build ID was unavailable. The local comparison uses `defect/F01-F05-merged`
at `4e8aa82` and `codex/hu-rui-auth-retest` at `9d99214`. The latter includes
the MR-01 fix in `387e8b8` and three additional registration cases.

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

## Registration observations

The [approved account policy](../requirements/MVP_CONFIGURATION.md#account-validation-policy)
requires email format validation and permits 3–30 ASCII letters, digits or
underscores in usernames. Neither finding reproduced on either local build.
No registration logic changed.

| Report | Input and result |
| --- | --- |
| MR-03, FR-02 | Submit the E4 address and `run01@gmailcom` separately with unused details. Both reached the server, returned the email format error and created zero rows. The configured validator rejects dotless domains. E4 shows the form before submission. |
| MR-05, FR-01/02 | Type `run_7A` into the form (MAN-SIGNUP-16). The POST returned 303 and the stored username preserved case. Login worked. Appending a space triggered the browser pattern error before POST. The original input cannot be recovered from E11. |

## Regression

Run with Windows, Python 3.11.9, Flask 3.1.2, email-validator 2.4.0,
pytest 8.4.2 and Edge 159.0.4402.78. Each test uses an isolated SQLite
database. Browser checks used fresh seeded databases and fictitious accounts.

```powershell
.\.venv\Scripts\python.exe -m pytest -q tests/test_auth.py tests/test_auth_integration.py
.\.venv\Scripts\python.exe -m pytest -q
```

| Run | Passed | Failed |
| --- | ---: | ---: |
| Original suite on 4e8aa82 | 182 | 4 |
| Updated auth tests on a copy of 4e8aa82 | 75 | 4 |
| Same auth tests on 9d99214 | 79 | 0 |
| Full suite on 9d99214 | 189 | 1 |

The new cases cover account switching, two malformed emails and the exact
username. The sole remaining full-suite failure, `test_race_capacity_and_duplicate`,
also failed before the auth change (MR-04). This branch is for authentication
review. Performance handover remains pending.
