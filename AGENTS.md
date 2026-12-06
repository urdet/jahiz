# Jahiz development rules

- Full admin/supervisor web and necessary backend implementation is authorized by the 2026-12-04 follow-up brief. Continue implementing/integrating/testing without milestone approvals. Preserve `mobile/`, persistent data, secrets, volumes and original `documents/`.
- Current brief: `docs/PRODUCT.md`. Target web direction: `docs/DESIGN_SYSTEM.md`. Implemented architecture/contracts: `docs/ARCHITECTURE.md`, `docs/API_CONTRACTS.md` and current source/OpenAPI. Work/ownership: `docs/TASKS.md`. Root product/design files and older redesign notes are historical where they conflict.
- Lead owns shared contracts/docs, App/api integration and supervisor workflows. Agent A owns workspace.css, shared shell/primitives and dashboards. Agent B owns Admin.tsx/ProgramEditor.tsx. Agent D owns backend models/APIs/migrations/tests. QA reviews integrated behavior independently after implementation. Never edit another agent's owned files concurrently.
- Assign narrow tasks, one owner per file. Serialize shared-file edits or use isolated worktrees. Report concise evidence by path/symbol; distinguish source-derived defects from observed behavior and untested risks.
- Preserve existing user changes. Create a Git checkpoint before destructive cleanup. Verify imports, runtime/dynamic asset references, CSS consumers, scripts and build configuration before deleting. Document uncertain files. Never reset/clean the working tree or delete a database to fix a test.
- Preserve migrations `0001`–`0003`; add subsequent migrations rather than regenerating the baseline. No dependency/stack/abstraction changes without demonstrated need.
- Server authorization is authoritative. `ENCADRANT` means supervisor; `ADMIN` does not imply `clinical_authority`. Preserve direct and cohort-derived scope until a replacement policy is approved.
- Preserve consent, persistent suspension and deterministic safety precedence over AI. Closing an alert never resumes exercise. Do not invent clinical thresholds, exercise doses, validation or activation APIs. Existing rules remain pending professional validation.

## Verification

```powershell
.\.venv\Scripts\python -m pytest backend/tests -q
cd web
npm.cmd run build
```

- Use `npm.cmd` on this Windows host; its PowerShell shim is blocked by execution policy.
- Browser tests require disposable migrated/seeded synthetic data and an explicitly selected server. They mutate records and overwrite screenshots. `JAHIZ_TEST_URL` controls the Playwright target (default 5173); `test:redesign` defaults to 5177. Chrome is currently hardcoded.
- `docker compose up` migrates/seeds automatically. Do not use retained volumes for audit checks or run `down -v` for verification.
- In-memory SQLite tests do not prove PostgreSQL row-lock/capacity guarantees or migration correctness. Verify those with independent transactions and isolated databases.
- Keep generated files ignored. Synchronize contracts/tasks/decisions with actual changes; never present historical test results as current.
