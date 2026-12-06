# Public page refresh

Superseded visually by the user-provided reference update in [landing-reference.md](landing-reference.md). Download infrastructure, screenshot generation and font tooling below remain applicable.

The Arabic RTL homepage now uses a photograph-led emerald hero, real Flutter screens inside phone frames, a user-controlled screen gallery, a preparation journey and an Android download section. Staff sign-in remains available from the navigation and footer.

Motion uses GSAP with scoped React cleanup for the short hero entrance. CSS supplies a subtle phone and supervision-note movement; the visitor can pause it. `prefers-reduced-motion` disables animation. Images use local WebP files, explicit dimensions and lazy loading outside the hero.

Responsive photograph sources and appropriately sized app captures reduce mobile image transfer. Cairo and Manrope are losslessly encoded as WOFF2, preserving the original TTF files and licences. The Arabic entry page preloads Cairo only. Font regeneration: `python tools/compress_web_fonts.py` after installing `fonttools` and `brotli` in the local tooling environment.

## Screens and photographs

- `web/public/landing/app-home.png`, `app-registration.png`, `app-checkin.png`: generated from the real Flutter widgets using synthetic sample data. To refresh: `cd mobile` then `flutter test tool/capture_landing.dart`. The helper loads Cairo and Material Icons; button font fallback is restored for the test renderer, which otherwise uses Ahem squares. It does not change production app styling.
- `haram.webp`: https://unsplash.com/photos/jiNH5J37Pmg
- `makkah.webp`: Haidan, https://unsplash.com/photos/KbtfseYfgaE

The photographs show the location associated with the product, not clients or team members. Credits appear in the footer.

## Android download

Both download calls to action point to `/api/downloads/android`. FastAPI serves a fixed server-controlled APK path, supports byte ranges and supplies an attachment filename. There is no user-controlled file path. Local default: `mobile/build/app/outputs/flutter-apk/app-debug.apk`. Override using `JAHIZ_APK_PATH`.

Docker Compose mounts that APK directory read-only at `/app/downloads`. A rebuilt Android artifact in that directory becomes downloadable without bundling 170 MB into the frontend JavaScript build. A missing file returns a clear 404.

## Verification

39 backend tests pass, including public download, byte ranges and missing-file behavior. Playwright checks all page images, screen switching, download bytes, pause control, reduced motion, mobile navigation and horizontal overflow at 1440, 1024, 768 and 390 px. Screenshots are under `.impeccable/review/landing-final-*.png`. The Flutter screenshot generator passes. The web production build passes.

The Docker site at `http://localhost:8080` was rebuilt and the browser test passed against that deployed local version. The final skill performance run reports 0 failures and 8 warnings (host load, desktop transfer size, JavaScript size and font weight). Both widths report zero layout shift, zero broken requests and no oversized images. Mobile image transfer is approximately 388 KiB; the loaded Cairo font is approximately 173 KiB. Timing figures are a local CPU run, not a field measurement.
