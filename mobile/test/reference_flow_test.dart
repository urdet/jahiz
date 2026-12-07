import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:jahiz_mobile/main.dart';
import 'package:jahiz_mobile/data/mobile_client.dart';
import 'package:jahiz_mobile/features/pilgrim/workspace.dart';
import 'package:jahiz_mobile/features/welcome.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  setUp(() => SharedPreferences.setMockInitialValues({}));
  testWidgets(
    'Arabic welcome exposes distinct sign-in and registration actions',
    (tester) async {
      SharedPreferences.setMockInitialValues({welcomeAcceptanceKey: true});
      await tester.pumpWidget(JahizApp(client: MobileClient(memoryOnly: true)));
      await tester.pumpAndSettle();
      expect(
        Directionality.of(tester.element(find.byType(Scaffold))),
        TextDirection.rtl,
      );
      await tester.tap(find.text('دخول إلى حسابي'));
      await tester.pumpAndSettle();
      expect(find.text('البريد الإلكتروني'), findsOneWidget);
      expect(find.byType(CheckboxListTile), findsNothing);
      await tester.tap(find.byType(BackButton));
      await tester.pumpAndSettle();
      await tester.tap(find.text('إنشاء حساب'));
      await tester.pumpAndSettle();
      expect(find.byType(Scaffold), findsOneWidget);
      await tester.pumpWidget(const SizedBox.shrink());
    },
  );
  testWidgets('first run saves demo acceptance and skips welcome on relaunch', (
    tester,
  ) async {
    await tester.pumpWidget(JahizApp(client: MobileClient(memoryOnly: true)));
    await tester.pumpAndSettle();
    expect(find.text('استعدّ للحج مع جاهز'), findsOneWidget);
    expect(find.text('دخول إلى حسابي'), findsNothing);
    await advanceWelcome(tester);
    final finish = find.widgetWithText(FilledButton, 'أوافق وأبدأ');
    expect(tester.widget<FilledButton>(finish).onPressed, isNull);
    final agreement = find.byType(CheckboxListTile);
    await tester.ensureVisible(agreement);
    await tester.tap(agreement);
    await tester.pumpAndSettle();
    expect(tester.widget<FilledButton>(finish).onPressed, isNotNull);
    await tester.ensureVisible(finish);
    await tester.tap(finish);
    await tester.pumpAndSettle();
    final preferences = await SharedPreferences.getInstance();
    expect(preferences.getBool(welcomeAcceptanceKey), isTrue);
    expect(find.text('دخول إلى حسابي'), findsOneWidget);
    await tester.pumpWidget(const SizedBox.shrink());
    await tester.pumpWidget(JahizApp(client: MobileClient(memoryOnly: true)));
    await tester.pumpAndSettle();
    expect(find.byType(WelcomeScreens), findsNothing);
    expect(find.text('دخول إلى حسابي'), findsOneWidget);
  });

  testWidgets(
    'account replay returns to the account without saving acceptance',
    (tester) async {
      await tester.pumpWidget(
        MaterialApp(
          home: AccountPage(
            client: MobileClient(memoryOnly: true),
            overview: const {'name': 'حاج تجريبي'},
            signOut: () async {},
          ),
        ),
      );
      final replay = find.text('إعادة عرض شاشات الترحيب');
      await tester.ensureVisible(replay);
      await tester.tap(replay);
      await tester.pumpAndSettle();
      await advanceWelcome(tester);
      final agreement = find.byType(CheckboxListTile);
      await tester.ensureVisible(agreement);
      await tester.tap(agreement);
      await tester.pumpAndSettle();
      final finish = find.text('إنهاء العرض');
      await tester.ensureVisible(finish);
      await tester.tap(finish);
      await tester.pumpAndSettle();
      expect(replay, findsOneWidget);
      expect(
        (await SharedPreferences.getInstance()).containsKey(
          welcomeAcceptanceKey,
        ),
        isFalse,
      );
    },
  );
  test(
    'offline report survives sign-out and replays only for its account using the same key',
    () async {
      int pid = 12;
      bool interrupted = true;
      final keys = <String?>[];
      final client = MobileClient(
        memoryOnly: true,
        base: 'https://test.invalid/api',
        transport: MockClient((r) async {
          if (r.url.path.endsWith('/login'))
            return http.Response(
              jsonEncode({'pilgrim_id': pid, 'access_token': 'token-$pid'}),
              200,
            );
          keys.add(r.headers['idempotency-key']);
          if (interrupted) throw http.ClientException('offline');
          expect(jsonDecode(r.body)['pain'], 0);
          return http.Response('{}', 200);
        }),
      );
      await client.authenticate('/enrollment/login', {});
      final result = await client.write('/mobile/12/sessions/9/report', {
        'pain': 0,
      }, queue: true);
      expect(result['queued'], true);
      client.signOut();
      pid = 13;
      await client.authenticate('/enrollment/login', {});
      expect(client.pendingCount, 0);
      client.signOut();
      pid = 12;
      await client.authenticate('/enrollment/login', {});
      expect(client.pendingCount, 1);
      interrupted = false;
      await client.retry();
      expect(client.pendingCount, 0);
      expect(keys.length, 2);
      expect(keys.first, isNotNull);
      expect(keys.last, keys.first);
    },
  );
  test('expired identity locks private data on a non-JSON error', () async {
    final client = MobileClient(
      memoryOnly: true,
      base: 'https://test.invalid/api',
      transport: MockClient(
        (r) async => r.url.path.endsWith('/login')
            ? http.Response('{"pilgrim_id":1,"access_token":"token"}', 200)
            : http.Response('expired', 401),
      ),
    );
    await client.authenticate('/enrollment/login', {});
    await client.save('private', 'value');
    await expectLater(
      client.get('/platform/mobile/1/overview'),
      throwsA(isA<ApiFailure>()),
    );
    expect(client.authenticated, false);
    expect(await client.load('private'), isNull);
  });
  test('late overview cannot repopulate another account', () async {
    final delayed = Completer<http.Response>();
    int pid = 1;
    final client = MobileClient(
      memoryOnly: true,
      base: 'https://test.invalid/api',
      transport: MockClient(
        (r) async => r.url.path.endsWith('/login')
            ? http.Response(
                jsonEncode({'pilgrim_id': pid, 'access_token': 'token'}),
                200,
              )
            : delayed.future,
      ),
    );
    await client.authenticate('/enrollment/login', {});
    final old = client.get('/platform/mobile/1/overview');
    client.signOut();
    pid = 2;
    await client.authenticate('/enrollment/login', {});
    delayed.complete(http.Response('{"name":"previous"}', 200));
    await expectLater(old, throwsA(isA<ApiFailure>()));
    expect(await client.load('overview'), isNull);
  });
}

Future<void> advanceWelcome(WidgetTester tester) async {
  final next = find.text('التالي');
  await tester.ensureVisible(next);
  await tester.tap(next);
  await tester.pumpAndSettle();
  expect(find.text('تابع برنامجك خطوة بخطوة'), findsOneWidget);
  await tester.ensureVisible(next);
  await tester.tap(next);
  await tester.pumpAndSettle();
  expect(find.text('شروط النسخة التجريبية'), findsOneWidget);
}
