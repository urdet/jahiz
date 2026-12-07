# Implemented architecture — 2026-12-05

The existing React/TypeScript/Vite/Tailwind, FastAPI/SQLAlchemy/Alembic and Flutter stack is retained. New web workflows use `/api/platform`; legacy `/api` contracts remain available. Mobile files and persistent databases were not modified.

| Boundary | Files / responsibility |
|---|---|
| Authentication and routes | web/src/App.tsx and api.ts; session-generation cancellation, 401 invalidation, per-principal page unmounts |
| Design foundation | components/WorkspaceShell.tsx, PlatformUI.tsx, workspace.css; feature styling experience.css; Cairo/Tajawal local fonts |
| Operational web | Dashboard.tsx, Pilgrims.tsx, Programs.tsx, Monitoring.tsx |
| Exercise workspace/media | ExerciseEditor.tsx, ExerciseMedia.tsx, media.ts and ExerciseEditor.css; multipart ingress backend/api/media.py and bounded validation backend/services/media.py; persistent filesystem assets |
| Admin editors | Admin.tsx, ProgramEditor.tsx; immutable exercise-version references and all 14 days |
| Compatibility | Cohorts.tsx; LegacyPrograms.tsx and Workspace.ProgramBuilder for older drafts |
| API | backend/api/platform.py; legacy routes/enrollment/downloads remain included |
| Domain services | platform_content.py, allocation.py, platform_journeys.py, platform_notifications.py, reminders.py, plus existing workflow.py |
| Persistence/validation | backend/models/platform.py and schemas/platform.py; additive migrations 0004–0005 after frozen 0001–0003 |
| Verification | backend/tests/test_platform.py, web/tests/platform.spec.ts and existing browser cases; tools/verify_platform.py manages disposable stacks |

## Domain decisions

Five concrete content kinds share an immutable version lifecycle: exercises, questionnaires, assessments, categories and templates. LibraryItem holds identity/archive/revision; LibraryVersion snapshots definition, approval and author. Submitted questionnaires/assessments snapshot definitions. Programs copy template definitions; changes do not mutate the source or another pilgrim. Session prescriptions retain exercise-version IDs and snapshots.

Capacity is a hard 49 directly responsible pilgrims per active supervisor. Cohort co-supervision preserves existing access but does not consume another direct allocation slot. Ordered PostgreSQL supervisor-row locks and SQLite writer transactions serialize allocation; a FIFO waiting table retains unallocated pilgrims and notifies administrators. Reassignment and deactivation preserve history and safe ownership.

JourneySession groups exercises into a daily session. Activation also creates compatible legacy exercise/session records for the existing mobile client. Counts exclude bridged duplicates, distinguish interrupted from completed, and keep missing condition/results missing. Legacy reports synchronize journey state without fabricating new measurements.

Assessment cycles allow repeated initial/final results. Comparisons require compatible keys/types/units; incompatible or absent measurements receive an explanation instead of a fabricated zero or universal readiness score. Category rules only suggest; a supervisor records the final decision. Safety/classification content requires explicit professional approval, separate from ADMIN role.

Alerts retain legacy severity/open-closed behavior plus acknowledgement/escalation/resolution events. Closing never lifts suspension. Messages and in-app notifications are scoped to responsible/authorized participants. External delivery attempts remain visibly blocked until configured providers exist.

Reminder dispatch uses durable per-session markers and schedule timezone snapshots. The admin endpoint and tools/dispatch_reminders.py perform one committed dispatch; external scheduling is a deployment responsibility.

## Safety and limits

Consent, active staff, staff/pilgrim token separation, direct/cohort access and explicit professional authority remain server-enforced. Locked dossier refreshes avoid stale suspension/consent decisions. Intake edits preserve unrelated draft data. CSV values are formula-neutralized, and account changes abort/discard prior requests. The API handles empty/non-JSON failures and clears sessions on 401.

Tests verify migrations, legacy compatibility, version isolation, permissions and independent SQLite allocation. Live PostgreSQL concurrency is not yet verified. Existing demo deployment still needs production identity/recovery/revocation, HTTPS, rate controls, stable secrets, backups/restore and privacy/retention policies before real data. Existing safety rules remain pending professional validation; software tests grant no clinical approval.

See API_CONTRACTS.md, TASKS.md and VERIFICATION.md for contracts, current completion evidence and exact limitations.

## Flutter journey update

Flutter now uses a principal-scoped API client, a protected Android account store, a durable submission queue, and separate workspace and session routes. Older Flutter clients can continue to use the legacy API. The mobile projection reuses the platform journey, safety, assignment, questionnaire and notification services. Shared schedule eligibility and the additive mobile receipt migration are part of the server deployment. Deploy the backend migration/contracts before upgrading clients. See mobile/README.md for local persistence and build targets.

Migration 0007 advances PostgreSQL ID sequences for demo tables that already contain explicit IDs. The demo seed aligns the same counters before committing a new dataset. Existing records and exercise approvals are preserved.
