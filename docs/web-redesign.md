# JAHIZ web redesign

> Historical surface record. The new web brief and proposed next-phase acceptance are in [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) and [TASKS.md](TASKS.md), dated 2026-12-04. Phase 1 performs no redesign.

The existing React application now follows the supplied emerald and ivory references. Authentication, staff scopes, clinical permissions, rules, and mobile reporting endpoints remain in place. Arabic is the initial interface language, with persisted French and English choices. Backend-authored clinical explanations retain their source language and are directionally isolated.

## Delivered workflows

- Coordinator and administrator dashboards use scoped backend counts for pilgrims, missing T0 assessments, active assigned programs, recorded sessions, alerts, and inactivity. Missing assessment appointments are explicitly shown as dates to arrange.
- The directory has search, status filters, and ten-row pagination. Profiles expose consent, an initial questionnaire, declared health, daily mobile check-ins, assessments, reports, sessions, decisions, and professional interventions.
- Program drafts support individual objectives, weeks, dated sessions from the existing exercise library, optional authorized durations, instructions, preview, revision-controlled editing, and publication history.
- Publication requires clinical authority, consent, no suspension, future session dates, and `VALIDATED` library entries. The demonstration catalogue remains pending validation. Published plans cannot be edited; copying one creates a draft. Publishing appends sessions through the existing mobile contract and retains previous history. Session instructions and target duration are included in the API; the existing Flutter simulation screen remains unchanged.
- Monitoring shows planned, recorded, and overdue sessions, latest RPE/NRS, and status. Overdue means an unreported planned session dated before today; it does not alter the rules engine.
- Administrator user creation, activation, assignments, audit, rule configuration drafts, and report exports retain their existing permissions. Adding pilgrims remains administrator-only.

## Migration and running

Apply the additive migration before running the updated API:

```powershell
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
```

Migration `0002` adds program plans, nullable intake JSON on pilgrims, and nullable instructions on sessions. It does not rewrite clinical rules or existing records. Docker API startup already runs Alembic before seeding; `docker compose up -d --build api web` deploys the updated application while retaining the database volume.

The Vite proxy still defaults to port 8000. Set `JAHIZ_API_URL` to test against another API. On environments where Vite's config bundle directory is unavailable, run `npm.cmd run dev -- --configLoader runner`.

## Verification

- `python -m pytest backend/tests -q`: 34 passing tests, including draft scoping, stale revisions, clinical authority, validation blocking, suspended records, consent, duplicate publication, intake permissions, and published-session mobile API synchronization.
- `npm.cmd run build`: TypeScript and production bundling pass.
- `npm.cmd test`: existing desktop and mobile web workflows (requires API and Vite server); both pass. If the existing test-results directory is not writable, pass `--output=../tmp/redesign-regression` to the Playwright CLI.
- `npm.cmd run test:redesign`: real API browser workflows, all workspace navigation, directory/profile, draft creation/editing/preview, Arabic RTL, French/English, administrator access, drawer dismissal, and viewport overflow checks. Defaults to `http://127.0.0.1:5177`; override with `JAHIZ_TEST_URL`.
- Visual captures at 1440, 1024, 768, and 390 pixels, plus profile, builder, administrator, and open mobile drawer in `.impeccable/review/`. Independent visual review scored the identified fixes resolved and returned `ship`.

Verification used a separate synthetic SQLite database (`tmp/redesign-qa.db`), leaving the existing application database untouched. PostgreSQL deployment, Flutter rendering, and the optional Impeccable detector were not run; the detector engine was unavailable locally. The shared mobile API behavior is covered by backend tests.
