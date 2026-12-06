# Workspace density follow-up

PageHead and admin Head no longer display page titles or subtitles. Hidden page headings retain navigation context for assistive technology. Toolbar actions remain available; exercise editor page heading copy is also removed. Section labels, field labels, safety instructions and dialog titles remain meaningful content.

All library kinds now share the exercise directory layout: adjacent search/archive controls and a refresh/create action group. Pilgrim and supervisor creation actions moved next to refresh in their list controls. Shared authenticated-workspace CSS compacts table cells, thumbnails, badges and row actions, and keeps toolbar filters adjacent. Applies to all roles without changing authorization or data.

No test suites or browser checks were run for this follow-up, as requested. Changed TSX files passed a TypeScript syntax-only transpilation check; this is not a type check or runtime verification.

Program templates and individual programs now share compact session cards per day. Session editing uses a draft dialog with exercise cards and a separate exercise dialog; cancel discards dialog changes, while saving commits them to the parent draft. Existing program preview, ordering, duplication, day copying, fixed parameters and safety instructions remain available. Rest configuration is under advanced settings. Assessment exercise cards use the same presentation.

Named single-choice fields across the workspace use a shared searchable dropdown, preserving option values, disabled choices, submitted field names and change handlers. Multiple selection retains its native control. No dependencies or API contracts changed. TypeScript checking passed after the main card/dropdown integration; browser behavior remains unverified at the user's request.
