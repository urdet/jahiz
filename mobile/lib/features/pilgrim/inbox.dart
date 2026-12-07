import 'package:flutter/material.dart';
import '../../data/mobile_client.dart';
import 'workspace.dart';

class InboxPage extends StatefulWidget {
  final MobileClient client;
  final Future<void> Function() help;
  final Future<void> Function(RowData) openSession;
  final ValueChanged<int> onUnread;
  const InboxPage({
    super.key,
    required this.client,
    required this.help,
    required this.openSession,
    required this.onUnread,
  });
  @override
  State<InboxPage> createState() => _InboxState();
}

class _InboxState extends State<InboxPage> {
  final composer = TextEditingController();
  List<RowData> messages = [], notices = [];
  bool loading = true, sending = false, showNotices = false;
  String feedback = '';
  String get path => '/platform/mobile/${widget.client.pid}';

  @override
  void initState() {
    super.initState();
    refresh();
  }

  @override
  void dispose() {
    composer.dispose();
    super.dispose();
  }

  Future<void> refresh() async {
    try {
      final items = await Future.wait([
        widget.client.get('$path/messages'),
        widget.client.get('$path/notifications'),
      ]);
      if (mounted)
        setState(() {
          messages = rows(asMap(items[0])['items']);
          notices = rows(asMap(items[1])['items']);
        });
      final unread = asMap(items[1])['unread'];
      if (mounted && unread is int) widget.onUnread(unread);
    } catch (e) {
      if (mounted) setState(() => feedback = e.toString());
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Future<void> send() async {
    final body = composer.text.trim();
    if (body.isEmpty || sending) return;
    setState(() => sending = true);
    try {
      final result = asMap(
        await widget.client.write('$path/messages', {
          'body': body,
        }, queue: true),
      );
      if (!mounted) return;
      composer.clear();
      setState(
        () => feedback = result['queued'] == true
            ? (widget.client.durable
                  ? 'محفوظ على هذا الهاتف وينتظر الإرسال'
                  : 'ينتظر الإرسال في هذه الصفحة')
            : 'سُجّلت الرسالة لدى فريق المتابعة',
      );
      await refresh();
    } catch (e) {
      if (mounted) setState(() => feedback = e.toString());
    } finally {
      if (mounted) setState(() => sending = false);
    }
  }

  Future<void> read(RowData notice) async {
    try {
      if (notice['read_at'] == null)
        await widget.client.write(
          '$path/notifications/${notice['id']}/read',
          {},
          method: 'PATCH',
        );
      if (!mounted) return;
      final sessionId = asMap(notice['data'])['session_id'];
      final open = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          title: Text(notice['title'] ?? 'إشعار'),
          content: Text(notice['body'] ?? ''),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: Text((widget.client.darija ? 'سدّ' : 'إغلاق')),
            ),
            if (sessionId != null)
              FilledButton(
                onPressed: () => Navigator.pop(context, true),
                child: Text((widget.client.darija ? 'شوف الحصة' : 'عرض الحصة')),
              ),
          ],
        ),
      );
      if (open == true) {
        final sessions = rows(
          asMap(await widget.client.get('$path/sessions'))['items'],
        );
        final session = sessions
            .where(
              (s) => same(s['ref'], {'source': 'journey', 'id': sessionId}),
            )
            .firstOrNull;
        if (session != null && mounted) await widget.openSession(session);
      }
      if (mounted) await refresh();
    } catch (e) {
      if (mounted) setState(() => feedback = e.toString());
    }
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(16),
    children: [
      Wrap(
        spacing: 8,
        children: [
          ChoiceChip(
            label: Text((widget.client.darija ? 'الفريق' : 'الفريق')),
            selected: !showNotices,
            onSelected: (_) => setState(() => showNotices = false),
          ),
          ChoiceChip(
            label: Text((widget.client.darija ? 'التنبيهات' : 'الإشعارات')),
            selected: showNotices,
            onSelected: (_) => setState(() => showNotices = true),
          ),
        ],
      ),
      if (loading) const LinearProgressIndicator(),
      if (feedback.isNotEmpty)
        Semantics(liveRegion: true, child: Text(feedback)),
      if (showNotices) ...[
        if (!loading && notices.isEmpty && feedback.isEmpty)
          Text(
            (widget.client.darija
                ? 'ما كاين حتى تنبيه دابا.'
                : 'لا توجد إشعارات بعد.'),
          ),
        for (final notice in notices)
          action(
            '${notice['title'] ?? 'إشعار'}${notice['read_at'] == null ? ' · جديد' : ''}',
            () => read(notice),
          ),
      ] else ...[
        if (!loading && messages.isEmpty && feedback.isEmpty)
          Text(
            (widget.client.darija
                ? 'تقدر ترسل رسالة لفريق المتابعة.'
                : 'ابدأ محادثة مع فريق المتابعة.'),
          ),
        for (final m in messages)
          panel([
            Text(m['sender_kind'] == 'pilgrim' ? 'أنت' : 'فريق المتابعة'),
            Text(m['body'] ?? ''),
            Text(displayDate(context, m['created_at'], time: true)),
          ]),
        action(
          'أريد أن يتواصل معي المشرف',
          widget.help,
          icon: Icons.support_agent,
        ),
        action(
          (widget.client.darija ? 'عندي سؤال على الحصة' : 'لدي سؤال عن الحصة'),
          () {
            composer.text = 'لدي سؤال عن الحصة: ';
            composer.selection = TextSelection.collapsed(
              offset: composer.text.length,
            );
          },
        ),
        TextField(
          controller: composer,
          maxLength: 4000,
          minLines: 2,
          maxLines: 5,
          decoration: InputDecoration(
            labelText: (widget.client.darija ? 'الرسالة ديالك' : 'رسالتك'),
          ),
        ),
        action(
          (widget.client.darija ? 'صيفط الرسالة' : 'إرسال الرسالة'),
          sending ? null : send,
          primary: true,
        ),
      ],
      action(
        (widget.client.darija ? 'حدّث' : 'تحديث'),
        loading ? null : refresh,
      ),
    ],
  );
}
