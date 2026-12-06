import 'enrollment.dart';
import 'reference_ui.dart';
import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

part 'reference_screens.dart';

void main() => runApp(const JahizApp());

class JahizApp extends StatelessWidget {
  const JahizApp({super.key});
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'جاهز',
    debugShowCheckedModeBanner: false,
    locale: const Locale('ar'),
    supportedLocales: const [Locale('ar'), Locale('fr')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: referenceTheme(),
    home: const PilgrimHome(),
  );
}

class ApiFailure implements Exception {
  final String message;
  final int? status;
  ApiFailure(this.message, [this.status]);
  @override
  String toString() => message;
}

class JahizApi {
  static const base = String.fromEnvironment(
    'API_URL',
    defaultValue: 'http://192.168.137.1:8000/api',
  );
  String? token;
  Future<dynamic> call(String path, {Map<String, dynamic>? body}) async {
    http.Response response;
    try {
      final headers = {
        'Content-Type': 'application/json',
        if (token != null) 'Authorization': 'Bearer $token',
      };
      final uri = Uri.parse('$base$path');
      response =
          await (body == null
                  ? http.get(uri, headers: headers)
                  : http.post(uri, headers: headers, body: jsonEncode(body)))
              .timeout(const Duration(seconds: 15));
    } catch (_) {
      throw ApiFailure('الاتصال مقطوع. عاود المحاولة ملي يرجع الإنترنت.');
    }
    final data = jsonDecode(utf8.decode(response.bodyBytes));
    if (response.statusCode >= 400) {
      throw ApiFailure(
        response.statusCode == 401
            ? 'عاود الدخول، الاتصال ديالك سالا.'
            : data['detail'] is String
            ? data['detail']
            : 'راجع المعلومات مع المرافق.',
        response.statusCode,
      );
    }
    return data;
  }
}

class PilgrimHome extends StatefulWidget {
  const PilgrimHome({super.key});
  @override
  State<PilgrimHome> createState() => _PilgrimHomeState();
}

class _PilgrimHomeState extends State<PilgrimHome> {
  final api = JahizApi(), tts = FlutterTts();
  final email = TextEditingController(), password = TextEditingController();
  SharedPreferences? prefs;
  Map<String, dynamic>? profile, currentSession;
  int pilgrimId = 1;
  bool realLogin = true;
  String screen = 'welcome', error = '', message = '';
  final contentScroll = ScrollController();
  bool busy = false,
      companion = false,
      offline = false,
      paused = false,
      localStopped = false;
  int rpe = 4, pain = 0, seconds = 0;
  Timer? timer;
  bool consentChecked = false, darija = false, showIntensity = false;
  bool notificationDelivered = false, explanationPlaying = false;
  int assessmentIndex = 0;
  Map<String, num> measurements = {};
  void update(VoidCallback action) => setState(action);

  @override
  void initState() {
    super.initState();
    init();
  }

  Future<void> init() async {
    prefs = await SharedPreferences.getInstance();
    if (mounted) {
      setState(
        () => localStopped =
            prefs?.getBool('jahiz.$pilgrimId.localStopped') ?? false,
      );
    }
    try {
      await tts.setLanguage('ar-MA');
      await tts.setSpeechRate(.36);
    } catch (_) {
      /* Text and companion mode remain available. */
    }
  }

