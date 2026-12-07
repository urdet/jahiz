# Jahiz — current product and implementation

Updated 2026-12-05. The 2026-12-04 follow-up authorizes full admin/supervisor web and necessary backend work without milestone approvals. This supersedes the earlier Phase-1 stopping point. Flutter and original documents remain unchanged.

Jahiz supports physical preparation for pilgrims under sports-science supervision. It does not diagnose or infer medical readiness. Web is Arabic RTL-first; existing French/English navigation remains available, without claiming complete translations of the new forms.

## Implemented journey

Registration/consent → versioned questionnaire answers → automatic assignment to an active supervisor with fewer than 49 directly assigned pilgrims, or FIFO waiting → configurable initial assessment → explained category suggestion and recorded supervisor decision → independent 14-day program → scheduled sessions, reminders, pause/rest/stop and reports → final assessment and compatible comparison.

Admins manage supervisors, explicit professional delegation, assignments/waiting, five versioned content libraries, settings and delivery visibility. Supervisors manage authorized dossiers, assessment cycles, classification, programs, sessions, alerts, messages and reports. Direct and cohort-derived access are both preserved. Shared cohort supervision does not consume an additional direct allocation slot.

Exercise definitions support validated PC uploads and YouTube/direct URL-based video/GIF/image/slides and typed measurements; questionnaires support typed, ordered, required/active questions. Assessments, categories and templates reference immutable versions. Individual programs deep-copy template definitions, so edits cannot change the source or other pilgrims. Existing legacy drafts/cohorts remain accessible.

Reports preserve bad/good/great condition, effort and pain including zero, elapsed time, measurements, interruption reasons and danger signals. Missing legacy values remain missing. Alert acknowledgement/escalation/resolution and interventions are recorded; closing an alert never resumes suspended activity. Messages and in-app notifications persist with scope enforced by the server.

## Boundaries

Explicit professional authority is separate from ADMIN. Assessment/exercise/category approval and program activation enforce this boundary. Existing safety rules remain pending professional validation; software tests grant no professional approval or new exercise doses.

Email/push providers are not configured: external delivery attempts are visibly blocked. Reminder dispatch is implemented and idempotent, with an admin action and explicit-database CLI; automatic operation requires an external scheduled task. Existing Flutter uses preserved legacy APIs; consuming new questionnaires, grouped session events, messaging and notifications requires a separate mobile integration.

Live PostgreSQL concurrency is not yet verified. Current validation uses disposable migrated SQLite and real browser interactions. Production identity lifecycle, HTTPS, secrets, backups and privacy/retention remain deployment responsibilities before real personal data. See [VERIFICATION](VERIFICATION.md), [architecture](ARCHITECTURE.md) and [contracts](API_CONTRACTS.md).

## Mobile follow-up

The Flutter redesign connects the pilgrim's Today, plan and messages destinations to the scoped platform API. A professional's published session, questionnaire versions, safety decisions and staff acknowledgement determine what the pilgrim sees. Android preserves pending submissions for the authenticated account. Browser sessions keep unsent health data in memory. The original eight-screen reference describes the earlier client. The current rules remain demo-only pending professional validation.
