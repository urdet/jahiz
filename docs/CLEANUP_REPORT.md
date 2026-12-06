# Phase 1 cleanup and verification — 2026-12-04

## Preservation and checkpoint

The repository started with substantial modified/untracked backend, web, mobile and documentation work. Preserved it in `refs/checkpoints/phase1-2026-12-04`, commit `f32fa950212baa312c77c9637c9bfa641f1a9808`, parent `77364dd`. A temporary Git index created the snapshot without moving HEAD or altering the user's staging area. The sandbox initially blocked Git object writes; the authorized checkpoint was then created through escalation.

Ignored secrets/databases/builds are outside this Git snapshot. They were not deleted or reset. A SHA-256 manifest covers 55 existing nonignored mobile files, existing database files, `.env` and the real Git index; verification found zero changes. Existing user-deleted mobile test remains deleted, as it was before Phase 1. No mobile commands/builds were run.

Final comparison checked all 244 checkpoint files: only the 12 intended cleanup/documentation files changed and the three documented paths were removed. All eight requested documents exist with no broken local links. Temporary test servers were stopped; no baseline services were replaced.

## Executed cleanup

| File/area | Action and evidence | Validation |
|---|---|---|
| `web/src/Landing.tsx` + `LandingReference.tsx` | Replaced one-line re-export with the existing implementation; removed redundant implementation path. App still imports Landing. No dynamic module consumers found | Implementation text equals checkpoint's original implementation; build and landing test pass |
| `web/src/styles.css` | Removed unused old `.landing`, preview/journey/supervision selectors and their responsive rules; preserved cohort selectors sharing those lines | Source/reference scan, build, dashboard/cohort/landing browser tests; 3,983 source bytes removed |
| `web/src/App.tsx` | Removed unused `X` import only | Build and existing browser cases pass |
| `tools/freeze_migration.py` | Removed obsolete initial-schema generator. It would overwrite frozen `0001` with all current models despite follow-up revisions | No consumers/config references; migrations retained; fresh upgrade to `0003` and metadata comparison pass |
| `web/tests/overflow.mjs` | Removed stale standalone probe expecting staff login at `/`; current staff route is `/#login`. Existing dashboard tests cover viewport overflow | No script/config consumers; existing compact-screen test passes |
| `.gitignore` | Ignore `.impeccable/review/` generated captures; retained every existing image and `.impeccable/design.json` | Scope reviewed; no generated review evidence deleted |
| `docs/openapi.json` | Regenerated stale snapshot from actual imported app: 41 operations, including current enrollment/cohort/plan/download/draft routes | Exact semantic comparison with current `app.openapi()` passes |
| Documentation | Added/updated requested shared docs and marked conflicting older web/verification notes as historical | Current requirements, contracts, ownership, dependencies and acceptance linked |

No runtime feature, endpoint, database schema, migration, dependency version, mobile file or active visual style was redesigned. No dependency was proven unused, so none was removed. The landing stylesheet keeps its existing name because it remains live; renaming it adds little value in this phase.

## Retained / uncertain inventory

- `documents/`: original PDF/PPTX evidence, including similarly named editions. Hash comparison found no identical document pairs; retain originals.
- `jahiz.db`, pre-existing `tmp/*.db`, volumes and `.env`: persistent/private state; preserve. No retained database was migrated or seeded.
- `mobile/` and mobile capture/inspection tools: existing capabilities/evidence, outside web cleanup scope.
- Web images and fonts: active/dynamically constructed image URLs, CSS fallback/tooling references, licenses and planned Tajawal adoption justify retention. Bold-only Tajawal does not yet meet body typography needs.
- Root product/design context, historical redesign/verification notes and screenshots: preserve useful decisions/evidence; label conflicting claims as historical rather than deleting user work.
- `tools/extract_sources.py`, font tools, deployment/APK checks and demo verifier: identifiable manual developer tasks. Some use hardcoded addresses or optional tooling packages; modernize only when needed. Do not run font-fetch tooling during web-only work because it also writes mobile assets.
- `.venv`, `node_modules`, `.impeccable-runtime`, caches/builds and ignored temporary logs/scripts: local tooling/generated state, already ignored. Avoid deleting environments or unknown temporary evidence merely to reduce file counts.
- Current untracked backend routes/migrations/tests, web modules and mobile files are live user work, not disposable AI debris.

## Validation results

| Check | Before cleanup | After cleanup |
|---|---|---|
| Backend `pytest backend/tests -q` | 40 passed, 35.63s | 40 passed, 26.35s |
| `npm.cmd run build` | Pass; 1,650 modules | Pass; 1,649 modules |
| Vite CSS artifact | 67.61 kB / 14.95 kB gzip | 63.66 kB / 14.21 kB gzip |
| Vite JS artifact | 467.95 kB / 152.92 kB gzip | 467.95 kB / 152.92 kB gzip |
| Existing four Playwright cases | Initial run: 3 passed, cohort failed during dependency reload; cohort passed on isolated retry | All 4 passed in one run, 29.7s, against production build |
| Fresh SQLite Alembic upgrade | Disposable `browser-before.db` at `0003` | Fresh `browser-after.db` at `0003`; zero FK violations; metadata comparison has no differences |
| API snapshot and landing-source equivalence | Snapshot was stale / wrapper redundant | Exact schema and consolidated implementation comparisons pass |
| Protected-file manifest | Recorded before cleanup | Zero changes among 55 protected files |

Backend warning in both runs: Starlette TestClient's use of httpx is deprecated. No dependency was added solely to silence it. Windows blocked the `npm.ps1` shim; `npm.cmd` worked. Vite's initial cache write/reload was unreliable in the sandbox, so the final browser pass used production preview rather than treating the first failure as an application regression.

Browser validation copied the three existing spec files to ignored `web/test-results/phase1-{before,after}/`, changing only screenshot destinations and test config/server URL. Fresh synthetic databases were explicitly migrated/seeded; real APK download was read from the existing build. Original specs and screenshots under `docs/`/`.impeccable/` were not overwritten. Cases cover registration/cohort assignment, supervisor filtering/detail/intervention, compact navigation/RTL, public media/FAQ/reduced motion/download. Temporary evidence is under ignored `tmp/phase1/`; no private data is added to source control.

## Limits and final structure

No live PostgreSQL concurrency, Docker deployment, production controls, Flutter build, physical device, professional rule approval or complete accessibility certification was established. A supplementary CLI check invocation did not complete and was stopped; direct comparison of the migrated disposable SQLite schema succeeded. Historical reports do not substitute for these missing checks. Actual Nexora/complementary design images were not available. Security/data-loss findings remain roadmap work, not fixes claimed by cleanup.

```text
AGENTS.md                       shared development rules
backend/                        existing API/domain/rules/AI/migrations/tests
web/                            existing React app, public assets, tests/build config
mobile/                         preserved Flutter application
shared/rules/                   active versioned rule data
documents/                      preserved original source material
tools/                          source/font/deployment/demo checks
docs/                           PRODUCT, DESIGN_SYSTEM, ARCHITECTURE, API_CONTRACTS,
                                TASKS, DECISIONS, CLEANUP_REPORT + sourced/historical docs
PRODUCT.md, DESIGN.md, README.md existing context/entry points with current-doc pointers
```

The prioritized implementation plan and proposed first supervisor-dashboard package are in [TASKS.md](TASKS.md). Stop here for approval; Phase 2 has not started.
