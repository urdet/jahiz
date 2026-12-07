# API contracts — 2026-12-05

The generated [openapi.json](openapi.json) and runtime `/openapi.json` describe exact request schemas and validation. Regenerate with `python tools/export_openapi.py`; importing the app for schema generation does not connect/migrate/seed retained data.

Legacy routes remain compatible. Additive web/domain routes are `/api/platform/*`. Staff/pilgrim JWT kinds are distinct; current staff activation, dossier scope, admin-only management and explicit professional approval are enforced server-side. ADMIN is not implicitly a professional validator.

## Platform envelopes and invariants

- Library kinds: exercises/questionnaires/assessments/categories/templates. GET returns `{items,total}`; items expose `id,kind,name,archived,revision,current_version,current_version_id,definition,validation_status`. POST creates; PATCH requires revision and creates immutable version history. Approval is explicit and versioned. Questionnaires also have admin-controlled definition.active and question-level active/required/order/options.
- Exercise media are validated URL-based video/GIF/image/slides; measurements define key/type/unit/fixed-or-entered/min/max/required. Prescriptions use immutable exercise_version_id, parameters, rest_seconds and instructions.
- Templates contain exactly 14 ordered day records; each has sessions with key/name/time/exercises. Empty sessions mean rest day. Individual programs deep-copy definitions, preserve template provenance, use optimistic revision and generate notifications on activation.
- Directory/overview/supervisors/waiting use real scoped database values. Capacity is fixed at49 direct allocations, excluding legacy co-supervision from the direct count. Null supervisor requests auto-allocate or queue; explicit over-capacity requests fail rather than overbook.
- Questionnaire responses use questionnaire_version_id and typed answers. Assessments use assessment_version_id, initial/final phase, cycle, nested results and observations. Comparison returns comparable changes and explained incompatible measurements.
- Session events support pause/resume/rest/interrupt. Reports keep condition bad/good/great, independent effort/pain0..10 (zero valid), elapsed time, interruption, danger signs and per-prescription measurement results. Missing legacy values remain missing.
- Alert actions are acknowledge/escalate/resolve plus notes/history; legacy intervention outcomes remain available. Resolution never clears suspension.
- Messages/notifications are real persisted scoped records. External email/push delivery statuses expose unavailable-provider errors rather than success.
- Common errors:401 identity,403 role/professional boundary,404 missing/out-of-scope,409 state/revision/capacity conflict,422 validation. Web handles string/validation-array detail and non-JSON failures.

- POST `/api/platform/reminders/dispatch` is admin-only and returns `{enabled,timezone,local_date,dispatched}`. Repeated/concurrent dispatches are idempotent. CLI requires an explicitly selected database.

- Exercise media: admin-only multipart POST `/api/platform/media/upload` with one `file` part returns `{url,name,mime_type,size,type}`. Public random GET/HEAD asset URLs support video ranges and immutable caching. Local limits are 10 MiB raster, 20 MiB GIF, 100 MiB MP4/WebM; unsupported/invalid MIME/content fails 415/422, size fails 413, malformed multipart 400, storage failure 503. See [exercise-editor.md](exercise-editor.md).

## Exact operation inventory

