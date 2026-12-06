# Current decisions — 2026-12-05

- Full follow-up implementation supersedes the historical Phase-1 stop below. Preserve mobile, documents, retained data and secrets.
- Checkpoint before implementation: `refs/checkpoints/web-implementation-2026-12-04` = `847896c21a12d367c6ab55625f9ae66e760e40b3`; original branch/index retained.
- Keep the existing stack and migrations0001–0003. Add0004–0005; preserve legacy APIs and program/cohort workflows.
- Capacity49 counts direct responsibility; cohort co-supervision preserves scope without a second direct slot. Use transactional allocation and FIFO waiting.
- ADMIN does not imply professional authority. Preserve consent/suspension, deterministic safety precedence and explicit approval. Alert resolution cannot resume activity.
- Use immutable content snapshots and independent program copies; compare only compatible measurements and retain absent legacy data as absent.
- In-app messages/notifications and reminders are persisted. Email/push remain blocked without providers; install the reminder schedule externally using the explicit-database dispatcher.
- Verify against a disposable migrated synthetic database. SQLite tests do not prove PostgreSQL row-lock behavior. New mobile integration and production operations remain separately scoped.

## Historical Phase-1 decisions (superseded where conflicting)

# Decisions — Phase 1, 2026-12-04

| Decision | Reason / consequence |
|---|---|
| Stop after audit/cleanup/docs | Current request explicitly excludes redesign/features/mobile changes; next phase needs approval |
| Preserve full dirty working tree in a separate checkpoint ref | Existing tracked/untracked backend/web/mobile work is valuable; no branch movement or index changes |
| Checkpoint `refs/checkpoints/phase1-2026-12-04` = `f32fa950212baa312c77c9637c9bfa641f1a9808` | Snapshot made through a temporary index; ignored databases/secrets remain outside Git and untouched |
| Three bounded read-only specialist audits | Independent frontend, backend and QA findings without shared-file collisions; lead validates and owns cleanup |
| Keep React/Vite/FastAPI/SQLAlchemy/Flutter | Working implementation and pinned dependencies; no evidence justifies migration or new architecture |
| Consolidate active landing implementation, keep its CSS/assets | `Landing.tsx` was only a re-export; implementation moves there unchanged. Reference-suffixed CSS is live, not debris |
| Remove only verified obsolete code | Old CSS has no consumers; stale overflow probe is covered by current browser tests; initial migration generator must not rewrite an established chain |
| Retain every dependency, source document, migration, persistent database and mobile file | Imports/build/runtime references require dependencies; unclear age/purpose is not evidence of redundancy. Document hashes did not establish duplicate originals |
| Ignore generated review captures without deleting existing images | Avoid future screenshot churn; retain current user evidence and design metadata |
| Current phase docs supersede old web direction | Historical root palette/sidebar/font commitments conflict with the new brief; preserve their content with explicit pointers |
| Generate API snapshot from the imported app | Avoid inventing endpoints/models; imports build schema without connecting, migrating or seeding retained data |
| Tests use disposable synthetic data | Browser workflows write records and captures; baseline/post-cleanup runs must not mutate existing databases/images |
| Treat capacity/templates/categories as missing capabilities | Manual assignment/cohorts/revision counters do not satisfy atomic 49 limits, classification or immutable templates |
| Preserve consent/suspension and separate clinical authority | Admin is not a professional validator; alert closure cannot authorize exercise resumption |
| Repair account isolation before dashboard release | Cached admin data survives principal change in source; new shell must not inherit this privacy defect |
| Preserve intake drafts before expanding forms | Whole-JSON replacement currently erases unvalidated assessment drafts |
| Do not invent missing Nexora evidence or professional rules | Available attachment contains only text; target semantics/thresholds need real reference and validation |

Untested risks and acceptance gates are tracked in [TASKS.md](TASKS.md). Cleanup/reproduction evidence is in [CLEANUP_REPORT.md](CLEANUP_REPORT.md).
