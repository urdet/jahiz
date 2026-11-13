import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

const brandGold = Color(0xffd7b76f),
    ink = Color(0xff111210),
    paper = Color(0xff111210),
    danger = Color(0xffbb424a);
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
    theme: ThemeData(
      useMaterial3: true,
      fontFamily: 'Cairo',
      brightness: Brightness.dark,
      colorScheme:
          ColorScheme.fromSeed(
            seedColor: brandGold,
            brightness: Brightness.dark,
          ).copyWith(
            primary: brandGold,
            onPrimary: ink,
            surface: paper,
            onSurface: const Color(0xfff4efe4),
            error: const Color(0xffffb4b9),
          ),
      scaffoldBackgroundColor: paper,
      textTheme: const TextTheme(
        bodyMedium: TextStyle(fontSize: 24, height: 1.6),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: brandGold,
          foregroundColor: ink,
          minimumSize: const Size(double.infinity, 72),
          textStyle: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(16),
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: brandGold,
          minimumSize: const Size(double.infinity, 64),
          textStyle: const TextStyle(fontSize: 22),
        ),
      ),
    ),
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
  final email = TextEditingController(text: 'encadrant@jahiz.example'),
      password = TextEditingController(text: 'Jahiz-Demo-2026!');
  SharedPreferences? prefs;
  Map<String, dynamic>? profile, currentSession;
  String screen = 'login', error = '', message = '';
  bool busy = false,
      companion = false,
      offline = false,
      paused = false,
      localStopped = false;
  int rpe = 4, pain = 0, seconds = 0;
  Timer? timer;
  @override
  void initState() {
    super.initState();
    init();
  }

  Future<void> init() async {
    prefs = await SharedPreferences.getInstance();
    if (mounted) {
      setState(
        () => localStopped = prefs?.getBool('jahiz.localStopped') ?? false,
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
      final data = Map<String, dynamic>.from(await api.call('/mobile/1'));
      await prefs?.setString('jahiz.profile', jsonEncode(data));
      if (mounted) {
        setState(() {
          profile = data;
          offline = false;
        });
      }
    } catch (e) {
      if (e is ApiFailure && e.status != null) {
        rethrow;
      }
      final cached = prefs?.getString('jahiz.profile');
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
      '/demo/mobile-login',
      body: {'email': email.text.trim(), 'password': password.text},
    );
    api.token = result['access_token'];
    await refresh();
    go(
      profile!['consent'] == true ? 'home' : 'consent',
      audio: 'مرحبا بيك فجاهز. هادي تجربة بمعلومات وهمية.',
    );
  }

  Future<void> consent() async {
    await api.call('/mobile/1/consent', body: {});
    await refresh();
    go('home', audio: 'تسجلات الموافقة ديالك.');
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
      go('done');
      return;
    }
    if (offline) {
      setState(
        () => error = 'خاص الاتصال باش نتأكدو من حالة البرنامج قبل الحصة.',
      );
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
      'jahiz.pending',
      jsonEncode({'sid': sid, 'body': body}),
    );
    if (pain >= (profile?['safety']?['nrs_stop'] ?? 4)) {
      localStopped = true;
      await prefs?.setBool('jahiz.localStopped', true);
      timer?.cancel();
    }
    try {
      final result = await api.call(
        '/mobile/1/sessions/$sid/report',
        body: body,
      );
      await prefs?.remove('jahiz.pending');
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
        await prefs?.remove('jahiz.pending');
        rethrow;
      }
      go('pending', audio: 'التصريح محفوظ فالتليفون. المؤطر ما توصلش به باقي.');
    }
  }

  Future<void> retryPending() async {
    final pendingDanger = prefs?.getString('jahiz.danger');
    if (pendingDanger != null) {
      await api.call(
        '/mobile/1/danger',
        body: Map<String, dynamic>.from(jsonDecode(pendingDanger)),
      );
      await prefs?.remove('jahiz.danger');
      await refresh();
      go('alert', audio: 'المؤطر توصل بالتنبيه.');
      return;
    }
    final raw = prefs?.getString('jahiz.pending');
    if (raw == null) {
      go('home');
      return;
    }
    final pending = jsonDecode(raw);
    try {
      final result = await api.call(
        '/mobile/1/sessions/${pending['sid']}/report',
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
    await prefs?.remove('jahiz.pending');
    await refresh();
    go(localStopped ? 'alert' : 'done', audio: 'تسيفط التصريح ديالك.');
  }

  Future<void> dangerSignal(String sign) async {
    timer?.cancel();
    localStopped = true;
    await prefs?.setBool('jahiz.localStopped', true);
    final body = {
      'signs': [sign],
    };
    await prefs?.setString('jahiz.danger', jsonEncode(body));
    go(
      'alert',
      audio: 'توقف دابا. طلب المساعدة من شي واحد حداك وتاصل بالمؤطر.',
    );
    await api.call('/mobile/1/danger', body: body);
    await prefs?.remove('jahiz.danger');
    await refresh();
    setState(() => message = 'المؤطر توصل بالتنبيه.');
  }

  Future<void> checkin(String state) async {
    await api.call('/mobile/1/checkin', body: {'state': state});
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

  Widget audio(String text) => OutlinedButton.icon(
    onPressed: () => speak(text),
    icon: const Icon(Icons.volume_up_rounded, size: 30),
    label: const Text('سمع الشرح'),
  );
  Widget primary(
    String label,
    IconData icon,
    VoidCallback tap, {
    Color? color,
  }) => Padding(
    padding: const EdgeInsets.only(top: 18),
    child: FilledButton.icon(
      style: color == null
          ? null
          : FilledButton.styleFrom(
              backgroundColor: color,
              foregroundColor: Colors.white,
            ),
      onPressed: busy ? null : tap,
      icon: Icon(icon, size: 32),
      label: Text(label),
    ),
  );
  Widget secondary(String label, IconData icon, VoidCallback tap) => Padding(
    padding: const EdgeInsets.only(top: 14),
    child: OutlinedButton.icon(
      onPressed: busy ? null : tap,
      icon: Icon(icon, size: 29),
      label: Text(label),
    ),
  );
  Widget title(String text, IconData icon, {Color color = brandGold}) => Column(
    children: [
      Icon(icon, size: 90, color: color),
      const SizedBox(height: 20),
      Text(
        text,
        textAlign: TextAlign.center,
        style: TextStyle(
          fontSize: 32,
          fontWeight: FontWeight.bold,
          color: color,
        ),
      ),
      const SizedBox(height: 18),
    ],
  );
  Widget score(String label, int value, ValueChanged<int> change) => Column(
    children: [
      Text(
        label,
        style: const TextStyle(fontSize: 28, fontWeight: FontWeight.bold),
      ),
      const SizedBox(height: 14),
      Icon(
        value < 4
            ? Icons.sentiment_satisfied_alt
            : value < 7
            ? Icons.sentiment_neutral
            : Icons.sentiment_dissatisfied,
        size: 80,
        color: value < 4
            ? brandGold
            : value < 7
            ? const Color(0xffe4c98b)
            : danger,
      ),
      const SizedBox(height: 10),
      Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          IconButton.filledTonal(
            tooltip: 'نقص $label',
            onPressed: value > 0 ? () => change(value - 1) : null,
            icon: const Icon(Icons.remove),
            iconSize: 36,
            style: IconButton.styleFrom(minimumSize: const Size(64, 64)),
          ),
          Flexible(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Semantics(
                liveRegion: true,
                label: '$label $value من عشرة',
                child: Text(
                  '$value / 10',
                  textDirection: TextDirection.ltr,
                  style: const TextStyle(
                    fontSize: 36,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
            ),
          ),
          IconButton.filledTonal(
            tooltip: 'زيد $label',
            onPressed: value < 10 ? () => change(value + 1) : null,
            icon: const Icon(Icons.add),
            iconSize: 36,
            style: IconButton.styleFrom(minimumSize: const Size(64, 64)),
          ),
        ],
      ),
      const SizedBox(height: 18),
      audio('$label $value من عشرة. زائد كيزيد وناقص كينقص.'),
    ],
  );
  @override
  Widget build(BuildContext context) {
    final pending =
        prefs?.getString('jahiz.pending') != null ||
        prefs?.getString('jahiz.danger') != null;
    return Scaffold(
      appBar: AppBar(
        backgroundColor: paper,
        centerTitle: true,
        title: const Text(
          'جاهز',
          style: TextStyle(
            color: brandGold,
            fontSize: 30,
            fontWeight: FontWeight.bold,
          ),
        ),
        leading: !['login', 'home', 'session', 'alert'].contains(screen)
            ? IconButton(
                tooltip: 'رجع للرئيسية',
                onPressed: () => go('home'),
                icon: const Icon(Icons.home_rounded, size: 32),
                style: IconButton.styleFrom(minimumSize: const Size(56, 56)),
              )
            : null,
        actions: [
          IconButton(
            tooltip: 'المرافق',
            onPressed: () => setState(() => companion = !companion),
            icon: Icon(
              companion ? Icons.supervisor_account : Icons.person_outline,
              size: 30,
            ),
            style: IconButton.styleFrom(minimumSize: const Size(56, 56)),
          ),
        ],
      ),
      body: SafeArea(
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 540),
            child: ListView(
              padding: const EdgeInsets.all(24),
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: const Color(0xff30291b),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: const Text(
                    'تجربة فقط · معلومات وهمية',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 18, color: Color(0xffeed49a)),
                  ),
                ),
                if (companion)
                  const Padding(
                    padding: EdgeInsets.symmetric(vertical: 12),
                    child: Text(
                      'وضع المرافق: عاون الحاج يسمع ويختار. القرار ديالو.',
                      style: TextStyle(fontSize: 20),
                    ),
                  ),
                if (offline)
                  const Text(
                    'ما كاينش اتصال · آخر معلومات محفوظة',
                    style: TextStyle(color: danger, fontSize: 20),
                  ),
                if (busy)
                  const Padding(
                    padding: EdgeInsets.all(20),
                    child: LinearProgressIndicator(
                      semanticsLabel: 'كنسجلو المعلومات',
                    ),
                  ),
                if (error.isNotEmpty)
                  Container(
                    margin: const EdgeInsets.only(top: 16),
                    padding: const EdgeInsets.all(16),
                    color: const Color(0xfffbe8e3),
                    child: Semantics(
                      liveRegion: true,
                      child: Column(
                        children: [
                          Text(
                            error,
                            style: const TextStyle(fontSize: 20, color: danger),
                          ),
                          TextButton(
                            onPressed: () => speak(error),
                            child: const Text(
                              'سمع المشكل',
                              style: TextStyle(fontSize: 22),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                const SizedBox(height: 26),
                if (screen == 'login') ...[
                  title('مرحبا بيك فجاهز', Icons.diversity_1_rounded),
                  const Text(
                    'هاد التطبيق كيساعد المؤطر يتبع التحضير ديالك. هادي تجربة، ماشي برنامج طبي.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 24),
                  audio(
                    'مرحبا بيك فجاهز. هادي تجربة بمعلومات وهمية. المرافق يقدر يعاونك تدخل.',
                  ),
                  const SizedBox(height: 24),
                  TextField(
                    controller: email,
                    keyboardType: TextInputType.emailAddress,
                    textDirection: TextDirection.ltr,
                    decoration: const InputDecoration(
                      labelText: 'حساب التجربة',
                      border: OutlineInputBorder(),
                    ),
                  ),
                  const SizedBox(height: 16),
                  TextField(
                    controller: password,
                    obscureText: true,
                    textDirection: TextDirection.ltr,
                    decoration: const InputDecoration(
                      labelText: 'كلمة السر',
                      border: OutlineInputBorder(),
                    ),
                  ),
                  primary('ندخل للتجربة', Icons.login, () => run(login)),
                ] else if (screen == 'consent') ...[
                  title('واش موافق؟', Icons.verified_user_outlined),
                  const Text(
                    'غادي نسجلو الحصة، الجهد والألم. غير المؤطر ديالك والإدارة يقدرو يشوفو المعلومات. تقدر توقف المشاركة وتطلب حذف المعلومات من المؤطر.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 22),
                  audio(
                    'غادي نسجلو الجهد والألم باش المؤطر يتبعك. إلا كنت موافق ضغط على موافق. تقدر تخرج إلا ما بغيتيش.',
                  ),
                  primary(
                    'موافق، نبدا',
                    Icons.check_circle_outline,
                    () => run(consent),
                  ),
                  secondary('ما موافقش، نخرج', Icons.close, () => go('login')),
                ] else if (screen == 'home') ...[
                  title('مرحبا الحاج أحمد', Icons.waving_hand_outlined),
                  if (message.isNotEmpty)
                    Semantics(
                      liveRegion: true,
                      child: Text(message, textAlign: TextAlign.center),
                    ),
                  if (pending)
                    primary(
                      'نرسل التصريح المحفوظ',
                      Icons.sync,
                      () => run(retryPending),
                    )
                  else
                    primary(
                      profile?['suspended'] == true || localStopped
                          ? 'نشوف التنبيه'
                          : 'نشوف الحصة ديالي',
                      profile?['suspended'] == true
                          ? Icons.warning_amber
                          : Icons.directions_walk,
                      () => run(() async {
                        await refresh();
                        start();
                      }),
                    ),
                  secondary(
                    'كيف داير اليوم؟',
                    Icons.sentiment_satisfied_alt,
                    () => go(
                      'checkin',
                      audio: 'كيف داير اليوم؟ بخير، عيان، ولا محتاج المساعدة؟',
                    ),
                  ),
                  secondary(
                    'البرنامج ديالي',
                    Icons.calendar_month,
                    () => go('week'),
                  ),
                  secondary(
                    'التقدم ديالي',
                    Icons.check_circle_outline,
                    () => go('progress'),
                  ),
                  secondary(
                    'الحصص اللي دازت',
                    Icons.history,
                    () => go('history'),
                  ),
                  secondary(
                    'معلوماتي والتقييم',
                    Icons.person_outline,
                    () => go('profile'),
                  ),
                ] else if (screen == 'session') ...[
                  title(
                    currentSession?['exercise']?['name_ar'] ?? 'الحصة ديالي',
                    Icons.directions_walk,
                  ),
                  const Text(
                    'محاكاة بلا تمرين حقيقي. المدة والتعليمات خاص يحددهم المختص.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 18),
                  audio(
                    'هادي محاكاة فقط. المدة والتعليمات خاص يحددهم المختص. إلا حسيتي بشي مشكل، توقف وطلب المساعدة.',
                  ),
                  const SizedBox(height: 22),
                  Semantics(
                    label: 'الوقت اللي داز',
                    child: Text(
                      '${(seconds ~/ 60).toString().padLeft(2, '0')}:${(seconds % 60).toString().padLeft(2, '0')}',
                      textDirection: TextDirection.ltr,
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        fontSize: 58,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                  primary('ساليت المحاكاة', Icons.check_circle, () {
                    timer?.cancel();
                    go(
                      'effort',
                      audio: 'شحال كان الجهد؟ اختار من صفر حتى عشرة.',
                    );
                  }),
                  secondary(
                    paused ? 'نكمل' : 'نرتاح',
                    paused ? Icons.play_arrow : Icons.pause,
                    () => setState(() => paused = !paused),
                  ),
                  secondary('حسيت بشي مشكل', Icons.warning_amber, () {
                    timer?.cancel();
                    go('danger', audio: 'توقف دابا. شنو حسيتي؟');
                  }),
                ] else if (screen == 'effort') ...[
                  score('شحال عييتي؟', rpe, (v) {
                    setState(() => rpe = v);
                    speak('$v من عشرة');
                  }),
                  primary(
                    'نكمل',
                    Icons.arrow_back,
                    () => go(
                      'pain',
                      audio: 'شحال الوجع؟ صفر ما كاينش وجع. عشرة أقصى وجع.',
                    ),
                  ),
                ] else if (screen == 'pain') ...[
                  score('شحال الوجع؟', pain, (v) {
                    setState(() => pain = v);
                    speak('$v من عشرة');
                  }),
                  primary(
                    'نسجل الحالة ديالي',
                    Icons.check,
                    () => run(finishReport),
                  ),
                  secondary(
                    'عندي علامة خطر',
                    Icons.warning_amber,
                    () => go('danger'),
                  ),
                ] else if (screen == 'danger') ...[
                  title('توقف دابا', Icons.front_hand_outlined, color: danger),
                  const Text(
                    'طلب المساعدة من شي واحد حداك. اختار شنو حسيتي باش نخبرو المؤطر.',
                    textAlign: TextAlign.center,
                  ),
                  ...[
                    ('chest_pain', 'وجع ولا ضغط فالصدر'),
                    ('dizziness', 'دوخة'),
                    ('fainting', 'إغماء'),
                    ('unusual_breathlessness', 'ضيق نفس ماشي عادي'),
                    ('acute_joint_pain', 'وجع حاد فالمفصل'),
                  ].map(
                    (v) => primary(
                      v.$2,
                      Icons.warning_amber,
                      () => run(() => dangerSignal(v.$1)),
                      color: danger,
                    ),
                  ),
                ] else if (screen == 'alert') ...[
                  title(
                    'توقف على التمرين',
                    Icons.front_hand_rounded,
                    color: danger,
                  ),
                  const Text(
                    'ما تكملش التمرين. طلب المساعدة من شي واحد حداك وتاصل بالمؤطر أو المهني المرجعي.',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 20),
                  audio(
                    'توقف على التمرين. ما تكملش. طلب المساعدة من شي واحد حداك وتاصل بالمؤطر.',
                  ),
                  if (message.isNotEmpty)
                    Text(message, textAlign: TextAlign.center),
                  primary(
                    'نطلب المؤطر',
                    Icons.support_agent,
                    () => run(() => checkin('help')),
                    color: danger,
                  ),
                  secondary('للرئيسية', Icons.home, () => go('home')),
                ] else if (screen == 'checkin') ...[
                  title('كيف داير اليوم؟', Icons.self_improvement),
                  audio('كيف داير اليوم؟ بخير، عيان، ولا محتاج المساعدة؟'),
                  primary(
                    'بخير',
                    Icons.sentiment_satisfied_alt,
                    () => run(() => checkin('well')),
                  ),
                  secondary(
                    'عيان',
                    Icons.sentiment_neutral,
                    () => run(() => checkin('tired')),
                  ),
                  secondary(
                    'محتاج المساعدة',
                    Icons.support_agent,
                    () => run(() => checkin('help')),
                  ),
                  if (message.isNotEmpty)
                    Semantics(
                      liveRegion: true,
                      child: Padding(
                        padding: const EdgeInsets.only(top: 20),
                        child: Text(message),
                      ),
                    ),
                ] else if (screen == 'contact') ...[
                  title('طلب المساعدة تسجل', Icons.support_agent),
                  const Text(
                    'طلب من المرافق يتاصل بالمؤطر. رقم الهاتف ما متوفرش فهاد التجربة. التطبيق ما كيضمنش استجابة فورية.',
                    textAlign: TextAlign.center,
                  ),
                  audio(
                    'طلب من المرافق يتاصل بالمؤطر. ما تسناش التطبيق إلا كانت حالة مستعجلة.',
                  ),
                  primary('فهمت', Icons.home, () => go('home')),
                ] else if (screen == 'pending') ...[
                  title('التصريح باقي ما تسيفطش', Icons.cloud_off),
                  const Text(
                    'تحفظ فهاد الجهاز. المؤطر ما توصلش به باقي. إلا كان الوجع أو علامة خطر، توقف وطلب المساعدة.',
                    textAlign: TextAlign.center,
                  ),
                  primary('نعاود نرسل', Icons.sync, () => run(retryPending)),
                  secondary(
                    'نطلب المساعدة',
                    Icons.support_agent,
                    () => go('contact'),
                  ),
                ] else if (screen == 'done') ...[
                  title('برافو عليك!', Icons.check_circle_outline),
                  const Text(
                    'تسجلات الحصة ديالك.',
                    textAlign: TextAlign.center,
                  ),
                  audio('برافو عليك. تسجلات الحصة ديالك.'),
                  primary('نرجع للرئيسية', Icons.home, () => go('home')),
                ] else if (screen == 'week') ...[
                  title('البرنامج ديالي', Icons.calendar_month),
                  const Text(
                    'هاد البرنامج للتجربة فقط. ما فيه حتى مدة تمرين مصادق عليها.',
                    textAlign: TextAlign.center,
                  ),
                  ...(profile?['sessions'] as List? ?? [])
                      .where((s) => s['status'] == 'planned')
                      .map(
                        (s) => ListTile(
                          minTileHeight: 80,
                          leading: const Icon(Icons.directions_walk, size: 40),
                          title: Text(
                            s['exercise']['name_ar'],
                            style: const TextStyle(fontSize: 24),
                          ),
                          subtitle: const Text(
                            'محاكاة بلا تمرين حقيقي',
                            style: TextStyle(fontSize: 19),
                          ),
                        ),
                      ),
                  primary(
                    'نشوف الحصة',
                    Icons.directions_walk,
                    () => run(() async {
                      await refresh();
                      start();
                    }),
                  ),
                ] else if (screen == 'progress') ...[
                  title('كل خطوة مهمة', Icons.emoji_events_outlined),
                  Text(
                    '${(profile?['reports'] as List? ?? []).length} حصص مسجلة',
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      fontSize: 34,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 20),
                  const Text(
                    'المؤطر كيتبع التقدم ديالك. هاد الرقم ماشي تقييم طبي.',
                    textAlign: TextAlign.center,
                  ),
                  audio(
                    'الحصص اللي سجلتي كيساعدو المؤطر يتبعك. هاد الرقم ماشي تقييم طبي.',
                  ),
                ] else if (screen == 'history') ...[
                  title('الحصص اللي دازت', Icons.history),
                  ...(profile?['reports'] as List? ?? []).reversed.map(
                    (r) => Padding(
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      child: Row(
                        children: [
                          const Icon(
                            Icons.check_circle_outline,
                            size: 38,
                            color: brandGold,
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: Text(
                              'الحصة ${r['session_id']}\nالجهد ${r['rpe']} · الوجع ${r['pain']}',
                              style: const TextStyle(fontSize: 23),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ] else if (screen == 'profile') ...[
                  title('معلوماتي', Icons.person_outline),
                  Text(
                    '${profile?['name']}\n${profile?['age']} سنة · ${profile?['city']}',
                    textAlign: TextAlign.center,
                  ),
                  const SizedBox(height: 20),
                  ...(profile?['assessments'] as List? ?? []).map(
                    (a) => Padding(
                      padding: const EdgeInsets.symmetric(vertical: 12),
                      child: Text(
                        '${a['phase']} · اختبار المشي\n${a['results']['walk_m']} متر',
                        textAlign: TextAlign.center,
                      ),
                    ),
                  ),
                  audio(
                    'هاد المعلومات سجلها المؤطر. إلا بغيتي تبدلها تاصل به.',
                  ),
                ],
                const SizedBox(height: 28),
                const Text(
                  'القرار عند المختص · ما كاين حتى تشخيص آلي',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontSize: 16, color: Color(0xffbbb4a5)),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
