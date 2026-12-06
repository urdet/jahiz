import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:jahiz_mobile/main.dart';

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(
          const MethodChannel('flutter_tts'),
          (_) async => 1,
        );
  });

  testWidgets('welcome requires consent before login, in RTL', (tester) async {
    await tester.pumpWidget(const JahizApp());
    await tester.pumpAndSettle();
    expect(
      Directionality.of(tester.element(find.byType(Scaffold))),
      TextDirection.rtl,
    );
    await tester.tap(find.text('ابدأ رحلتي'));
    await tester.pump();
    expect(find.text('وافق على المشاركة باش تبدا.'), findsOneWidget);
    final checkbox = find.byType(CheckboxListTile);
    await tester.ensureVisible(checkbox);
    await tester.tap(checkbox);
    await tester.pump();
    await tester.tap(find.text('ابدأ رحلتي'));
    await tester.pumpAndSettle();
    expect(find.text('نسجل الدخول'), findsOneWidget);
    expect(find.text('البريد الإلكتروني'), findsOneWidget);
  });

  testWidgets('effort and pain are selected on one screen', (tester) async {
    tester.view.physicalSize = const Size(390, 820);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.resetPhysicalSize);
    addTearDown(tester.view.resetDevicePixelRatio);
    await tester.pumpWidget(const JahizApp());
    final dynamic state = tester.state(find.byType(PilgrimHome));
    state.update(() => state.screen = 'effort');
    await tester.pumpAndSettle();
    expect(find.text('الجهد'), findsOneWidget);
    expect(find.text('الألم'), findsOneWidget);
    final painChoice = find.byWidgetPredicate(
      (widget) =>
          widget is Semantics && widget.properties.label == 'الألم 8 من عشرة',
    );
    await tester.ensureVisible(painChoice);
    await tester.tap(painChoice);
    await tester.pump();
    expect(state.pain, 8);
    expect(state.rpe, 4);
    expect(find.text('تأكيد').hitTestable(), findsOneWidget);
  });

  testWidgets('returning to programme never clears a local safety stop', (
    tester,
  ) async {
    await tester.pumpWidget(const JahizApp());
    final dynamic state = tester.state(find.byType(PilgrimHome));
    state.update(() {
      state.localStopped = true;
      state.profile = <String, dynamic>{
        'suspended': false,
        'sessions': [],
        'reports': [],
      };
      state.screen = 'home';
    });
    state.start();
    await tester.pumpAndSettle();
    expect(find.text('توقف الآن'), findsOneWidget);
    await tester.tap(find.text('العودة إلى البرنامج'));
    await tester.pumpAndSettle();
    expect(state.localStopped, isTrue);
    state.start();
    await tester.pumpAndSettle();
    expect(find.text('توقف الآن'), findsOneWidget);
  });
}
