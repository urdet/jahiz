import 'package:flutter/material.dart';
import '../../data/mobile_client.dart';
import 'workspace.dart';

String normalized(String value) {
  const digits = '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹';
  return value
      .trim()
      .replaceAllMapped(
        RegExp('[$digits]'),
        (m) => (digits.indexOf(m[0]!) % 10).toString(),
      )
      .replaceAll('٫', '.');
}

class QuestionPage extends StatefulWidget {
  final MobileClient client;
  final RowData form;
  const QuestionPage({super.key, required this.client, required this.form});
  @override
  State<QuestionPage> createState() => _QuestionState();
}

class _QuestionState extends State<QuestionPage> {
  late RowData form = widget.form;
  RowData answers = {};
  int index = 0;
  bool ready = false, busy = false, review = false;
  String error = '';
  String get path => '/platform/mobile/${widget.client.pid}';
  String get draftKey => 'questions.${form['current_version_id']}';
  List<RowData> get questions => rows(
    asMap(form['definition'])['questions'],
  ).where((q) => q['active'] != false).toList();
  bool get submitted => form['latest_submission'] != null;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    final stored = submitted
        ? asMap(form['latest_submission'])['answers']
        : await widget.client.load(draftKey);
    if (mounted)
      setState(() {
        answers = asMap(stored);
        ready = true;
        review = submitted || questions.isEmpty;
      });
  }

  Future<void> update(String key, Object? value) async {
    setState(() {
      if (value == null) {
        answers.remove(key);
      } else {
        answers[key] = value;
      }
      error = '';
    });
    try {
      await widget.client.save(draftKey, Map<String, dynamic>.of(answers));
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    }
  }

  bool valid(RowData question, Object? value) {
    if (value == null || value == '' || value is List && value.isEmpty)
      return question['required'] != true;
    return switch (question['type']) {
      'number' =>
        value is num &&
            value.isFinite &&
            (question['min'] == null || value >= question['min']) &&
            (question['max'] == null || value <= question['max']),
      'boolean' => value is bool,
      'single_choice' => (question['options'] as List).contains(value),
      'multiple_choice' =>
        value is List &&
            value.every((v) => (question['options'] as List).contains(v)),
      'date' => value is String && DateTime.tryParse(value) != null,
      _ => value is String,
    };
  }

  Future<void> send() async {
    final invalid = questions.indexWhere((q) => !valid(q, answers[q['key']]));
    if (invalid >= 0) {
      setState(() {
        index = invalid;
        review = false;
        error = 'راجع هذه الإجابة.';
      });
      return;
    }
    setState(() => busy = true);
    final previousVersion = form['current_version_id'];
    try {
      final result = asMap(
        await widget.client.write('$path/questionnaire-responses', {
          'questionnaire_version_id': form['current_version_id'],
          'answers': answers,
        }, queue: true),
      );
      if (result['queued'] != true) await widget.client.save(draftKey, null);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(
              result['queued'] == true
                  ? 'الإجابات بانتظار الإرسال'
                  : 'سُجّلت إجاباتك',
            ),
          ),
        );
        Navigator.pop(context);
      }
    } on ApiFailure catch (e) {
      if (e.status == 409) {
        try {
          final items = rows(
            asMap(await widget.client.get('$path/questionnaires'))['items'],
          );
          final replacement = items
              .where(
                (item) =>
                    item['id'] == form['id'] &&
                    item['current_version_id'] != form['current_version_id'],
              )
              .firstOrNull;
          if (replacement != null && mounted) {
            final old = {for (final q in questions) q['key']: q['type']};
            setState(() {
              form = replacement;
              answers = {
                for (final q in questions)
                  if (old[q['key']] == q['type'] &&
                      valid(q, answers[q['key']]) &&
                      answers.containsKey(q['key']))
                    q['key']: answers[q['key']],
              };
              index = 0;
              review = true;
              error = 'تغيّر الاستبيان. راجع الإجابات قبل الإرسال.';
            });
            await widget.client.save(draftKey, answers);
            for (final entry in widget.client.pendingOperations) {
              if (entry['path'] == '$path/questionnaire-responses' &&
                  entry['error'] != null &&
                  asMap(entry['body'])['questionnaire_version_id'] ==
                      previousVersion) {
                await widget.client.reviewPending(
                  entry['key'] as String,
                  discard: true,
                );
              }
            }
            return;
          }
        } catch (_) {
          /* Preserve draft for retry. */
        }
      }
      if (mounted) setState(() => error = e.toString());
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Widget input(RowData q) {
    final key = q['key'] as String;
    final value = answers[key];
    final options = (q['options'] as List? ?? []).whereType<String>();
    switch (q['type']) {
      case 'boolean':
        return Wrap(
          spacing: 8,
          children: [
            for (final yes in [true, false])
              ChoiceChip(
                label: Text(yes ? 'نعم' : 'لا'),
                selected: value == yes,
                onSelected: (_) => update(key, yes),
              ),
          ],
        );
      case 'single_choice':
        return Column(
          children: [
            for (final option in options)
              ListTile(
                title: Text(option),
                selected: value == option,
                leading: Icon(
                  value == option
                      ? Icons.radio_button_checked
                      : Icons.radio_button_off,
                ),
                onTap: () => update(key, option),
              ),
          ],
        );
      case 'multiple_choice':
        final selected = (value as List? ?? []);
        return Column(
          children: [
            for (final option in options)
              CheckboxListTile(
                title: Text(option),
                value: selected.contains(option),
                onChanged: (checked) => update(key, [
                  ...selected.where((v) => v != option),
                  if (checked == true) option,
                ]),
              ),
          ],
        );
      case 'date':
        return action(
          value?.toString() ??
              (widget.client.darija ? 'اختار التاريخ' : 'اختر التاريخ'),
          () async {
            final date = await showDatePicker(
              context: context,
              initialDate:
                  DateTime.tryParse(value?.toString() ?? '') ?? DateTime.now(),
              firstDate: DateTime(1900),
              lastDate: DateTime(2100),
            );
            if (date != null && mounted)
              await update(key, date.toIso8601String().substring(0, 10));
          },
        );
      default:
        final number = q['type'] == 'number';
        return TextFormField(
          key: ValueKey(key),
          initialValue: value?.toString(),
          decoration: InputDecoration(
            labelText: (widget.client.darija ? 'الجواب ديالك' : 'إجابتك'),
          ),
          keyboardType: number
              ? const TextInputType.numberWithOptions(
                  decimal: true,
                  signed: true,
                )
              : TextInputType.multiline,
          onChanged: (text) {
            final raw = normalized(text);
            update(
              key,
              raw.isEmpty
                  ? null
                  : number
                  ? (num.tryParse(raw) ?? raw)
                  : text.trim(),
            );
          },
        );
    }
  }

  String display(Object? value) => switch (value) {
    null => 'لم تُسجّل إجابة',
    true => 'نعم',
    false => 'لا',
    List items => items.join('، '),
    _ => value.toString(),
  };

  @override
  Widget build(BuildContext context) {
    final q = questions.elementAtOrNull(index) ?? {};
    return Scaffold(
      appBar: AppBar(title: Text(form['name'] ?? 'استبيان')),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            if (!ready) const LinearProgressIndicator(),
            if (error.isNotEmpty)
              Semantics(liveRegion: true, child: Text(error)),
            if (ready && review) ...[
              title(
                context,
                submitted
                    ? 'الإجابات المسجّلة'
                    : (widget.client.darija
                          ? 'راجع الأجوبة ديالك'
                          : 'راجع إجاباتك'),
              ),
              for (final question in questions)
                panel([
                  Text(question['label'] ?? ''),
                  Text(display(answers[question['key']])),
                ]),
              if (!submitted && questions.isNotEmpty) ...[
                action(
                  'مراجعة من البداية',
                  busy
                      ? null
                      : () => setState(() {
                          index = 0;
                          review = false;
                        }),
                ),
                action(
                  (widget.client.darija ? 'صيفط الأجوبة' : 'إرسال الإجابات'),
                  busy ? null : send,
                  primary: true,
                ),
              ],
            ] else if (ready && q.isNotEmpty) ...[
              Text('السؤال ${index + 1} من ${questions.length}'),
              title(context, q['label'] ?? ''),
              action(
                (widget.client.darija ? 'سمع السؤال' : 'استمع إلى السؤال'),
                () async {
                  try {
                    await widget.client.speak(q['label'] ?? '');
                  } catch (e) {
                    if (mounted) setState(() => error = e.toString());
                  }
                },
              ),
              input(q),
              action((widget.client.darija ? 'كمّل' : 'التالي'), () {
                if (!valid(q, answers[q['key']])) {
                  setState(() => error = 'راجع الإجابة المطلوبة.');
                  return;
                }
                setState(() {
                  error = '';
                  if (index + 1 == questions.length) {
                    review = true;
                  } else {
                    index++;
                  }
                });
              }, primary: true),
              if (q['required'] != true)
                action(
                  (widget.client.darija ? 'دوز بلا جواب' : 'تخطي'),
                  () async {
                    await update(q['key'], null);
                    if (mounted)
                      setState(() {
                        if (index + 1 == questions.length) {
                          review = true;
                        } else {
                          index++;
                        }
                      });
                  },
                ),
              if (index > 0)
                action(
                  'السؤال السابق',
                  () => setState(() {
                    error = '';
                    index--;
                  }),
                ),
            ],
          ],
        ),
      ),
    );
  }
}

