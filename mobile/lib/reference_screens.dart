import 'dart:async';
import 'package:flutter/material.dart';
import 'data/mobile_client.dart';
import 'enrollment.dart';
import 'features/pilgrim/workspace.dart';
import 'features/session/runner.dart';
import 'reference_ui.dart' show KaabaMark;

const demoBuild = bool.fromEnvironment('JAHIZ_DEMO_BUILD');

enum EntryPage { welcome, login, register, consent, ready }

class AccountShell extends StatefulWidget {
  final MobileClient client;
  const AccountShell({super.key, required this.client});
  @override
  State<AccountShell> createState() => _AccountShellState();
}

class _AccountShellState extends State<AccountShell>
    with WidgetsBindingObserver {
  MobileClient get client => widget.client;
  EntryPage page = EntryPage.welcome;
  final email = TextEditingController(), password = TextEditingController();
  bool busy = false,
      showPassword = false,
      consent = false,
      syncing = false,
      foreground = true;
  String error = '';
  Timer? poll;
  int identityEpoch = 0;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    client.addListener(changed);
    unawaited(initialize());
    poll = Timer.periodic(
      const Duration(seconds: 30),
      (_) => unawaited(sync()),
    );
  }

  Future<void> initialize() async {
    try {
      await client.initialize();
      if (!mounted) return;
      if (client.authenticated) {
        final cached = await client.load('overview');
        if (!mounted) return;
        go(cached?['consent'] == true ? EntryPage.ready : EntryPage.consent);
        unawaited(sync());
      } else {
        setState(() {});
      }
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    }
  }

  String words(String arabic, String darija) => client.darija ? darija : arabic;

  void changed() {
    if (!mounted) return;
    if (!client.authenticated &&
        (page == EntryPage.ready || page == EntryPage.consent)) {
      identityEpoch++;
      Navigator.of(context).popUntil((route) => route.isFirst);
      password.clear();
      email.clear();
      setState(() {
        page = EntryPage.login;
        error = words(
          'سجّل الدخول لفتح ملفك.',
          'دخل للحساب باش تحلّ الملف ديالك.',
        );
        consent = false;
      });
    }
  }

  Future<void> sync() async {
    if (!mounted ||
        !foreground ||
        syncing ||
        (page != EntryPage.ready && page != EntryPage.consent) ||
        !client.authenticated) {
      return;
    }
    syncing = true;
    try {
      final account = client.pid;
      final overview = await client.get('/platform/mobile/$account/overview');
      if (!mounted || !client.authenticated || client.pid != account) return;
      if (overview['consent'] != true) {
        if (page == EntryPage.ready) {
          await client.stopSpeech();
          if (!mounted || !client.authenticated || client.pid != account)
            return;
          Navigator.of(context).popUntil((route) => route.isFirst);
          consent = false;
          go(EntryPage.consent);
        }
        return;
      }
      if (page == EntryPage.consent) go(EntryPage.ready);
      await client.retry();
    } catch (_) {
      /* Each feature displays freshness, errors and pending status. */
    } finally {
      syncing = false;
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    foreground = state == AppLifecycleState.resumed;
    if (foreground) {
      unawaited(sync());
    } else {
      unawaited(client.stopSpeech());
    }
  }

  @override
  void dispose() {
    poll?.cancel();
    WidgetsBinding.instance.removeObserver(this);
    client.removeListener(changed);
    email.dispose();
    password.dispose();
    super.dispose();
  }

  void go(EntryPage next) {
    unawaited(client.stopSpeech());
    setState(() {
      page = next;
      error = '';
    });
  }

  Future<void> establish(String path, Map<String, dynamic> body) async {
    await client.authenticate(path, body);
    try {
      final overview = await client.get(
        '/platform/mobile/${client.pid}/overview',
      );
      if (!mounted) return;
      email.clear();
      password.clear();
      go(overview['consent'] == true ? EntryPage.ready : EntryPage.consent);
      if (page == EntryPage.ready) unawaited(sync());
    } catch (_) {
      client.signOut();
      rethrow;
    }
  }

  Future<void> perform(Future<void> Function() action) async {
    if (busy) return;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      await action();
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> speak(String words) async {
    try {
      await client.speak(words);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    }
  }

  Future<void> open(Widget child) async {
    await client.stopSpeech();
    if (!mounted || !client.authenticated) return;
    await Navigator.of(
      context,
    ).push<void>(MaterialPageRoute(builder: (_) => child));
    await client.stopSpeech();
    unawaited(sync());
  }

  @override
  Widget build(BuildContext context) {
    if (page == EntryPage.ready && client.authenticated) {
      return PilgrimWorkspace(
        key: ValueKey('${client.pid}.$identityEpoch'),
        client: client,
        openSession: (s) => open(SessionRunner(client: client, session: s)),
        openSafety: () => open(SafetyScreen(client: client)),
        signOut: client.signOut,
      );
    }
    final title = switch (page) {
      EntryPage.welcome => 'جاهز',
      EntryPage.login => words('الدخول إلى حسابي', 'دخول للحساب ديالي'),
      EntryPage.register => words('إنشاء حساب', 'دير حساب جديد'),
      EntryPage.consent => words('الموافقة على المتابعة', 'وافق باش تكمّل'),
      _ => 'جاهز',
    };
    return PopScope(
      canPop: page == EntryPage.welcome,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && !busy) {
          if (client.authenticated) client.signOut();
          go(EntryPage.welcome);
        }
      },
      child: Scaffold(
        appBar: AppBar(
          title: Semantics(header: true, child: Text(title)),
          leading: page == EntryPage.welcome
              ? null
              : BackButton(
                  onPressed: busy
                      ? null
                      : () {
                          if (client.authenticated) client.signOut();
                          go(EntryPage.welcome);
                        },
                ),
          automaticallyImplyLeading: false,
        ),
        body: SafeArea(
          child: ListView(
            padding: const EdgeInsets.all(24),
            children: [
              if (page == EntryPage.welcome) ...[
                const Center(
                  child: SizedBox(width: 80, height: 80, child: KaabaMark()),
                ),
                const SizedBox(height: 24),
                Semantics(
                  header: true,
                  child: Text(
                    client.darija
                        ? 'وجد راسك للحج مع المشرف ديالك'
                        : 'استعد للحج مع فريق المتابعة',
                    style: Theme.of(context).textTheme.titleLarge,
                  ),
                ),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: () => go(EntryPage.login),
                  child: Text(words('دخول إلى حسابي', 'دخول للحساب ديالي')),
                ),
                const SizedBox(height: 12),
                OutlinedButton(
                  onPressed: () => go(EntryPage.register),
                  child: Text(words('إنشاء حساب', 'دير حساب جديد')),
                ),
                const SizedBox(height: 12),
                TextButton.icon(
                  onPressed: () => speak(
                    client.darija
                        ? 'دخل للحساب ديالك أو دير حساب جديد.'
                        : 'ادخل إلى حسابك أو أنشئ حسابًا جديدًا.',
                  ),
                  icon: const Icon(Icons.volume_up_outlined),
                  label: const Text('استمع'),
                ),
                Wrap(
                  spacing: 8,
                  children: [
                    for (final choice in [false, true])
                      ChoiceChip(
                        label: Text(choice ? 'الدارجة' : 'العربية'),
                        selected: choice == client.darija,
                        onSelected: (_) async {
                          await client.setDarija(choice);
                          if (mounted) setState(() {});
                        },
                      ),
                  ],
                ),
              ],
              if (page == EntryPage.login) ...[
                if (demoBuild) const Text('دخول تجريبي · بيانات وهمية'),
                AutofillGroup(
                  child: Column(
                    children: [
                      TextField(
                        controller: email,
                        textDirection: TextDirection.ltr,
                        keyboardType: TextInputType.emailAddress,
                        autofillHints: const [AutofillHints.username],
                        decoration: const InputDecoration(
                          labelText: 'البريد الإلكتروني',
                        ),
                      ),
                      const SizedBox(height: 16),
                      TextField(
                        controller: password,
                        textDirection: TextDirection.ltr,
                        obscureText: !showPassword,
                        autofillHints: const [AutofillHints.password],
                        decoration: InputDecoration(
                          labelText: 'كلمة السر',
                          suffixIcon: IconButton(
                            tooltip: showPassword
                                ? words('إخفاء كلمة السر', 'خبّي كلمة السر')
                                : words('إظهار كلمة السر', 'بيّن كلمة السر'),
                            onPressed: () =>
                                setState(() => showPassword = !showPassword),
                            icon: Icon(
                              showPassword
                                  ? Icons.visibility_off
                                  : Icons.visibility,
                            ),
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 20),
                FilledButton(
                  onPressed: busy
                      ? null
                      : () => perform(
                          () => establish(
                            demoBuild
                                ? '/demo/mobile-login'
                                : '/enrollment/login',
                            {
                              'email': email.text.trim(),
                              'password': password.text,
                            },
                          ),
                        ),
                  child: Text(words('دخول', 'دخل')),
                ),
              ],
              if (page == EntryPage.register)
                EnrollmentForm(
                  darija: client.darija,
                  speak: speak,
                  onCancel: () => go(EntryPage.welcome),
                  onSubmit: (body) => establish('/enrollment/register', body),
                ),
              if (page == EntryPage.consent) ...[
                const Text(
                  'يحفظ جاهز معلوماتك الصحية والبدنية ويشاركها مع فريق الإشراف والإدارة لمتابعة برنامجك. يمكنك طلب حذفها.',
                ),
                CheckboxListTile(
                  title: const Text(
                    'أوافق على حفظ معلوماتي ومشاركتها للمتابعة',
                  ),
                  value: consent,
                  onChanged: (v) => setState(() => consent = v == true),
                ),
                FilledButton(
                  onPressed: !consent || busy
                      ? null
                      : () => perform(() async {
                          await client.write(
                            '/mobile/${client.pid}/consent',
                            {},
                          );
                          final response = await client.get(
                            '/platform/mobile/${client.pid}/overview',
                          );
                          if (response['consent'] == true && mounted) {
                            go(EntryPage.ready);
                          }
                        }),
                  child: Text(words('تأكيد الموافقة', 'أكّد الموافقة')),
                ),
              ],
              if (busy) const LinearProgressIndicator(),
              if (error.isNotEmpty)
                Semantics(
                  liveRegion: true,
                  child: Text(
                    error,
                    style: TextStyle(
                      color: Theme.of(context).colorScheme.error,
                    ),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
