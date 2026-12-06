# Reference implementation verification — 2026-11-18

The supplied eight-screen board is the visual authority. The previous photo-led mobile UI and bundled photographs have been removed from the active Flutter implementation.

| Requirement | Evidence |
| --- | --- |
| Welcome arch, consent and language choices | consent-phone.png; consent-narrow.png; consent behavior test |
| Five-step assessment and grip counter | profile-phone.png; profile-narrow.png; scoped draft endpoint test |
| Programme greeting and day orbit | home-phone.png; home-narrow.png |
| Illustrated exercise, timer, pause, completion and stop | session-phone.png; session-narrow.png; capture hit-target assertions |
| Combined effort and pain scales | effort-phone.png; effort-narrow.png; independent selection test |
| Four before/after progress metrics | progress-phone.png; progress-narrow.png |
| Three Hajj check-in choices | checkin-phone.png; checkin-narrow.png |
| Red safety alert and persistent stop | alert-phone.png; alert-narrow.png; persistent-stop behavior test |
| User logos and white launcher artwork | retained launcher resources; packaged logo hashes verified |
| Final APK endpoint, fonts, logos and illustration | check_mobile_apk.py --api-url http://127.0.0.1:8000/api passed |

Both all-eight capture passes succeeded: 390×820 and 320×900 at 1.3 text scale. The independent reviewer accepted the visual implementation after the responsive fixes. Captures use synthetic fixtures and are Flutter widget renders, not Android hardware screenshots.

Final checks: 3 Flutter behavior tests passed; flutter analyze reported no issues; 40 backend tests passed; git diff --check passed. The backend emitted one existing Starlette test-client deprecation warning. Android debug build succeeded.

Delivered APK: mobile/build/app/outputs/flutter-apk/app-debug.apk, 170081063 bytes. The package verifier compared the bundled fonts, both logos and exercise illustration with source hashes and confirmed the USB API endpoint. The old haram photograph is absent.

API URL: http://127.0.0.1:8000/api. Running requires the backend and adb reverse tcp:8000 tcp:8000.

ADB currently detects no phone. Installation and native hardware captures remain unverified; no device verification is claimed.

Runtime uses actual data in place of reference sample values. The exercise cover explicitly plays audio because no video was supplied. Configured stop thresholds, specialist-review requirements and goal-percentage wording retain existing application semantics. See ../mobile-reference-request.md for the mapping.
