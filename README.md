# SWE301 Marathon Race Entry and Kit Collection Booking System

## Project Overview
A web-based prototype developed for SWE301 Software Verification and Validation (SA3) at Xiamen University Malaysia.

The project focuses on implementing and testing essential marathon registration and race kit collection booking functions.

## Technology Stack
- Backend: Python Flask
- Frontend: HTML, CSS, JavaScript and Jinja templates
- Database: SQLite
- Version Control: Git and GitHub

## Development Methodology
We adopt a Lightweight Agile–Incremental Development Model with small iterations, feature branches, code reviews, and continuous testing.

## Initial Development Scope
- F01: User Registration
- F02: Login / Logout
- F03: Marathon Race Entry
- F05: Race Kit Collection Booking

The authoritative requirements baseline is `docs/requirements/SWE301_Marathon_SRS_v2.0_Aligned_Baseline.pdf`; approved configuration values are in `docs/requirements/MVP_CONFIGURATION.md`.

## Team Responsibilities
- Test Leader: Yan Nachuan — Project coordination, test planning, progress monitoring and requirements traceability
- Developer A: Hu Rui — Account registration and authentication
- Developer B: Jin Shihao — Race entry and collection booking

## Collaboration Workflow
1. Create a GitHub Issue for each development task.
2. Develop changes on feature branches rather than directly on main.
3. Commit and push changes with meaningful messages.
4. Open a Pull Request for review before merging into main.
5. Record actual work and evidence in individual weekly logbooks.

## Project Status
DEV-01 shared infrastructure is complete. DEV-02 registration and DEV-03 login/logout are implemented and tested locally on `feature/dev-02-03-authentication`; feature review and publication are pending. Race-entry and booking code remains on the separate `feature/race-booking` branch and is not merged here.

## Local setup

Use Python 3.12 or a compatible Python 3 release. The commands below are for Windows PowerShell.

### 1. Create the environment and install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

`requirements.txt` pins Flask, Flask-WTF (CSRF protection), email-validator (email syntax checks) and tzdata; `requirements-dev.txt` adds pytest. Email checks do not query DNS or send mail, and `.test` addresses are accepted for this educational prototype.

### 2. Configure the application secret (required)

No secret is stored in this repository, so the application refuses to start until `MARATHON_SECRET_KEY` is set:

```powershell
$env:MARATHON_SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

`$env:` values apply to the current PowerShell session only. Set the variable again in a new session, or add it to your PowerShell profile.

This project does not depend on `python-dotenv`, so the Flask CLI will **not** read a `.env` file. Setting the environment variable is the supported workflow; `.env.example` lists the available variables.

| Variable | Purpose | Default |
| --- | --- | --- |
| `MARATHON_SECRET_KEY` | **Required.** Signs session cookies and CSRF tokens. | none — startup fails |
| `MARATHON_DATABASE` | SQLite database file path. | `instance/marathon.sqlite3` |
| `MARATHON_COOKIE_SECURE` | Set to `1` when served over HTTPS so cookies require TLS. | `0` (local HTTP) |

### 3. Initialise the database and seed the approved demo data

```powershell
$env:FLASK_APP = "app:create_app"
.\.venv\Scripts\flask.exe init-db
.\.venv\Scripts\flask.exe seed-db
```

`init-db` creates the six shared tables and preserves any existing data. `seed-db` inserts the approved `XMUM Demo Marathon 2027` configuration (three race categories and five collection slots from `docs/requirements/MVP_CONFIGURATION.md`) and is idempotent: running it again verifies the stored values instead of duplicating them. If a stored record differs from the approved configuration, the command exits non-zero and changes nothing. Records outside the approved configuration are reported as warnings and are never deleted.

The database defaults to `instance/marathon.sqlite3`; set `MARATHON_DATABASE` to use a different file.

### 4. Run the application

```powershell
$env:FLASK_APP = "app:create_app"
.\.venv\Scripts\flask.exe run --debug
```

The baseline endpoint `GET /health` returns `{"status":"ok"}`.

Open `/register` to create a fictional test account, then `/login` to sign in
with its email address and password. Registration collects name, username,
email, password and confirmation. Passwords need at least 8 characters with
letters and digits; a special character is not mandatory. Username/email
uniqueness is case-insensitive. Passwords are never trimmed, stored in
plaintext, or echoed into the form after a failed request.

Registration redirects to `/login` without automatically signing in. Login
replaces the old session with the verified `user_id`. When the race blueprint
is present it redirects to the agreed `/races` endpoint; on this auth-only
branch, `/login` displays the signed-in user and a POST/CSRF-protected sign-out
button. Signing out clears the current browser session. No account dashboard,
password-reset flow, Remember Me feature or fixed demo account is added.

### 5. Run the tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Tests use an explicit test secret and one isolated SQLite database per test. `pytest.ini` keeps temporary files in the git-ignored `.pytest_tmp/` folder so the suite does not depend on the system temp directory.

Authentication acceptance coverage is in `tests/test_auth.py`. CSRF remains
enabled; tests validate token rotation after login and reject missing, invalid
and pre-login tokens. The shared fixture clears Flask-WTF's request cache
between requests even when a test keeps its database app context open.

### 6. Verify compatibility with the existing race/booking branch

```powershell
.\.venv\Scripts\python.exe scripts/check_auth_integration.py
```

This reads the locally cached `origin/feature/race-booking` Git snapshot,
extracts it under `.tmp/dev02-03/`, overlays the current authentication module,
templates and test fixtures, and runs both suites plus real
registration → login → entry → booking → logout and cross-user tests. It does
not merge, push, or alter either source branch. The evidence includes the
business commit SHA, overlay file hashes, console output and JUnit XML; the
latest snapshot location is recorded in `.tmp/dev02-03/latest-integration.json`.

Only the branch rename was published. Commits, Issue updates, PR creation,
review and merging for DEV-02/03 remain local or pending as appropriate.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/README.md](docs/README.md) for the collaboration process and project-record templates.

## Notes
This is an educational prototype for software verification and validation, not a production marathon management service.