class MeasurementsPage extends StatefulWidget {
  final MobileClient client;
  final RowData draft;
  const MeasurementsPage({
    super.key,
    required this.client,
    required this.draft,
  });
  @override
  State<MeasurementsPage> createState() => _MeasurementState();
}

class _MeasurementState extends State<MeasurementsPage> {
  static const fields = {
    'chair_reps': 'القيام من الكرسي (مرة)',
    'walk_m': 'المشي (متر)',
    'standing_seconds': 'الوقوف (ثانية)',
    'grip_kg': 'قوة القبضة (كغ)',
    'tug_seconds': 'القيام والمشي والعودة (ثانية)',
  };
  final controllers = {
    for (final key in fields.keys) key: TextEditingController(),
  };
  bool busy = false;
  String error = '';
  @override
  void dispose() {
    for (final controller in controllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> send() async {
    final result = <String, dynamic>{};
    for (final item in controllers.entries) {
      final raw = normalized(item.value.text);
      if (raw.isEmpty) continue;
      final value = item.key == 'chair_reps'
          ? int.tryParse(raw)
          : num.tryParse(raw);
      if (value == null || !value.isFinite || value < 0) {
        setState(() => error = 'راجع قيمة ${fields[item.key]}.');
        return;
      }
      result[item.key] = value;
    }
    if (result.isEmpty) {
      setState(() => error = 'أدخل قياسًا واحدًا على الأقل.');
      return;
    }
    setState(() => busy = true);
    try {
      final response = asMap(
        await widget.client.write(
          '/mobile/${widget.client.pid}/assessment-draft',
          result,
          queue: true,
        ),
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            response['queued'] == true
                ? 'القياسات بانتظار الإرسال'
                : 'القياسات بانتظار مراجعة المشرف',
          ),
        ),
      );
      Navigator.pop(context);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(
        (widget.client.darija ? 'القياسات مع المشرف' : 'قياسات مع المشرف'),
      ),
    ),
    body: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Text(
          (widget.client.darija
              ? 'سجّل غير القياسات اللي درتي مع المشرف.'
              : 'سجّل فقط القياسات التي أجريتها مع المشرف.'),
        ),
        if (widget.draft.isNotEmpty)
          panel([
            Text(
              (widget.client.darija
                  ? 'آخر قياسات صيفطتي للمراجعة'
                  : 'آخر قياسات أرسلتها للمراجعة'),
            ),
            for (final entry in asMap(widget.draft['results']).entries)
              Text('${fields[entry.key] ?? entry.key} · ${entry.value}'),
          ]),
        for (final entry in fields.entries)
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: TextField(
              controller: controllers[entry.key],
              keyboardType: const TextInputType.numberWithOptions(
                decimal: true,
              ),
              decoration: InputDecoration(labelText: entry.value),
            ),
          ),
        if (error.isNotEmpty) Semantics(liveRegion: true, child: Text(error)),
        action(
          (widget.client.darija ? 'صيفط القياسات' : 'إرسال القياسات'),
          busy ? null : send,
          primary: true,
        ),
      ],
    ),
  );
}
