// Run explicitly with flutter test tool/capture_reference.dart.
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:jahiz_mobile/main.dart';
import 'package:jahiz_mobile/data/mobile_client.dart';
import 'package:jahiz_mobile/features/welcome.dart';

void main() {
  testWidgets(
    'capture current public entry screens without touching published assets',
    (tester) async {
      final output = Directory('build/journey-captures');
      await tester.runAsync(() async {
        await output.create(recursive: true);
        await (FontLoader(
          'Cairo',
        )..addFont(rootBundle.load('assets/fonts/CairoVariable.ttf'))).load();
        await (FontLoader(
          'Tajawal',
        )..addFont(rootBundle.load('assets/fonts/Tajawal-Bold.ttf'))).load();
      });
      addTearDown(tester.view.resetPhysicalSize);
      addTearDown(tester.view.resetDevicePixelRatio);
      addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
      for (final width in [320, 390, 430]) {
        for (final scale in [1.0, 1.3, 2.0]) {
          SharedPreferences.setMockInitialValues({});
          tester.view.physicalSize = Size(width.toDouble(), 840);
          tester.view.devicePixelRatio = 1;
          tester.platformDispatcher.textScaleFactorTestValue = scale;
          final key = GlobalKey();
          await tester.pumpWidget(
            RepaintBoundary(
              key: key,
              child: JahizApp(client: MobileClient(memoryOnly: true)),
            ),
          );
          await tester.pumpAndSettle();
          final context = tester.element(find.byType(WelcomeScreens));
          for (final photo in ['welcome-haram.webp', 'welcome-makkah.webp']) {
            await tester.runAsync(
              () => precacheImage(AssetImage('assets/images/$photo'), context),
            );
          }
          await tester.pumpAndSettle();
          for (final screen in [
            'intro-purpose',
            'intro-plan',
            'intro-terms',
            'welcome',
            'login',
            'registration',
          ]) {
            if (screen == 'login' || screen == 'registration') {
              await tester.tap(
                find
                    .text(screen == 'login' ? 'دخول إلى حسابي' : 'إنشاء حساب')
                    .first,
              );
              await tester.pumpAndSettle();
            }
            expect(tester.takeException(), isNull);
            final boundary =
                key.currentContext!.findRenderObject()!
                    as RenderRepaintBoundary;
            await tester.runAsync(() async {
              final image = await boundary.toImage();
              final bytes = await image.toByteData(
                format: ui.ImageByteFormat.png,
              );
              await File(
                '${output.path}/$screen-$width-$scale.png',
              ).writeAsBytes(bytes!.buffer.asUint8List());
              image.dispose();
            });
            if (screen == 'intro-purpose' || screen == 'intro-plan') {
              final next = find.text('التالي');
              await tester.ensureVisible(next);
              await tester.tap(next);
              await tester.pumpAndSettle();
            } else if (screen == 'intro-terms') {
              final agreement = find.byType(CheckboxListTile);
              await tester.ensureVisible(agreement);
              await tester.tap(agreement);
              await tester.pumpAndSettle();
              final finish = find.text('أوافق وأبدأ');
              await tester.ensureVisible(finish);
              await tester.tap(finish);
              await tester.pumpAndSettle();
            } else if (screen == 'login' || screen == 'registration') {
              await tester.tap(find.byType(BackButton).first);
              await tester.pumpAndSettle();
            }
          }
          await tester.pumpWidget(const SizedBox.shrink());
        }
      }
    },
  );
}
