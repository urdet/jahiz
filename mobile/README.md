# جاهز — تطبيق الحاج

The Flutter client uses the authenticated pilgrim's current schedule, prescription snapshots and safety state. Its three destinations are اليوم, خطتي and رسائلي. Account registration uses the enrollment API. Professional assessment, approval and programme activation remain in the staff workspace.

## Development

From this directory run `flutter pub get`, `flutter analyze`, and `flutter test`. Launch against a selected synthetic environment with `flutter run --dart-define=API_URL=http://YOUR_DEV_HOST:8000/api`. The debug default is the historical local hotspot. Release builds require an explicit HTTPS API URL. Use a separate synthetic backend for demonstration. Android and Flutter web are supported. See the repository verification instructions before running a browser workflow.

## Welcome screens

The first launch with no local welcome record shows three Arabic screens and asks for agreement to the demo terms before opening the account flow. The completion record is versioned and stored in Android's no-backup app storage or in browser preferences. In an existing account, open **حسابي** → **إعادة عرض شاشات الترحيب** to test the flow. Replay returns to the account without writing acceptance. Enrollment and clinical consent continue through their existing API workflows. Public distribution requires approved terms and privacy text.

Photo sources for the locally bundled welcome images are [Masjid al-Haram](https://unsplash.com/photos/jiNH5J37Pmg) and [Makkah by Haidan](https://unsplash.com/photos/KbtfseYfgaE), reused from the Jahiz landing page.

## Local data and interrupted submissions

Android stores each environment/account's working state in an atomic AES-GCM encrypted file in the app's no-backup area. The key is held by Android Keystore. Committed sign-in state can restore an unexpired session. Signing out clears the active identity and keeps pending work for the same account. Unsent health records on the web exist only in page memory and are lost on reload or tab close. Local preferences hold language selection. Legacy pending records are imported only upon authenticated Android login against the original base URL.

A saved offline item is distinct from a platform receipt and from staff acknowledgement. Safety locks survive alert closure. Procedures, thresholds and programme prescriptions remain governed by the existing pending-validation rules. Real-world clinical and identity/privacy release gates are recorded in the product documentation.

## Visual checks

`flutter test tool/capture_reference.dart` captures current entry screens into the ignored `build/journey-captures` directory. Stored reference-board screenshots in `docs/mobile-reference` describe the previous UI.

A dedicated synthetic build can opt in to the seeded demonstration sign-in with --dart-define=JAHIZ_DEMO_BUILD=true. Point that build at an isolated API with DEMO_MODE=true and enter the provisioned credentials manually. The regular build uses pilgrim enrollment authentication.

## Android handoff

The offline debug build can be assembled from android/ with gradlew.bat :app:assembleDebug --offline once dependencies are cached. The APK is emitted under build/app/outputs/flutter-apk/. Apply backend migration 0006 and select the matching API environment before distribution. The app's main prompts support Darija, with Arabic retained on some secondary screens and in authored content. Android hardware, TalkBack and participant acceptance checks are separate from the compile check.
