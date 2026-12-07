import 'package:flutter/material.dart';
import 'mobile_client.dart';

class PendingSubmissionsPage extends StatefulWidget {
  final MobileClient client;
  const PendingSubmissionsPage({super.key, required this.client});
  @override
  State<PendingSubmissionsPage> createState() => _PendingSubmissionsPageState();
}

class _PendingSubmissionsPageState extends State<PendingSubmissionsPage> {
  bool busy = false;
  String error = '';
  String label(String path) {
    if (path.endsWith('/report')) return 'تقرير الحصة';
    if (path.endsWith('/danger')) return 'تنبيه توقف';
    if (path.endsWith('/events')) return 'متابعة الحصة';
    if (path.endsWith('/checkin')) return 'طلب متابعة الحالة';
    if (path.endsWith('/questionnaire-responses')) return 'إجابات الاستبيان';
    if (path.endsWith('/messages')) return 'رسالة للفريق';
    return 'بيانات المتابعة';
  }

  Future<void> act(Map<String, dynamic> e, bool discard) async {
    if (discard &&
        await showDialog<bool>(
              context: context,
              builder: (c) => AlertDialog(
                title: const Text('إلغاء هذه المحاولة؟'),
                content: const Text(
                  'يمكنك بعدها الرجوع إلى النموذج ومراجعة البيانات قبل إرسالها من جديد.',
                ),
                actions: [
                  TextButton(
                    onPressed: () => Navigator.pop(c, false),
                    child: const Text('احتفظ بها'),
                  ),
                  FilledButton(
                    onPressed: () => Navigator.pop(c, true),
                    child: const Text('إلغاء المحاولة'),
                  ),
                ],
              ),
            ) !=
            true) {
      return;
    }
    if (!mounted) return;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      await widget.client.reviewPending(e['key'], discard: discard);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('عمليات بانتظار الإرسال')),
    body: SafeArea(
      child: ListenableBuilder(
        listenable: widget.client,
        builder: (context, _) {
          final operations = widget.client.pendingOperations;
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              if (operations.isEmpty)
                const Text('لا توجد عمليات تنتظر الإرسال.'),
              if (operations.isNotEmpty)
                Text(
                  widget.client.durable
                      ? 'هذه البيانات محفوظة لحسابك على هذا الجهاز.'
                      : 'احتفظ بهذه الصفحة مفتوحة حتى يكتمل الإرسال.',
                ),
              if (error.isNotEmpty)
                Semantics(liveRegion: true, child: Text(error)),
              for (final e in operations)
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          label(e['path']),
                          style: Theme.of(context).textTheme.titleLarge,
                        ),
                        Text(e['error'] ?? 'بانتظار تأكيد المنصة'),
                        OutlinedButton(
                          onPressed: busy ? null : () => act(e, false),
                          child: const Text('إعادة المحاولة'),
                        ),
                        if (e['error'] != null && e['safety'] != true)
                          TextButton(
                            onPressed: busy ? null : () => act(e, true),
                            child: const Text('إلغاء المحاولة لتصحيح البيانات'),
                          ),
                      ],
                    ),
                  ),
                ),
            ],
          );
        },
      ),
    ),
  );
}
