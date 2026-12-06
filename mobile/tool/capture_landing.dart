// flutter test tool/capture_landing.dart
// Captures real widgets with synthetic sample data for the public website.
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:jahiz_mobile/main.dart';

void main() {
  testWidgets('capture website screenshots', (tester) async {
    // This script is an explicit flutter-test entry point, outside test/.
    // ignore: invalid_use_of_visible_for_testing_member
    SharedPreferences.setMockInitialValues({});
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
          const MethodChannel('flutter_tts'),
          (call) async => 1,
        );
    tester.view.physicalSize = const Size(390, 844);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.runAsync(() async {
      final loader = FontLoader('Cairo')
        ..addFont(rootBundle.load('assets/fonts/CairoVariable.ttf'));
      await loader.load();
      final sdk = Platform.environment['FLUTTER_ROOT'] ?? 'D:/flutter';
      final icons = await File(
        '$sdk/bin/cache/artifacts/material_fonts/MaterialIcons-Regular.otf',
      ).readAsBytes();
      await ui.loadFontFromList(icons, fontFamily: 'MaterialIcons');
    });
    await tester.pumpWidget(const JahizApp());
    await tester.pumpAndSettle();
    final actual = tester.widget<MaterialApp>(find.byType(MaterialApp));
    final theme = actual.theme!;
    // Restore Cairo where the test runner would substitute its square Ahem font.
    final captureTheme = theme.copyWith(
      filledButtonTheme: FilledButtonThemeData(
        style: theme.filledButtonTheme.style!.copyWith(
          textStyle: WidgetStatePropertyAll(
            theme.filledButtonTheme.style!.textStyle!
                .resolve({})!
                .copyWith(fontFamily: 'Cairo'),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: theme.outlinedButtonTheme.style!.copyWith(
          textStyle: WidgetStatePropertyAll(
            theme.outlinedButtonTheme.style!.textStyle!
                .resolve({})!
                .copyWith(fontFamily: 'Cairo'),
          ),
        ),
      ),
    );
    for (final screen in ['home', 'checkin', 'registration']) {
      await tester.pumpWidget(const SizedBox.shrink());
      final key = GlobalKey();
      await tester.pumpWidget(
        RepaintBoundary(
          key: key,
          child: MaterialApp(
            theme: captureTheme,
            locale: actual.locale,
            supportedLocales: actual.supportedLocales,
            localizationsDelegates: actual.localizationsDelegates,
            debugShowCheckedModeBanner: false,
            home: const PilgrimHome(),
          ),
        ),
      );
      await tester.pumpAndSettle();
      final dynamic state = tester.state(find.byType(PilgrimHome));
      state.setState(() {
        state.profile = <String, dynamic>{
          'name': 'أحمد الفاسي',
          'age': 65,
          'city': 'الرباط',
          'consent': true,
          'suspended': false,
          'sessions': [],
          'reports': [],
          'assessments': [],
        };
        state.screen = screen == 'registration' ? 'register' : screen;
      });
      await tester.pumpAndSettle();
      void repaint(RenderObject node) {
        node.visitChildren(repaint);
        node.markNeedsPaint();
      }

      repaint(key.currentContext!.findRenderObject()!);
      await tester.pump();
      await tester.runAsync(() async {
        final boundary =
            key.currentContext!.findRenderObject()! as RenderRepaintBoundary;
        final image = await boundary.toImage(pixelRatio: 1);
        final data = await image.toByteData(format: ui.ImageByteFormat.png);
        await File(
          '../web/public/landing/app-$screen.png',
        ).writeAsBytes(data!.buffer.asUint8List());
        image.dispose();
      });
    }
    await tester.pumpWidget(const SizedBox.shrink());
  });
}
