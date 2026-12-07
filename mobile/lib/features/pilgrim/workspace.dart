import 'package:flutter/material.dart';
import '../../data/mobile_client.dart';
import '../../data/pending_submissions.dart';
import '../welcome.dart';
import 'forms.dart';
import 'inbox.dart';

typedef RowData = Map<String, dynamic>;
RowData asMap(dynamic value) =>
    value is Map ? Map<String, dynamic>.from(value) : {};
List<RowData> rows(dynamic value) =>
    value is List ? value.whereType<Map>().map(asMap).toList() : [];
bool same(dynamic a, dynamic b) =>
    a is Map &&
    b is Map &&
    a['id'] != null &&
    a['id'] == b['id'] &&
    a['source'] == b['source'];
String displayDate(BuildContext context, dynamic raw, {bool time = false}) {
  final text = raw?.toString() ?? '';
  if (text.length < 10) return '';
  final date = DateTime.tryParse(text.substring(0, 10));
  if (date == null) return '';
  final mat = MaterialLocalizations.of(context);
  final local = mat.formatMediumDate(date);
  if (!time || text.length < 16) return local;
  final hh = int.tryParse(text.substring(11, 13)),
      mm = int.tryParse(text.substring(14, 16));
  return hh == null || mm == null
      ? local
      : '$local · ${mat.formatTimeOfDay(TimeOfDay(hour: hh, minute: mm))}';
}

String stateLabel(RowData s) => s['missed'] == true
    ? 'فات الموعد'
    : switch (s['status']) {
        'completed' => 'مكتملة',
        'interrupted' || 'stopped' => 'توقفت',
        'paused' => 'توقف مؤقت',
        'resting' => 'استراحة',
        'missed' => 'فات الموعد',
        _ => 'مبرمجة',
      };
Widget title(BuildContext c, String text) => Semantics(
  header: true,
  child: Text(text, style: Theme.of(c).textTheme.titleLarge),
);
Widget panel(List<Widget> children) => Card(
  margin: const EdgeInsets.only(bottom: 12),
  child: Padding(
    padding: const EdgeInsets.all(16),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: children,
    ),
  ),
);
Widget action(
  String label,
  VoidCallback? tap, {
  bool primary = false,
  IconData? icon,
}) {
  final style = ButtonStyle(
    minimumSize: const WidgetStatePropertyAll(Size(0, 56)),
    padding: const WidgetStatePropertyAll(EdgeInsets.all(12)),
  );
  final child = Row(
    mainAxisAlignment: MainAxisAlignment.center,
    children: [
      if (icon != null) ...[Icon(icon), const SizedBox(width: 8)],
      Flexible(child: Text(label, textAlign: TextAlign.center)),
    ],
  );
  return Padding(
    padding: const EdgeInsets.symmetric(vertical: 4),
    child: primary
        ? FilledButton(style: style, onPressed: tap, child: child)
        : OutlinedButton(style: style, onPressed: tap, child: child),
  );
}

String assignment(RowData overview) {
  final a = asMap(overview['assignment']);
  return switch (a['status']) {
    'assigned' =>
      a['name'] == null
          ? 'يتابع فريق الإشراف ملفك'
          : 'المشرف المسؤول: ${a['name']}',
    'cohort' => 'يتابعك فريق المجموعة',
    'waiting' =>
      a['cohort_support'] == true
          ? 'يتابعك فريق المجموعة إلى حين تعيين مشرف مباشر.'
          : 'أنت في انتظار تعيين مشرف',
    _ => 'لم يُعيّن مشرف بعد',
  };
}

const legacyMetrics = {
  'chair_reps': 'القيام من الكرسي (مرة)',
  'walk_m': 'المشي (متر)',
  'standing_seconds': 'الوقوف (ثانية)',
  'grip_kg': 'قوة القبضة (كغ)',
  'tug_seconds': 'القيام والمشي والعودة (ثانية)',
};

