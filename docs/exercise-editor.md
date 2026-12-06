# Exercise workspace — 2026-12-05

Mode: Operate. Preserve Arabic RTL, emerald identity, Cairo/Tajawal typography and existing immutable content versions. Scope: admin exercise authoring and shared exercise media previews; Flutter is unchanged.

`web/src/ExerciseEditor.tsx` replaces the exercise-only form with General, Media, Measurements and Review tabs. Desktop keeps a sticky phone-content preview alongside the editor. Compact layouts stack the preview below the active panel. Next/previous buttons sit below the active section; save/cancel appear in Review. The floating bottom action bar has been removed. Measurement cards expose common settings first and collapse stable identifiers/range constraints under advanced options. Existing questionnaire/assessment/template builders retain their workflows.

Media cards support local multi-file selection, drag/drop, upload cancellation/retry, captions, order, removal and existing slide groups. Uploads block saving until completion. YouTube watch, short, shorts, live and embed links resolve to an explicitly selected player; direct videos use native controls. The preview reports invalid links and resource failures. YouTube availability/embedding restrictions depend on the video owner; an external link remains available. No server-side requests are made to user-supplied media URLs.

## Storage and contract

- Admin-only `POST /api/platform/media/upload`: multipart, exactly one `file` part per request. Returns `{url,name,mime_type,size,type}`.
- Supported local files: JPEG/PNG/WebP (10 MiB), GIF (20 MiB), MP4/WebM (100 MiB). Content is checked independently of its declared MIME. Raster decoding is bounded; video containers are validated without transcoding or claiming every codec is browser-playable.
- Streaming limits reject oversized/truncated payloads and remove partial files. Random filenames publish atomically; existing assets are never overwritten. SVG/HTML and unsupported files are rejected.
- Public random asset URLs are reusable exercise tutorial assets, not personal dossier storage. GET/HEAD support video ranges, MIME headers and immutable caching. Removing a media reference or cancelling an exercise edit does not erase uploaded files or older exercise versions.
- `JAHIZ_MEDIA_DIR` selects storage; local default is `var/media/` (ignored by Git/build context). Compose adds `exercise_media:/app/media` without altering the database volume. Back up media alongside the database. Never use `down -v` for verification.
- Nginx's upload route allows 101 MiB requests and streams to the API; the API enforces the stricter file-specific limits. Other API proxy settings remain unchanged.
- Dependencies added for requested uploads: python-multipart 0.0.34 and Pillow 13.0.0. Install current `backend/requirements.txt` or rebuild the API image. No migration is needed for this feature.

## Verification

Backend media tests cover authorization, raster/GIF and video formats, MIME/content mismatch, range reads, traversal, limits, malformed multipart cleanup and storage reuse/failure. The isolated browser case covers upload/disabled save, live preview, YouTube embed URL, image failure recovery, compact layouts, save/version history and persisted asset bytes after restart. Embed transport is mocked in the automated test; availability of a particular real YouTube video is not claimed. Captures: `.impeccable/review/exercise-editor/`.

Current result: 61 backend tests, 14 browser tests and production build passed. A real browser-recorded WebM also uploaded and decoded successfully at 160×100. Uploaded PNG bytes survived an API restart. Compose config validation passed; live Nginx/Compose verification was not run.

Layout follow-up: name/category/purpose share a desktop row; execution/safety instructions share another. Media cards use a responsive thumbnail grid. Caption/link/settings fields are hidden with their controls and values retained. This presentation change was not tested, at the user’s request.

Media order is numbered in the editor and follows reordering immediately. The exercise directory starts with a first-media thumbnail column (images/GIF/slides, native video or YouTube poster), with empty/unavailable fallbacks. This display-only follow-up was not tested at the user’s request.

Exercise library simplification: removed its page heading/subtitle and visible version column/history action; grouped search with archive filtering and refresh with creation. Preview/edit remain visible; duplicate/archive and authorized professional approval use a native popover. First-media thumbnails remain. Backend version snapshots are unchanged. No tests were run for this follow-up, as requested.
