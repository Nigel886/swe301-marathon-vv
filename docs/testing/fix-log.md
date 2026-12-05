# Fix Log

> Template — log verified fixes; do not include hidden-test details.

| Date | Defect ID | Summary | Fix reference | Regression test / evidence | Verified by | Status |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-11-26 | DEV02-TEST-01 | Shared CSRF fixture reused Flask-WTF g-cache across requests under the database fixture's held app context; repeated token generation could fail and request-valid flags could persist. | `tests/conftest.py`: preserve the client raw token; clear token/validation cache on request teardown. | Auth duplicate/login/logout flows and `test_login_invalidates_the_previous_csrf_token`; full standalone and snapshot suites. | Codex-assisted local verification; reviewer pending | Fixed and locally verified |