class PilgrimWorkspace extends StatefulWidget {
  final MobileClient client;
  final Future<void> Function(RowData) openSession;
  final Future<void> Function() openSafety, signOut;
  const PilgrimWorkspace({
    super.key,
    required this.client,
    required this.openSession,
    required this.openSafety,
    required this.signOut,
  });
  @override
  State<PilgrimWorkspace> createState() => _Workspace();
}

class _Workspace extends State<PilgrimWorkspace> with WidgetsBindingObserver {
  MobileClient get client => widget.client;
  String get base => '/platform/mobile/${client.pid}';
  RowData overview = {}, progress = {}, checkpoint = {};
  List<RowData> sessions = [], questions = [];
  int tab = 0, epoch = 0;
  int? cycle;
  bool loading = true, stale = false;
  String error = '';
  final memory = PageStorageBucket();
  late bool wasSafetyLocked;
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    wasSafetyLocked = client.safetyLocked;
    client.addListener(updateSafety);
    refresh();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    client.removeListener(updateSafety);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) refresh();
  }

  void updateSafety() {
    if (mounted &&
        client.authenticated &&
        wasSafetyLocked != client.safetyLocked) {
      setState(() => wasSafetyLocked = client.safetyLocked);
    }
  }

  Future<void> refresh() async {
    final run = ++epoch;
    if (mounted)
      setState(() {
        loading = true;
        error = '';
      });
    try {
      final o = asMap(await client.get('$base/overview'));
      final loaded = await Future.wait([
        client.get('$base/sessions'),
        client.get('$base/questionnaires'),
        client.get(
          cycle == null ? '$base/progress' : '$base/progress?cycle=$cycle',
        ),
        client.load('activeSession'),
      ]);
      if (!mounted || run != epoch) return;
      setState(() {
        overview = o;
        sessions = rows(asMap(loaded[0])['items']);
        questions = rows(asMap(loaded[1])['items']);
        progress = asMap(loaded[2]);
        checkpoint = asMap(loaded[3]);
        stale = false;
      });
    } catch (e) {
      final cache = asMap(await client.load('overview'));
      if (!mounted || run != epoch) return;
      setState(() {
        if (overview.isEmpty) overview = cache;
        stale = true;
        error = 'تعذّر تحديث البيانات. تحقّق من الاتصال وأعد المحاولة.';
      });
    } finally {
      if (mounted && run == epoch) setState(() => loading = false);
    }
  }

  Future<void> page(Widget child) async {
    await client.stopSpeech();
    if (!mounted) return;
    await Navigator.of(context).push(MaterialPageRoute(builder: (_) => child));
    await client.stopSpeech();
    if (mounted) await refresh();
  }

  Future<void> open(RowData s) async {
    await widget.openSession(s);
    if (mounted) await refresh();
  }

  Future<void> safety() async {
    await widget.openSafety();
    if (mounted) await refresh();
  }

  Future<void> check(String state) async {
    final arabic = switch (state) {
      'help' => 'إرسال طلب مساعدة',
      'tired' => 'تسجيل أنني متعب',
      _ => 'تسجيل أنني بخير',
    };
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(arabic),
        content: Text(
          state == 'help'
              ? 'سيظهر الطلب لفريق المتابعة بعد إرساله. اطلب مساعدة شخص قريب إذا كان الأمر مستعجلاً.'
              : 'هل تريد إرسال حالتك إلى فريق المتابعة؟',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('رجوع'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('إرسال'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    try {
      final response = asMap(
        await client.write(
          '/mobile/${client.pid}/checkin',
          {'state': state},
          queue: true,
          safety: state == 'help',
        ),
      );
      if (!mounted) return;
      final msg = response['queued'] == true
          ? (client.durable
                ? 'محفوظ على هذا الهاتف وينتظر الإرسال'
                : 'ينتظر الإرسال في هذه الصفحة. أبقها مفتوحة')
          : (state == 'help'
                ? 'سُجّل الطلب لدى فريق المتابعة'
                : 'سُجّلت حالتك');
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
      await refresh();
    } catch (e) {
      if (mounted)
        ScaffoldMessenger.of(
          context,
        ).showSnackBar(SnackBar(content: Text(e.toString())));
    }
  }

  RowData? lookup(dynamic ref) {
    for (final s in sessions) {
      if (same(s['ref'], ref)) return s;
      for (final child in rows(s['partial_legacy'])) {
        if (same(child['ref'], ref)) return child;
      }
    }
    return null;
  }

  Widget sessionCard(RowData s) => panel([
    title(context, s['name']?.toString() ?? 'حصة'),
    Text(
      '${displayDate(context, s['scheduled_at'], time: true)} · ${stateLabel(s)}',
    ),
    if (rows(s['partial_legacy']).isEmpty)
      action('تفاصيل الحصة', () => open(s))
    else
      for (final child in rows(s['partial_legacy']))
        action('${child['name']} · ${stateLabel(child)}', () => open(child)),
  ]);
  List<Widget> today() {
    final todays = rows(
      overview['today'],
    ).map(lookup).whereType<RowData>().toList();
    final checkpointSession = lookup(checkpoint['ref']);
    final incomplete = todays.where(
      (s) => !['completed', 'interrupted', 'stopped'].contains(s['status']),
    );
    bool canExercise(RowData row) {
      final actions = row['actions'] as List? ?? [];
      return actions.contains('start') || actions.contains('resume');
    }

    final eligible = incomplete
        .expand((row) {
          final children = rows(row['partial_legacy']);
          return children.isEmpty ? [row] : children;
        })
        .where(canExercise)
        .firstOrNull;
    final next = eligible ?? incomplete.firstOrNull;
    final pending = questions.where((q) => q['latest_submission'] == null);
    final rest = asMap(overview['program'])['rest_dates'];
    final stopped = client.safetyLocked || overview['suspended'] == true;
    final prompt = switch ((
      stopped,
      stale,
      checkpointSession != null,
      client.pendingCount > 0,
      eligible != null,
      next != null,
      pending.isNotEmpty,
    )) {
      (true, _, _, _, _, _, _) => (
        'توقف عن التمارين وافتح تنبيه السلامة.',
        'حبس التمارين وشوف تنبيه السلامة.',
      ),
      (_, true, _, _, _, _, _) => (
        'حدّث البيانات لمعرفة الخطوة التالية.',
        'حدّث المعلومات باش تعرف شنو تدير.',
      ),
      (_, _, true, _, _, _, _) => (
        'لديك حصة غير منتهية. افتحها للمتابعة.',
        'عندك حصة ما كملاتش. حلّها باش تكمّل.',
      ),
      (_, _, _, true, _, _, _) => (
        'لديك إرسال معلّق. يمكنك مراجعته الآن.',
        'باقي شي حاجة ما تسيفطاتش. تقدر تراجعها.',
      ),
      (_, _, _, _, true, _, _) => (
        'افتح تفاصيل الحصة قبل البدء.',
        'شوف تفاصيل الحصة قبل ما تبدا.',
      ),
      (_, _, _, _, _, true, _) => (
        'يمكنك فتح تفاصيل الحصة لمعرفة موعدها.',
        'شوف تفاصيل الحصة باش تعرف الوقت ديالها.',
      ),
      (_, _, _, _, _, _, true) => (
        'لديك استبيان بانتظار الإجابة.',
        'عندك استبيان باقي خاصك تجاوب عليه.',
      ),
      _ => (
        'لا توجد مهمة تحتاج إجراءً الآن. يمكنك طلب المساعدة عند الحاجة.',
        'ما خاصك تدير والو دابا. تقدر تطلب المساعدة إلا احتجتيها.',
      ),
    };
    return [
      if (overview.isNotEmpty)
        Text(
          displayDate(context, overview['local_date']),
          style: Theme.of(context).textTheme.labelLarge,
        ),
      if (overview.isNotEmpty)
        action(
          client.darija ? 'سمع شنو تدير اليوم' : 'استمع إلى الخطوة التالية',
          () async {
            try {
              await client.speak(client.darija ? prompt.$2 : prompt.$1);
            } catch (e) {
              if (mounted) {
                ScaffoldMessenger.of(
                  context,
                ).showSnackBar(SnackBar(content: Text(e.toString())));
              }
            }
          },
          icon: Icons.volume_up_outlined,
        ),
      if (stopped)
        panel([
          title(context, client.darija ? 'حبس التمارين' : 'توقف عن التمارين'),
          action(
            'عرض تنبيه السلامة',
            safety,
            primary: true,
            icon: Icons.front_hand,
          ),
        ])
      else if (stale)
        panel([
          title(context, 'بياناتك تحتاج إلى تحديث'),
          action(
            client.darija ? 'حدّث دابا' : 'تحديث الآن',
            refresh,
            primary: true,
          ),
        ])
      else if (checkpointSession != null)
        panel([
          title(
            context,
            client.darija ? 'عندك حصة ما كملاتش' : 'لديك حصة غير منتهية',
          ),
          Text(checkpointSession['name'] ?? 'حصة'),
          action('متابعة الحصة', () => open(checkpointSession), primary: true),
        ])
      else if (client.pendingCount > 0)
        panel([
          title(
            context,
            client.darija ? 'باقي شي حاجة ما تسيفطاتش' : 'لديك إرسال معلّق',
          ),
          action(
            'مراجعة الإرسال',
            () => page(PendingSubmissionsPage(client: client)),
            primary: true,
          ),
        ])
      else if (next != null && eligible == null)
        panel([
          title(context, next['name'] ?? 'حصة'),
          Text(displayDate(context, next['scheduled_at'], time: true)),
          const Text('تظهر إمكانية البدء عندما يحين الموعد وتتأكد حالة الحصة.'),
          action('عرض تفاصيل الحصة', () => open(next)),
        ])
      else if (next != null)
        sessionCard(next)
      else if (pending.isNotEmpty)
        panel([
          title(context, pending.first['name'] ?? 'استبيان'),
          action(
            'فتح الاستبيان',
            () => page(QuestionPage(client: client, form: pending.first)),
            primary: true,
          ),
        ])
      else if (overview.isNotEmpty)
        panel([
          title(
            context,
            todays.isNotEmpty
                ? 'انتهت حصص اليوم'
                : rest is List && rest.contains(overview['local_date'])
                ? 'اليوم يوم راحة'
                : overview['program'] == null
                ? 'في انتظار البرنامج'
                : 'لا توجد حصة اليوم',
          ),
          Text(assignment(overview)),
        ]),
      if (pending.isNotEmpty &&
          (next != null || stopped || checkpointSession != null))
        action(
          'استبيان بانتظارك',
          () => page(QuestionPage(client: client, form: pending.first)),
        ),
      action(
        client.darija ? 'نطلب المساعدة' : 'طلب المساعدة',
        () => check('help'),
        icon: Icons.support_agent,
      ),
      ExpansionTile(
        title: const Text('كيف أشعر اليوم؟'),
        children: [
          action('أنا بخير', () => check('well')),
          action('أنا متعب', () => check('tired')),
        ],
      ),
      if (asMap(overview['safety'])['demo_only'] == true)
        const Text('نسخة تجريبية ببيانات وهمية.'),
    ];
  }

  List<Widget> plan() {
    final dates = <String, List<RowData>>{};
    for (final s in sessions) {
      final d = (s['scheduled_at'] ?? '')
          .toString()
          .split('T')
          .first
          .split(' ')
          .first;
      dates.putIfAbsent(d, () => []).add(s);
    }
    final rest = asMap(overview['program'])['rest_dates'];
    if (rest is List) {
      for (final d in rest) {
        dates.putIfAbsent(d.toString(), () => []);
      }
    }
    final keys = dates.keys.toList()..sort();
    final counts = asMap(progress['counts']),
        comparison = asMap(progress['comparison']);
    return [
      if (asMap(overview['program'])['name'] case String name)
        title(context, name),
      if (!stale && keys.isEmpty) const Text('لم تُنشر حصص في خطتك بعد.'),
      if (counts.isNotEmpty)
        Text(
          'حصص مكتملة: ${counts['completed']} · حصص توقفت: ${counts['interrupted']}',
        ),
      for (final d in keys) ...[
        title(context, displayDate(context, d)),
        if (dates[d]!.isEmpty) const Text('يوم راحة'),
        ...dates[d]!.map(sessionCard),
      ],
      title(context, 'تطوّر قياساتي'),
      if (progress['cycles'] case List cycles when cycles.length > 1)
        Wrap(
          spacing: 8,
          children: [
            for (final value in cycles.whereType<int>())
              ChoiceChip(
                label: Text('تقييم $value'),
                selected: comparison['cycle'] == value,
                onSelected: (_) {
                  if (!loading) {
                    cycle = value;
                    refresh();
                  }
                },
              ),
          ],
        ),
      if (rows(comparison['comparable']).isEmpty)
        const Text('لا توجد بعد قياسات قابلة للمقارنة.'),
      for (final r in rows(comparison['comparable']))
        panel([
          Text(r['label'] ?? ''),
          Text(
            '${displayDate(context, comparison['initial_at'])} · ${r['initial']} ${r['unit']}',
          ),
          Text(
            '${displayDate(context, comparison['final_at'])} · ${r['final']} ${r['unit']}',
          ),
        ]),
      for (final r in rows(comparison['incompatible']))
        Text('${r['label'] ?? 'قياس'}: ${comparisonReason(r)}'),
      if (rows(progress['legacy_assessments']).isNotEmpty)
        ExpansionTile(
          title: const Text('قياسات سابقة'),
          children: [
            for (final entry in rows(progress['legacy_assessments']))
              panel([
                Text(displayDate(context, entry['created_at'])),
                for (final result in asMap(entry['results']).entries)
                  if (legacyMetrics.containsKey(result.key) &&
                      result.value != null)
                    Text('${legacyMetrics[result.key]} · ${result.value}'),
              ]),
          ],
        ),
      action(
        'قياسات سُجّلت مع المشرف',
        () => page(
          MeasurementsPage(
            client: client,
            draft: asMap(overview['assessment_draft']),
          ),
        ),
      ),
      for (final q in questions)
        action(
          '${q['name']} · ${q['latest_submission'] == null ? 'فتح' : 'مراجعة'}',
          () => page(QuestionPage(client: client, form: q)),
        ),
    ];
  }

  String comparisonReason(RowData r) {
    final reason = '${r['reason_code']} ${r['reason']}';
    if (reason.contains('missing') || reason.contains('absent'))
      return 'ينقص قياس في أحد التقييمين.';
    if (reason.contains('numeric')) return 'النتيجة وصفية ولا تُقارن بالأرقام.';
    return 'اختلفت طريقة القياس أو وحدته بين التقييمين.';
  }

  Future<void> account() => page(
    AccountPage(client: client, overview: overview, signOut: widget.signOut),
  );
  @override
  Widget build(BuildContext context) {
    final names = ['اليوم', 'خطتي', 'رسائلي'];
    return Scaffold(
      appBar: AppBar(
        title: Text(names[tab]),
        actions: [
          IconButton(
            tooltip: 'تحديث',
            onPressed: loading ? null : refresh,
            icon: const Icon(Icons.refresh),
          ),
          IconButton(
            tooltip: 'حسابي',
            onPressed: account,
            icon: const Icon(Icons.account_circle_outlined),
          ),
        ],
      ),
      body: SafeArea(
        child: PageStorage(
          bucket: memory,
          child: tab == 2
              ? InboxPage(
                  client: client,
                  help: () => check('help'),
                  openSession: open,
                  onUnread: (count) {
                    if (mounted && overview['unread'] != count) {
                      setState(() => overview = {...overview, 'unread': count});
                    }
                  },
                )
              : ListView(
                  key: PageStorageKey(tab),
                  padding: const EdgeInsets.all(16),
                  children: [
                    if (loading)
                      const LinearProgressIndicator(
                        semanticsLabel: 'جارٍ التحديث',
                      ),
                    if (error.isNotEmpty)
                      Semantics(liveRegion: true, child: Text(error)),
                    if (!loading || overview.isNotEmpty)
                      ...(tab == 0 ? today() : plan()),
                  ],
                ),
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: tab,
        onDestinationSelected: (v) {
          client.stopSpeech();
          setState(() => tab = v);
          refresh();
        },
        destinations: [
          const NavigationDestination(
            icon: Icon(Icons.today_outlined),
            label: 'اليوم',
          ),
          const NavigationDestination(
            icon: Icon(Icons.calendar_month),
            label: 'خطتي',
          ),
          NavigationDestination(
            icon: Badge(
              isLabelVisible: (overview['unread'] as int? ?? 0) > 0,
              label: Text('${overview['unread'] ?? 0}'),
              child: const Icon(Icons.chat_outlined),
            ),
            label: 'رسائلي',
          ),
        ],
      ),
    );
  }
}

class AccountPage extends StatelessWidget {
  final MobileClient client;
  final RowData overview;
  final Future<void> Function() signOut;
  const AccountPage({
    super.key,
    required this.client,
    required this.overview,
    required this.signOut,
  });
  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: client,
    builder: (context, _) => Scaffold(
      appBar: AppBar(title: const Text('حسابي')),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          title(context, overview['name'] ?? 'حسابي'),
          Text(assignment(overview)),
          if (overview['server_time'] != null)
            Text(
              'آخر تحديث: ${displayDate(context, overview['server_time'], time: true)}',
            ),
          SwitchListTile(
            title: const Text('الدارجة المغربية'),
            value: client.darija,
            onChanged: client.setDarija,
          ),
          action(
            'استمع إلى الصوت',
            () => client.speak(
              client.darija ? 'مرحبا بيك فجاهز' : 'مرحبًا بك في جاهز',
            ),
          ),
          action('إعادة عرض شاشات الترحيب', () => WelcomeScreens.replay(context)),
          action(
            'الإرسال المعلّق (${client.pendingCount})',
            () => Navigator.of(context).push(
              MaterialPageRoute(
                builder: (_) => PendingSubmissionsPage(client: client),
              ),
            ),
          ),
          action('تسجيل الخروج', () async {
            if (client.pendingCount > 0) {
              final ok = await showDialog<bool>(
                context: context,
                builder: (ctx) => AlertDialog(
                  title: const Text('لديك إرسال معلّق'),
                  content: Text(
                    client.durable
                        ? 'ستبقى بياناتك محفوظة لهذا الحساب إلى حين تسجيل دخولك مجددًا.'
                        : 'البيانات المعلّقة في الذاكرة فقط. ارجع لإرسالها قبل إغلاق الصفحة.',
                  ),
                  actions: [
                    TextButton(
                      onPressed: () => Navigator.pop(ctx, false),
                      child: const Text('رجوع'),
                    ),
                    TextButton(
                      onPressed: () => Navigator.pop(ctx, true),
                      child: const Text('تسجيل الخروج'),
                    ),
                  ],
                ),
              );
              if (ok != true) return;
            }
            if (context.mounted) Navigator.pop(context);
            await signOut();
          }),
        ],
      ),
    ),
  );
}
