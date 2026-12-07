part of 'runner.dart';

class SafetyScreen extends StatelessWidget {
  const SafetyScreen({super.key, required this.client, this.session});
  final MobileClient client;
  final Json? session;
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('سلامتك')),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: [SafetyContent(client: client)],
      ),
    ),
  );
}

class SafetyContent extends StatefulWidget {
  const SafetyContent({super.key, required this.client});
  final MobileClient client;
  @override
  State<SafetyContent> createState() => _SafetyContentState();
}

class _SafetyContentState extends State<SafetyContent> {
  String status = '', error = '';
  bool busy = false;
  @override
  void initState() {
    super.initState();
    unawaited(refresh());
  }

  Future<void> refresh({bool retry = false}) async {
    final client = widget.client, pid = client.pid;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      if (retry) await client.retry();
      final saved = object(await client.load('lastSafetyReceipt'));
      String local = saved['queued'] == true
          ? (client.durable
                ? 'محفوظ على هذا الهاتف. لم يتأكد الإرسال بعد.'
                : 'لم يكتمل الإرسال. أبقِ الصفحة مفتوحة.')
          : '';
      final previous = object(saved['alert']);
      if (previous.isNotEmpty)
        local = previous['acknowledged'] == true
            ? 'اطّلع الفريق على التنبيه.'
            : 'سُجّل التنبيه لدى فريق المتابعة.';
      if (mounted && client.pid == pid) setState(() => status = local);
      final fresh = object(await client.get('/platform/mobile/$pid/overview'));
      if (!mounted || client.pid != pid) return;
      final alerts = objects(fresh['alerts']);
      // An acknowledgement for another alert cannot be attributed to this incident.
      final match = alerts
          .where((a) => previous['id'] != null && a['id'] == previous['id'])
          .firstOrNull;
      if (match != null)
        setState(
          () => status = match['acknowledged'] == true
              ? 'اطّلع الفريق على التنبيه.'
              : 'سُجّل التنبيه لدى فريق المتابعة.',
        );
      if (status.isEmpty && fresh['suspended'] == true)
        setState(() => status = 'البرنامج متوقف لدى فريق المتابعة.');
    } catch (_) {
      if (mounted && client.pid == pid)
        setState(() => error = 'تعذّر تحديث حالة الإرسال.');
    } finally {
      if (mounted && client.pid == pid) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      const Icon(Icons.front_hand, color: Color(0xffb42318), size: 64),
      Semantics(
        header: true,
        child: Text(
          widget.client.darija ? 'حبس دابا' : 'توقف الآن',
          style: Theme.of(context).textTheme.headlineLarge,
        ),
      ),
      Text(
        widget.client.darija
            ? 'حبس التمارين. إلى احتجتي المساعدة دابا، طلبها من شي واحد قريب ليك.'
            : 'أوقف التمارين. اطلب المساعدة من شخص قريب إذا احتجت إليها الآن.',
      ),
      TextButton.icon(
        onPressed: () async {
          try {
            await widget.client.speak(
              widget.client.darija
                  ? 'حبس دابا. حبس التمارين وطلب المساعدة من شي واحد قريب ليك.'
                  : 'توقف الآن. أوقف التمارين واطلب المساعدة من شخص قريب.',
            );
          } catch (e) {
            if (mounted) setState(() => error = e.toString());
          }
        },
        icon: const Icon(Icons.volume_up),
        label: const Text('استمع للتعليمات'),
      ),
      if (status.isNotEmpty) Semantics(liveRegion: true, child: Text(status)),
      if (error.isNotEmpty) Text(error),
      const SizedBox(height: 16),
      FilledButton(
        onPressed: () => Navigator.of(context).push(
          MaterialPageRoute(
            builder: (_) => _HelpRequest(client: widget.client),
          ),
        ),
        child: const Text('إرسال طلب مساعدة'),
      ),
      const SizedBox(height: 8),
      OutlinedButton(
        onPressed: busy ? null : () => refresh(retry: true),
        child: const Text('تحديث حالة الإرسال'),
      ),
    ],
  );
  @override
  void dispose() {
    unawaited(widget.client.stopSpeech());
    super.dispose();
  }
}

class _HelpRequest extends StatefulWidget {
  const _HelpRequest({required this.client});
  final MobileClient client;
  @override
  State<_HelpRequest> createState() => _HelpRequestState();
}

class _HelpRequestState extends State<_HelpRequest> {
  final keyForRequest = operationKey();
  bool busy = false, done = false;
  String message = '';
  Future<void> send() async {
    if (busy || done) return;
    final c = widget.client, pid = c.pid;
    setState(() => busy = true);
    try {
      final result = object(
        await c.write(
          '/mobile/$pid/checkin',
          {'state': 'help'},
          queue: true,
          idempotencyKey: keyForRequest,
        ),
      );
      if (!mounted || c.pid != pid) return;
      setState(() {
        done = true;
        message = result['queued'] == true
            ? (c.durable
                  ? 'محفوظ على هذا الهاتف. لم يتأكد الإرسال بعد.'
                  : 'بانتظار الإرسال. أبقِ الصفحة مفتوحة.')
            : 'سُجّل الطلب لدى فريق المتابعة.';
      });
    } catch (e) {
      if (mounted && c.pid == pid) setState(() => message = e.toString());
    } finally {
      if (mounted && c.pid == pid) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('طلب مساعدة')),
    body: SafeArea(
      child: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          const Text(
            'يظهر طلبك لفريق المتابعة بعد إرساله. إذا احتجت مساعدة عاجلة، اطلبها الآن ممن حولك.',
          ),
          if (message.isNotEmpty)
            Semantics(liveRegion: true, child: Text(message)),
          const SizedBox(height: 16),
          if (!done)
            FilledButton(
              onPressed: busy ? null : send,
              child: const Text('إرسال طلب مساعدة'),
            )
          else
            OutlinedButton(
              onPressed: () => Navigator.of(context).pop(),
              child: const Text('عودة'),
            ),
        ],
      ),
    ),
  );
}
