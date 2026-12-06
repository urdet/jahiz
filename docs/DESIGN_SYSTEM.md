# Implemented web design system

Updated 2026-12-05. Implemented admin/supervisor workspace under the full follow-up authorization. This supersedes conflicting historical web direction in root `DESIGN.md`, root `PRODUCT.md` and older surface notes. Source remains the record of current appearance. Mobile design is unchanged.

## Authority and intent

Arabic RTL-first operational workspace. The supplied Nexora Medical image is the primary composition reference; the two complementary dashboards inform density and operational grouping. The implementation uses horizontal navigation, varied panel proportions and restrained yellow highlights, with Jahiz terminology and actual API data. Current captures are in `.impeccable/review/final/`.

Use asymmetric cards to express task importance, intentional whitespace, rounded surfaces, strong typography, horizontal navigation and purposeful data visualization. Yellow must identify meaningful highlights/progress/selection. Urgent follow-up precedes promotional content. Avoid uniform empty cards, decorative charts, excessive gradients, borders and shadows.

| Token | Starting value | Use |
|---|---|---|
| Primary | `#126343` | Main actions/navigation |
| Highlight | `#EBC342` | Selected/highlighted surfaces and progress |
| Canvas | `#F5F5F0` | Workspace |
| Surface | `#FFFFFF` | Cards/forms |
| Ink | `#18241E` | Text, including on yellow |
| Critical | `#D64545` | Critical indicator plus explicit label/icon |

Verify actual contrast in every state: 4.5:1 normal text, 3:1 large text/non-text controls. Use ink on yellow, not white. Derive darker critical text/action tokens when necessary; do not assume every palette pairing is accessible.

Calculated palette pairs: green/white 7.26:1; ink/yellow 9.48:1; white/yellow 1.69:1; critical/white 4.38:1; critical/canvas 4.00:1. The supplied critical red therefore needs a darker companion for normal text/actions; keep its indicator role. These are color calculations, not a current-interface accessibility certification.

- Headings: Cairo; body: Tajawal. Cairo and Tajawal regular/medium/bold are locally served; font licenses and fallbacks are retained.
- Spacing: 4/8/12/16/24/32/48px. Align outer edges; content determines height. Card radii: 12/16/24px according to scale.
- Start body around 16px with comfortable Arabic line height; validate real content and 200% zoom. Show units/denominators and use tabular numerals for comparable values.
- Reuse restrained Lucide icons and Radix dialog/Button foundations. Status never depends on color alone. Aim for 44px interactive targets and visible focus.

## Exercise authoring workspace

The exercise-only editor uses General/Media/Measurements/Review tabs, a persistent desktop phone-content preview, compact measurement cards and section navigation and Review saving. PC uploads, YouTube/direct links, thumbnails and resource errors are supported. Compact layouts stack the preview. Arabic RTL and existing content-version history remain intact. Scope and storage details: [exercise-editor.md](exercise-editor.md).

## Workflow and reusable components

Dashboard follow-up: the supplied emerald supervisory dashboard informs a compact five-metric overview, restrained icon tiles, session-completion ring and grouped workflow panels. Metric cards and section links navigate to the existing scoped routes; summary CSV exports the actual overview values. Existing alert priority, scope/capacity semantics, empty/error states and professional authority remain unchanged. No readiness score, synthetic sparkline or weekly comparison is introduced. Page title/subtitle remain visually omitted per user preference. Latest changes passed TypeScript checking; browser and test suites were not run for this follow-up.

Group fourteen current destinations into a few horizontal primary task groups with accessible secondary navigation. Preserve every destination and admin restriction. Compact navigation needs focus management, Escape dismissal and focus return. The shell groups work into overview, pilgrims, preparation, follow-up and administration; permissions also remain server-enforced.

Supervisor overview order: heading/freshness → urgent/open follow-up → pending assessments/contact work → concise factual counts/progress → recent activity. Asymmetry follows task importance, with urgent work early in DOM and visual order. Do not imply appointments, capacity remaining, readiness scores, category validation or messages unsupported by current APIs. Distinguish no sessions/program from recorded zero completion.

Build a scoped operational header/nav, page heading, metric, priority case row, task panel, pilgrim table, badge, field and feedback/empty state from real repetition. Keep public landing styles isolated; do not create an unused component framework.

Every data surface needs loading, populated, empty, unavailable/error/retry, stale indication, success and disabled/busy states. Failed fetching must not claim no alerts. Preserve older data only with explicit freshness. Clear all principal-scoped state on logout/401/account change and discard prior-account requests.

Use logical CSS properties, bidi isolation/`dir="auto"` for mixed scripts, localized dates/accessible labels, semantic tabs and task-ordered keyboard navigation. Verify reduced motion, keyboard/dialog behavior, long Arabic labels, 200% zoom and overflow at 1440/1024/768/390px. Current acceptance evidence is in [VERIFICATION.md](VERIFICATION.md).
