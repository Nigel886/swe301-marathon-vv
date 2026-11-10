# Contributing

## Workflow

Use the Lightweight Agile–Incremental process: plan a small, traceable task, implement it on a feature branch, test it, review it, and merge it only after approval. Keep scope small and record actual work and evidence in the relevant project templates.

## Ownership and issues

Create an Issue for each task. State the requirement or objective, owner, acceptance criteria, risks, and links to evidence. Yan Nachuan leads testing and traceability; Hu Rui owns authentication work; Jin Shihao owns race-entry and kit-collection booking work. Ownership does not remove the need for review.

## Branches and commits

Use descriptive branches such as `feature/auth` and `feature/race-booking`; do not create or push those branches until work begins. Use meaningful, focused commits, for example `test: add health endpoint coverage` or `docs: add testing handover template`.

Do ordinary feature work outside `main`. Before starting and before opening a pull request, sync safely:

```powershell
git switch main
git pull --ff-only
git switch <your-branch>
git merge main
```

Never force-push shared branches or commit ordinary feature work directly to `main`.

## Pull requests, review, and tests

Open a pull request with a summary, linked Issue, test evidence, and any documentation changes. A reviewer checks scope, traceability, security, and test results before merging. Run the relevant tests locally and add or update tests for changed behaviour.

## Definition of Done

A task is done only when its acceptance criteria are met; code and documentation are reviewed; relevant tests pass; evidence is recorded; and no secrets, personal data, generated databases, or confidential Hidden Bug Log material are included.

## Conflicts and safety

Resolve conflicts deliberately: inspect both sides, preserve intended work, run tests, and ask the author or Test Leader when intent is unclear. Do not discard others' work to resolve a conflict. Keep credentials in local environment files, minimise personal data in project records, and keep the Hidden Bug Log in a separate access-controlled location.
