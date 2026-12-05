# Individual Weekly Logbook

> Template aligned to Appendix E fields. Record actual work and retain evidence.

| Week / date | Actual work completed | Hours | Evidence (issue, PR, commit, test output) | Mistakes / issues | Lessons learned | Test Leader verification |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-11-26 / DEV-02, DEV-03 | Completed local registration/authentication with Codex assistance: validation, duplicate prevention, hashing, login/logout, session guards, forms, regression tests and temporary business-branch interoperability checks. Renamed local/remote branch to `feature/dev-02-03-authentication`; feature commits remain local. | Pending Hu Rui's actual-hours entry; not estimated | Issues #2/#3; `tests/test_auth.py`; integration runner and local `.tmp/dev02-03/` reports; local Git history | Initial continuous-request checks exposed Flask-WTF cache reuse in the test fixture; fixed and covered stale/absent/invalid CSRF tokens. Browser automation required a local environment fallback. | Keep approved requirement wording distinct from provisional Issue text; verify session identity against a persisted user; acquire a fresh CSRF token after session replacement; label snapshot interoperability separately from merged code. | Pending Yan Nachuan / Nigel886 review; no approval claimed |