  @override
  void dispose() {
    timer?.cancel();
    contentScroll.dispose();
    tts.stop();
    email.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> speak(String text) async {
    try {
      await tts.stop();
      await tts.speak(text);
    } catch (_) {
      if (mounted) {
        setState(() => error = 'الصوت ما خدامش. المرافق يقدر يعاونك.');
      }
    }
  }

  void go(String value, {String? audio}) {
    setState(() {
      screen = value;
      error = '';
    });
    if (contentScroll.hasClients) contentScroll.jumpTo(0);
    if (audio != null) {
      speak(audio);
    }
  }

  Future<void> run(Future<void> Function() task) async {
    if (busy) return;
    setState(() => busy = true);
    try {
      await task();
    } catch (e) {
      if (mounted) {
        setState(() => error = e.toString());
      }
    } finally {
      if (mounted) {
        setState(() => busy = false);
      }
    }
  }

  Future<void> refresh() async {
    try {
      final data = Map<String, dynamic>.from(
        await api.call('/mobile/$pilgrimId'),
      );
      await prefs?.setString('jahiz.$pilgrimId.profile', jsonEncode(data));
      if (mounted) {
        setState(() {
          profile = data;
          localStopped =
              (prefs?.getBool('jahiz.$pilgrimId.localStopped') ?? false) ||
              data['suspended'] == true;
          offline = false;
        });
      }
    } catch (e) {
      if (e is ApiFailure && e.status != null) {
        rethrow;
      }
      final cached = prefs?.getString('jahiz.$pilgrimId.profile');
      if (cached == null) rethrow;
      if (mounted) {
        setState(() {
          profile = Map<String, dynamic>.from(jsonDecode(cached));
          offline = true;
        });
      }
    }
  }

  Future<void> login() async {
    final result = await api.call(
      realLogin ? '/enrollment/login' : '/demo/mobile-login',
      body: {'email': email.text.trim(), 'password': password.text},
    );
    pilgrimId = result['pilgrim_id'];
    api.token = result['access_token'];
    await refresh();
    if (profile!['consent'] != true && consentChecked) {
      await api.call('/mobile/$pilgrimId/consent', body: {});
      await refresh();
    }
    go(
      profile!['consent'] == true
          ? ((prefs?.getBool('jahiz.$pilgrimId.assessmentSeen') ?? false)
                ? 'home'
                : 'profile')
          : 'consent',
      audio: 'مرحبا بيك فجاهز. هادي تجربة بمعلومات وهمية.',
    );
  }

  Future<void> consent() async {
    await api.call('/mobile/$pilgrimId/consent', body: {});
    await refresh();
    go('profile', audio: 'تسجلات الموافقة ديالك.');
  }

  void start() {
    if (profile?['suspended'] == true || localStopped) {
      go('alert', audio: 'توقف على التمرين وتاصل بالمؤطر.');
      return;
    }
    final planned = (profile?['sessions'] as List? ?? [])
        .where((s) => s['status'] == 'planned')
        .toList();
    if (planned.isEmpty) {
      go('waiting');
      return;
    }
    if (offline) {
      setState(
        () => error = 'خاص الاتصال باش نتأكدو من حالة البرنامج قبل الحصة.',
      );
      return;
    }
    planned.sort(
      (a, b) => DateTime.parse(
        a['scheduled_at'],
      ).compareTo(DateTime.parse(b['scheduled_at'])),
    );
    if (DateTime.parse(
      planned.first['scheduled_at'],
    ).toLocal().isAfter(DateTime.now())) {
      go('week');
      return;
    }
    currentSession = Map<String, dynamic>.from(planned.first);
    seconds = 0;
    paused = false;
    go(
      'session',
      audio: 'هادي محاكاة فقط. ما تبدا تمرين حقيقي بلا موافقة المختص.',
    );
    timer?.cancel();
    timer = Timer.periodic(const Duration(seconds: 1), (_) {
      if (mounted && !paused && screen == 'session') {
        setState(() => seconds++);
      }
    });
  }

  Future<void> finishReport() async {
    final sid = currentSession!['id'],
        body = {
          'rpe': rpe,
          'pain': pain,
          'elapsed_seconds': seconds,
          'danger_signs': <String>[],
        };
    await prefs?.setString(
      'jahiz.$pilgrimId.pending',
      jsonEncode({'sid': sid, 'body': body}),
    );
    if (pain >= (profile?['safety']?['nrs_stop'] ?? 4)) {
      localStopped = true;
      await prefs?.setBool('jahiz.$pilgrimId.localStopped', true);
      timer?.cancel();
    }
    try {
      final result = await api.call(
        '/mobile/$pilgrimId/sessions/$sid/report',
        body: body,
      );
      await prefs?.remove('jahiz.$pilgrimId.pending');
      notificationDelivered = true;
      localStopped = result['suspended'] == true;
      await refresh();
      await SystemSound.play(SystemSoundType.click);
      go(
        localStopped ? 'alert' : 'done',
        audio: localStopped
            ? 'توقف على التمرين. المؤطر توصل بالتنبيه.'
            : 'برافو عليك. الحصة تسجلات.',
      );
    } catch (e) {
      if (e is ApiFailure && e.status != null) {
        await prefs?.remove('jahiz.$pilgrimId.pending');
        rethrow;
      }
      go('pending', audio: 'التصريح محفوظ فالتليفون. المؤطر ما توصلش به باقي.');
    }
  }

  Future<void> retryPending() async {
    final pendingDanger = prefs?.getString('jahiz.$pilgrimId.danger');
    if (pendingDanger != null) {
      await api.call(
        '/mobile/$pilgrimId/danger',
        body: Map<String, dynamic>.from(jsonDecode(pendingDanger)),
      );
      await prefs?.remove('jahiz.$pilgrimId.danger');
      notificationDelivered = true;
      await refresh();
      go('alert', audio: 'المؤطر توصل بالتنبيه.');
      return;
    }
    final raw = prefs?.getString('jahiz.$pilgrimId.pending');
    if (raw == null) {
      go('home');
      return;
    }
    final pending = jsonDecode(raw);
    try {
      final result = await api.call(
        '/mobile/$pilgrimId/sessions/${pending['sid']}/report',
        body: Map<String, dynamic>.from(pending['body']),
      );
      localStopped = result['suspended'] == true;
    } on ApiFailure catch (e) {
      if (e.status != 409) rethrow;
      await refresh();
      final found = (profile?['reports'] as List? ?? []).where(
        (r) =>
            r['session_id'] == pending['sid'] &&
            r['pain'] == pending['body']['pain'] &&
            r['rpe'] == pending['body']['rpe'],
      );
      if (found.isEmpty) rethrow;
      localStopped = profile?['suspended'] == true;
    }
    await prefs?.remove('jahiz.$pilgrimId.pending');
    await refresh();
    go(localStopped ? 'alert' : 'done', audio: 'تسيفط التصريح ديالك.');
  }

  Future<void> dangerSignal(String sign) async {
    timer?.cancel();
    localStopped = true;
    notificationDelivered = false;
    await prefs?.setBool('jahiz.$pilgrimId.localStopped', true);
    final body = {
      'signs': [sign],
    };
    await prefs?.setString('jahiz.$pilgrimId.danger', jsonEncode(body));
    go(
      'alert',
      audio: 'توقف دابا. طلب المساعدة من شي واحد حداك وتاصل بالمؤطر.',
    );
    await api.call('/mobile/$pilgrimId/danger', body: body);
    await prefs?.remove('jahiz.$pilgrimId.danger');
    await refresh();
    setState(() {
      notificationDelivered = true;
      message = 'المؤطر توصل بالتنبيه.';
    });
  }

  Future<void> checkin(String state) async {
    await api.call('/mobile/$pilgrimId/checkin', body: {'state': state});
    setState(
      () => message = state == 'help'
          ? 'تسيفط طلب المساعدة للمؤطر.'
          : 'تسجلات الحالة ديالك.',
    );
    await SystemSound.play(SystemSoundType.click);
    await speak(message);
    if (state == 'help') {
      go('contact');
    }
  }

  @override
  Widget build(BuildContext context) => referenceBuild(context);
}
