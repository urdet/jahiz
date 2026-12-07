# Implementation status — 2026-12-05

The complete admin/supervisor web and additive backend package is implemented under the full follow-up authorization. No further milestone approval is required. Flutter, original documents, retained data and secrets are preserved.

| Owner | Delivered | Evidence |
|---|---|---|
| Lead | Authentication/account isolation, route integration, profiles/forms/comparison, programs, sessions, alerts, messages/reports, compatibility and contracts | Production build; integrated browser suite |
| Agent A | Horizontal shell, scoped design/primitives, RTL/responsive dashboards; independent visual/workflow QA | Final desktop/compact captures and correction confirmation |
| Agent B | Supervisor management, versioned library editors, 14-day editor, settings/delivery | Real API browser workflows |
| Agent D | Domain models/APIs, transactional allocator/FIFO, snapshots/versioning, journeys, messages/notifications/reminders, migrations 0004–0005 | 61 backend tests |

## Exercise editor follow-up

Implemented the professional split-panel exercise editor with four sections, live phone preview, compact measurement cards and section navigation and Review saving. Added validated PC uploads, YouTube/native media rendering, errors/retry/cancellation and persistent asset storage. Existing version history remains intact. [Scope and storage](exercise-editor.md).

## Current verification

- 61 backend tests passed in 116.95s; one upstream Starlette/httpx deprecation warning.
- TypeScript/Vite production build passed. All 14 real-browser tests passed on a newly migrated/seeded synthetic database; persisted library/authentication and uploaded PNG bytes survived API restart.
- Screenshots cover 17 major desktop destinations, compact/table layouts, supervisor profile/editor/messages and failure states. Material corrections confirmed: mobile containment, readable scrolling tables, RTL ratios, snapshot labels/version numbers, program save feedback, homepage anchor routing, keyboard skip link, icon request and scoped body typography.
- Migration roundtrip/data preservation/head metadata and independent SQLite allocation/reminder concurrency are automated. PostgreSQL row-lock behavior remains unverified because Docker daemon is unavailable.
- Protected-file manifest: 55 checked, 0 changed; existing mobile/user changes and Git index preserved. No destructive cleanup, database reset or retained-volume audit was used.

## Operational follow-up

1. Apply `alembic -c backend/alembic.ini upgrade head` before launching the updated app. Keep migrations 0001–0003 intact.
2. Install a scheduled invocation of `tools/dispatch_reminders.py` with an explicitly selected `DATABASE_URL`. Admin Settings can dispatch today's reminders manually; repeated runs cannot duplicate session reminders.
3. Supply real email/push transports and credentials before expecting external delivery. In-app notifications already work; unavailable transports are visibly blocked.
4. Verify PostgreSQL migration/concurrency using an isolated database once a server is available. Do not reuse retained volumes for audit checks.
5. Integrate the additive mobile endpoints in a separately scoped Flutter change if the new questionnaire/session/message features are wanted on the client. Existing mobile APIs remain compatible.

Explicit professional validation remains necessary for exercise/assessment/category content and existing safety rules. ADMIN alone does not confer this authority. Closing an alert never resumes exercise. No new clinical thresholds, automatic eligibility decisions or exercise doses were invented.

Production identity/recovery/revocation, HTTPS, secret rotation, backups and privacy/retention remain deployment responsibilities before real data. New professional forms are Arabic; existing navigation language choices are preserved, without claiming complete French/English translation.

## Mobile follow-up

The redesigned Flutter workspace integrates the scoped overview, grouped and legacy sessions, versioned questionnaire, safety, messages and progress routes. Staff dossier check-ins and reported exercise measurements use the same stored records. Install migration 0006 before deploying the new mobile client. See mobile/README.md for runtime configuration and platform storage behavior.
