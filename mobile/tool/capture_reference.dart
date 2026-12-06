// flutter test tool/capture_reference.dart
// Real Flutter widgets, synthetic reference fixtures. Never used as live data.
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:jahiz_mobile/main.dart';

void main() {
  for (final viewport in ['phone', 'narrow']) {
    testWidgets('reference flow $viewport', (tester) async {
      // Explicit flutter_test entry point outside test/.
      // ignore: invalid_use_of_visible_for_testing_member
      SharedPreferences.setMockInitialValues({});
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
          .setMockMethodCallHandler(
            const MethodChannel('flutter_tts'),
            (_) async => 1,
          );
      tester.view.physicalSize = viewport == 'phone'
          ? const Size(390, 820)
          : const Size(320, 900);
      tester.view.devicePixelRatio = 1;
      if (viewport == 'narrow') {
        tester.platformDispatcher.textScaleFactorTestValue = 1.3;
      }
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      await tester.runAsync(() async {
        await (FontLoader(
          'Cairo',
        )..addFont(rootBundle.load('assets/fonts/CairoVariable.ttf'))).load();
        await (FontLoader('Tajawal')
              ..addFont(rootBundle.load('assets/fonts/Tajawal-Bold.ttf'))
              ..addFont(rootBundle.load('assets/fonts/Tajawal-ExtraBold.ttf')))
            .load();
        final sdk = Platform.environment['FLUTTER_ROOT'] ?? 'D:/flutter';
        await ui.loadFontFromList(
          await File(
            '$sdk/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
          ).readAsBytes(),
          fontFamily: 'MaterialIcons',
        );
        await Directory('../docs/mobile-reference').create(recursive: true);
      });
      await tester.pumpWidget(const JahizApp());
      await tester.pumpAndSettle();
      final app = tester.widget<MaterialApp>(find.byType(MaterialApp));
      await tester.runAsync(() async {
        final context = tester.element(find.byType(Scaffold));
        await precacheImage(
          const AssetImage('assets/images/exercise-reference.webp'),
          context,
        );
        await precacheImage(
          const AssetImage('assets/brand/jahiz-green.png'),
          context,
        );
      });
      for (final screen in [
        'consent',
        'profile',
        'home',
        'session',
        'effort',
        'progress',
        'checkin',
        'alert',
      ]) {
        await tester.pumpWidget(const SizedBox.shrink());
        final key = GlobalKey();
        await tester.pumpWidget(
          RepaintBoundary(
            key: key,
            child: MaterialApp(
              theme: app.theme,
              locale: app.locale,
              supportedLocales: app.supportedLocales,
              localizationsDelegates: app.localizationsDelegates,
              debugShowCheckedModeBanner: false,
              home: const PilgrimHome(),
            ),
          ),
        );
        await tester.pumpAndSettle();
        final dynamic state = tester.state(find.byType(PilgrimHome));
        state.update(() {
          state.profile = <String, dynamic>{
            'name': 'محمد بنعلي',
            'age': 65,
            'city': 'الرباط',
            'consent': true,
            'programme_day': 6,
            'suspended': screen == 'alert',
            'safety': {'nrs_stop': 4},
            'cohort': {
              'weeks': 2,
              'supervisors': [
                {'name': 'الأستاذ يوسف'},
              ],
            },
            'sessions': [
              {
                'id': 6,
                'status': 'planned',
                'scheduled_at': '2026-11-18T08:00:00Z',
                'target_seconds': 30,
                'exercise': {'name_ar': 'القيام والجلوس من الكرسي'},
              },
            ],
            'reports': [
              for (int i = 1; i <= 5; i++)
                {'session_id': i, 'rpe': 4, 'pain': 0},
            ],
            'assessments': [
              {
                'phase': 'T0',
                'results': {
                  'walk_m': 280,
                  'goal_m': 420,
                  'chair_reps': 8,
                  'standing_seconds': 9,
                  'grip_kg': 18,
                  'tug_seconds': 18,
                },
              },
              {
                'phase': 'T1',
                'results': {
                  'walk_m': 360,
                  'chair_reps': 13,
                  'standing_seconds': 18,
                  'grip_kg': 23,
                  'tug_seconds': 14,
                },
              },
            ],
          };
          state.screen = screen;
          state.consentChecked = true;
          state.assessmentIndex = 3;
          state.notificationDelivered = screen == 'alert';
          state.seconds = 30;
          state.currentSession = {
            'id': 6,
            'target_seconds': 30,
            'instructions': 'اجلس على حافة الكرسي. قم ببطء، ثم اجلس. كرر ببطء.',
            'exercise': {'name_ar': 'القيام والجلوس من الكرسي'},
          };
        });
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull, reason: '$screen $viewport');
        if (screen == 'effort') {
          expect(find.text('الجهد'), findsOneWidget);
          expect(find.text('الألم'), findsOneWidget);
        }
        if (screen == 'session') {
          expect(find.text('أنهيت التمرين').hitTestable(), findsOneWidget);
          expect(find.text('توقف').hitTestable(), findsOneWidget);
        }
        if (screen == 'checkin' && viewport == 'phone') {
          expect(find.text('أحتاج مساعدة').hitTestable(), findsOneWidget);
        }
        void repaint(RenderObject object) {
          object.visitChildren(repaint);
          object.markNeedsPaint();
        }

        repaint(key.currentContext!.findRenderObject()!);
        await tester.pump();
        await tester.runAsync(() async {
          final image =
              await (key.currentContext!.findRenderObject()!
                      as RenderRepaintBoundary)
                  .toImage(pixelRatio: 1);
          final data = await image.toByteData(format: ui.ImageByteFormat.png);
          await File(
            '../docs/mobile-reference/$screen-$viewport.png',
          ).writeAsBytes(data!.buffer.asUint8List());
          image.dispose();
        });
        if (viewport == 'narrow') {
          final scroll = tester
              .state<ScrollableState>(find.byType(Scrollable).first)
              .position;
          for (
            double offset = 0;
            offset < scroll.maxScrollExtent;
            offset += 300
          ) {
            scroll.jumpTo(offset);
            await tester.pump();
            expect(
              tester.takeException(),
              isNull,
              reason: '$screen $viewport at $offset',
            );
          }
        }
      }
      await tester.pumpWidget(const SizedBox.shrink());
    });
  }
}
