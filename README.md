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
Iteration 0 — Planning and repository initialisation.

## Local setup

Use Python 3.12 or a compatible Python 3 release. In Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\flask.exe --app app:create_app run
```

The baseline endpoint is available at `GET /health` and returns `{"status":"ok"}`.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/README.md](docs/README.md) for the collaboration process and project-record templates.

## Notes
This is an educational prototype for software verification and validation, not a production marathon management service.
