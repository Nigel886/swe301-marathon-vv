# Development Journal

> Template — enter factual information only.

| Date | Iteration / task | Work completed | Evidence / links | Issues and decisions | Author |
| --- | --- | --- | --- | --- | --- |
| 2026-11-26 | Iteration 1 / DEV-02 and DEV-03 | Implemented local registration, server-side field validation, password hashing, email/password login, POST logout and verified session helpers. Updated auth pages and shared account navigation. | Issue #2/#3; feature commit `fc385a3`; `tests/test_auth.py`; 173 standalone cases and 184 snapshot cases passed; `docs/testing/dev02-03-verification.md`. | Followed approved SRS/MVP rather than provisional Issue wording: no required special character; Email-only login. Login uses existing `/races` when integrated and `/login` signed-in state otherwise. | Hu Rui, Codex-assisted local implementation |
| 2026-11-26 | DEV-02/03 regression and interoperability | Added real-CSRF acceptance tests and disposable integration runner over business commit `14155f4`; exercised real signup/login/entry/booking/logout and cross-account isolation. Corrected shared CSRF fixture caching across an externally held test app context. | `scripts/check_auth_integration.py`; `scripts/auth_integration_cases.py`; overlay manifest and JUnit output in ignored `.tmp/dev02-03/`. | Business source was not merged. Only branch rename was published; feature push, PR and reviewer approval remain pending. No personal work hours or reviewer verification invented. | Hu Rui, Codex-assisted local verification |