| Method | Path |
|---|---|
| POST | `/api/auth/login` |
| GET | `/api/auth/me` |
| POST | `/api/demo/mobile-login` |
| GET | `/api/pilgrims` |
| POST | `/api/pilgrims` |
| GET | `/api/pilgrims/{pid}` |
| PATCH | `/api/pilgrims/{pid}/intake` |
| GET | `/api/alerts` |
| POST | `/api/alerts/{aid}/interventions` |
| POST | `/api/pilgrims/{pid}/assessments` |
| GET | `/api/programs` |
| POST | `/api/pilgrims/{pid}/program` |
| GET | `/api/program-plans` |
| POST | `/api/program-plans` |
| PATCH | `/api/program-plans/{plan_id}` |
| POST | `/api/program-plans/{plan_id}/publish` |
| POST | `/api/follow-up/inactivity` |
| GET | `/api/rules` |
| GET | `/api/ai/metrics` |
| GET | `/api/rule-configurations` |
| POST | `/api/rule-configurations` |
| GET | `/api/audit` |
| GET | `/api/users` |
| POST | `/api/users` |
| PATCH | `/api/users/{uid}/active` |
| POST | `/api/pilgrims/{pid}/assignment` |
| GET | `/api/mobile/{pid}` |
| POST | `/api/mobile/{pid}/consent` |
| POST | `/api/mobile/{pid}/checkin` |
| POST | `/api/mobile/{pid}/assessment-draft` |
| POST | `/api/mobile/{pid}/sessions/{sid}/report` |
| POST | `/api/mobile/{pid}/danger` |
| POST | `/api/enrollment/register` |
| POST | `/api/enrollment/login` |
| GET | `/api/cohorts` |
| POST | `/api/cohorts` |
| PATCH | `/api/cohorts/{cid}` |
| POST | `/api/cohorts/{cid}/members` |
| POST | `/api/cohorts/{cid}/publish` |
| GET | `/api/downloads/android` |
| GET | `/api/platform/library/{kind}` |
| POST | `/api/platform/library/{kind}` |
| GET | `/api/platform/library/{kind}/{item_id}` |
| PATCH | `/api/platform/library/{kind}/{item_id}` |
| GET | `/api/platform/library/{kind}/{item_id}/versions` |
| POST | `/api/platform/library/{kind}/{item_id}/duplicate` |
| POST | `/api/platform/library/{kind}/{item_id}/approve` |
| GET | `/api/platform/supervisors` |
| POST | `/api/platform/supervisors` |
| PATCH | `/api/platform/supervisors/{uid}` |
| GET | `/api/platform/supervisors/{uid}/pilgrims` |
| POST | `/api/platform/assignments` |
| GET | `/api/platform/waiting` |
| POST | `/api/platform/waiting/promote` |
| GET | `/api/platform/pilgrims` |
| POST | `/api/platform/pilgrims` |
| PATCH | `/api/platform/pilgrims/{pid}` |
| GET | `/api/platform/pilgrims/{pid}` |
| GET | `/api/platform/overview` |
| POST | `/api/platform/pilgrims/{pid}/questionnaire-responses` |
| POST | `/api/platform/pilgrims/{pid}/assessments` |
| GET | `/api/platform/pilgrims/{pid}/comparison` |
| GET | `/api/platform/pilgrims/{pid}/category-suggestions` |
| POST | `/api/platform/pilgrims/{pid}/category` |
| GET | `/api/platform/programs` |
| POST | `/api/platform/pilgrims/{pid}/programs` |
| GET | `/api/platform/programs/{program_id}` |
| PATCH | `/api/platform/programs/{program_id}` |
| POST | `/api/platform/programs/{program_id}/activate` |
| POST | `/api/platform/programs/{program_id}/complete` |
| GET | `/api/platform/sessions` |
| POST | `/api/platform/sessions/{sid}/events` |
| POST | `/api/platform/sessions/{sid}/report` |
| GET | `/api/platform/alerts` |
| POST | `/api/platform/alerts/{aid}/actions` |
| GET | `/api/platform/messages` |
| POST | `/api/platform/messages` |
| GET | `/api/platform/notifications` |
| PATCH | `/api/platform/notifications/{nid}/read` |
| GET | `/api/platform/settings` |
| PATCH | `/api/platform/settings` |
| GET | `/api/platform/delivery-status` |
| POST | `/api/platform/reminders/dispatch` |
| GET | `/api/platform/mobile/{pid}/questionnaires` |
| POST | `/api/platform/mobile/{pid}/questionnaire-responses` |
| GET | `/api/platform/mobile/{pid}/sessions` |
| POST | `/api/platform/mobile/{pid}/sessions/{sid}/events` |
| POST | `/api/platform/mobile/{pid}/sessions/{sid}/report` |
| GET | `/api/platform/mobile/{pid}/messages` |
| POST | `/api/platform/mobile/{pid}/messages` |
| GET | `/api/platform/mobile/{pid}/notifications` |
| PATCH | `/api/platform/mobile/{pid}/notifications/{nid}/read` |
| POST | `/api/platform/media/upload` |
| HEAD | `/api/platform/media/{name}` |
| GET | `/api/platform/media/{name}` |
| GET | `/health` |

## Redesigned pilgrim client

The pilgrim token and path ID must match. GET `/api/platform/mobile/{pid}/overview` returns identity and consent; after consent it adds assignment, programme, local schedule date/timezone, safety configuration, current session references, pending questionnaires, unread count and scoped alert state. GET `/api/platform/mobile/{pid}/progress?cycle=N` exposes counts, comparison dates, compatible results, incompatible reasons, and dated legacy observations. Questionnaire items include the latest submission for the current version.

Sessions use `ref: {source, id}`, offset-aware dates and server-calculated actions. Grouped sessions carry the published prescription snapshot. Standalone legacy rows use legacy mutation paths. A partially reported bridge carries its legacy children for finishing outstanding exercises. GET is a fresh eligibility check before beginning/resuming. Future/missed sessions cannot start; late reports can preserve earlier activity.

Send `Idempotency-Key` on retryable authenticated mobile mutations. An identical operation replays its committed receipt; reuse with a different body conflicts. Danger accepts a session reference and observed pain or configured danger signs. The stop transaction can record evidence without a complete exercise report. Help/danger responses identify the alert when applicable. A committed alert is available to staff; an acknowledgement requires an explicit staff action. External delivery remains provider-dependent.
Exercise library creation and media upload accept administrators and professionally delegated supervisors. A supervisor creates an exercise in pending review and uses the explicit approval action. Editing, duplicating and archiving library entries remain administrator operations.
