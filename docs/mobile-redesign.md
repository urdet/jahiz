# JAHIZ mobile redesign

The user rejected the previous mobile redesign for repetition and inconsistency and instructed the app to match the supplied eight-screen board. That board is the current visual authority: `C:/Users/elant/.codex/attachments/7561fa6d-eda0-4ffd-b26b-769076fd5c23/image-1.png`. The active implementation is `mobile/lib/reference_ui.dart` and `reference_screens.dart`, integrated by `main.dart`; `brand.dart` no longer drives the UI. The web workspace remains unchanged. See `docs/mobile-reference-request.md` for the source contract.

Dark green #12332F, gold #C58B2B, cream #F7F0E3 and safety red #B42318 follow the board. Tajawal ExtraBold serves display and bold labels, Cairo serves 17–20sp body copy, and principal headings vary from 30–40sp by screen. Gold primary footer actions have a minimum height of 60dp. White rounded cards, two-square Islamic patterns clipped to headers, welcome arch/Kaaba geometry and a red stop hero replace the prior photo-led treatment, 24sp body rule and repeated large app bars. Arabic RTL, audio, simple guidance, accompaniment and human supervision remain required.

## Flow mapping

1. Welcome and consent: reference arch and Kaaba geometry, consent and audio.
2. Initial assessment: reference grip, walking, standing, chair-rise and timed-mobility fields. `POST /mobile/{pid}/assessment-draft` saves only an intake draft with `PENDING_REVIEW`; it never creates an authorized clinical `Assessment`.
3. Programme: reference `DayOrbit`, 14 days by default, with actual cohort weeks used when supplied, plus actual planned and recorded session information.
4. Session: transparent flat exercise illustration, instructions, elapsed timer, completion, pause/continue and problem reporting.
5. Effort and pain: one combined face-scale screen with separate 0–10 values and report submission.
6. Progress: read-only actual baseline/follow-up measurements and explicit missing-data states. Any percentage is labelled as progress toward a recorded walking goal, never clinical readiness.
7. During Hajj: reference composition and three check-in choices with existing requests.
8. Safety alert: dominant red stop hero, audio, supervisor-help request and suspended-state rules.

Bottom navigation links programme, session, progress and Hajj. `RefPage` uses a safe scrollable column, 20dp horizontal gutters and maximum width of 540dp, with supplied footer actions/navigation below the scrolling content. Registration, waiting, history, offline, pending-send and contact states remain available.

## Assets

- `mobile/assets/brand/jahiz-white.png`: retained user-supplied white-background launcher artwork.
- `mobile/assets/images/exercise-reference.webp`: transparent flat exercise illustration for the replacement reference UI.
- Welcome arch, Kaaba and clipped two-square header pattern: reference geometry drawn by the Flutter components.

Older bundled logos, photographs and `exercise.webp` do not define the active reference system.

## Verification

Current reference captures belong in `docs/mobile-reference/*-phone.png` at 390×820, with narrow checks at 320×900 and 1.3 text scale. All captures are Flutter widget renders. The responsive fixes preserve the full name, move the orbit summary below the ring at large text sizes, stack full-width language controls and display the complete stop word. The final visual review accepts the scoped implementation and responsive fixes; no further polish is requested. The phone is currently not detected by `adb`, so native Android installation, capture and device verification remain pending. The final USB debug APK has been built and its endpoint, fonts, logos and illustration verified. Hardware verification remains pending.

Clinical thresholds, consent submission, offline report persistence and supervision decisions remain governed by the existing workflow. The new draft endpoint cannot authorize clinical measurements. Reference example measurements and clinical-readiness percentages are not copied into production data.
