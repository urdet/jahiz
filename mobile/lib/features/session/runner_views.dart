part of 'runner.dart';

extension _RunnerViews on _SessionRunnerState {
  Widget _action(
    String label,
    Future<void> Function() action, {
    bool outline = false,
  }) {
    final tap = busy ? null : () => _run(action);
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: outline
          ? OutlinedButton(onPressed: tap, child: Text(label))
          : FilledButton(onPressed: tap, child: Text(label)),
    );
  }

  Widget _heading(String title) => Semantics(
    header: true,
    child: Text(title, style: Theme.of(context).textTheme.headlineMedium),
  );
  Widget _listen(String text) => TextButton.icon(
    onPressed: () => client.speak(text),
    icon: const Icon(Icons.volume_up_outlined),
    label: Text(txt('استمع للتعليمات', 'سمع التعليمات')),
  );
  Widget _view(BuildContext context) {
    final title = switch (stage) {
      _Stage.preview => 'تفاصيل الحصة',
      _Stage.exercise => 'حصتي',
      _Stage.paused => 'الحصة متوقفة مؤقتًا',
      _Stage.rest => 'وقت الراحة',
      _Stage.stopped => 'توقفت الحصة',
      _Stage.signs => 'علامة خطر',
      _Stage.report => 'تقرير الحصة',
      _Stage.review => 'مراجعة التقرير',
      _Stage.sending => 'إرسال الطلب',
      _Stage.done => 'حصتي',
      _Stage.safety => 'توقف الآن',
    };
    final canPop = !busy && !active && stage != _Stage.rest;
    final showStop = {
      _Stage.exercise,
      _Stage.paused,
      _Stage.rest,
      _Stage.report,
      _Stage.review,
    }.contains(stage);
    return PopScope(
      canPop: canPop,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && !busy) unawaited(_leave());
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(title),
          leading: BackButton(onPressed: busy ? null : _leave),
        ),
        bottomNavigationBar: showStop
            ? SafeArea(
                top: false,
                minimum: const EdgeInsets.fromLTRB(16, 8, 16, 8),
                child: FilledButton.icon(
                  onPressed: _stop,
                  icon: const Icon(Icons.front_hand),
                  style: FilledButton.styleFrom(
                    backgroundColor: const Color(0xffb42318),
                    foregroundColor: Colors.white,
                    minimumSize: const Size.fromHeight(56),
                  ),
                  label: Text(txt('توقف', 'حبس')),
                ),
              )
            : null,
        body: !initialized
            ? const Center(child: CircularProgressIndicator())
            : ListView(
                key: ValueKey('${stage.name}-$index-$reportStep'),
                padding: const EdgeInsets.all(20),
                children: [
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
                  if (busy) const LinearProgressIndicator(),
                  ...switch (stage) {
                    _Stage.preview => _preview(),
                    _Stage.exercise => _exercise(),
                    _Stage.paused => [
                      _heading(txt('الحصة متوقفة مؤقتًا', 'الحصة محبوسة دابا')),
                      Text('الوقت المسجل: ${durationLabel(seconds)}'),
                      _action(txt('متابعة الحصة', 'كمّل الحصة'), _start),
                      _action(
                        txt('العودة إلى اليوم', 'رجع لليوم'),
                        _leave,
                        outline: true,
                      ),
                    ],
                    _Stage.rest => [
                      _heading(txt('وقت الراحة', 'وقت ترتاح')),
                      Text(
                        'الراحة المحددة: ${durationLabel(exercises[index]['rest_seconds'] ?? 0)}',
                      ),
                      Text(
                        txt(
                          'ابدأ التمرين التالي عندما تكون مستعدًا.',
                          'بدا التمرين اللي من بعد ملي تكون واجد.',
                        ),
                      ),
                      _action(
                        txt(
                          'متابعة إلى التمرين التالي',
                          'دوز للتمرين اللي من بعد',
                        ),
                        _finishRest,
                      ),
                    ],
                    _Stage.stopped => _stopChoices(),
                    _Stage.signs => _signs(),
                    _Stage.report => _reportFields(),
                    _Stage.review => _review(),
                    _Stage.sending => [
                      Text(
                        command['safety'] == true
                            ? 'أوقف الحركة واطلب المساعدة من شخص قريب. يجري تسجيل التنبيه.'
                            : 'بانتظار تأكيد الإرسال.',
                      ),
                      if (!busy && command.isNotEmpty)
                        _action(
                          txt('إعادة المحاولة', 'عاود المحاولة'),
                          _sendCommand,
                        ),
                    ],
                    _Stage.done => [
                      _heading(doneText),
                      _action(txt('العودة إلى اليوم', 'رجع لليوم'), _leave),
                    ],
                    _Stage.safety => [SafetyContent(client: client)],
                  },
                ],
              ),
      ),
    );
  }

  List<Widget> _preview() {
    return [
      _heading(session['name']?.toString() ?? 'حصتي'),
      Text(scheduleLabel(session)),
      for (final ex in exercises) ...[
        const Divider(height: 32),
        Text(
          ex['name']?.toString() ?? '',
          style: Theme.of(context).textTheme.titleLarge,
        ),
        if (_instruction(ex).isNotEmpty) Text(_instruction(ex)),
        ..._targets(ex),
      ],
      if (objects(session['partial_legacy']).isNotEmpty)
        const Text(
          'بدأ تسجيل هذه الحصة على النسخة السابقة. افتح التمرين المتبقي من خطتي.',
        ),
      if (ref != null &&
          !stale &&
          (actions.contains('start') || actions.contains('resume')))
        _action(txt('ابدأ الحصة', 'بدا الحصة'), _start)
      else if (!stale)
        Text(_unavailable(session)),
    ];
  }

  String _unavailable(Json row) {
    if (row['missed'] == true)
      return 'فات موعد الحصة. يمكنك التواصل مع فريق المتابعة.';
    return switch (row['status']) {
      'completed' => 'اكتملت هذه الحصة.',
      'interrupted' || 'stopped' => 'توقفت هذه الحصة.',
      _ => 'الحصة غير متاحة الآن. راجع موعدها في خطتي.',
    };
  }

  String _instruction(Json ex) {
    final specific = ex['instructions']?.toString().trim() ?? '';
    final standard =
        object(ex['exercise_definition'])['instructions']?.toString().trim() ??
        '';
    return {
      if (specific.isNotEmpty) specific,
      if (standard.isNotEmpty) standard,
    }.join('\n');
  }

  List<Widget> _targets(Json ex) {
    final parameters = object(ex['parameters']);
    final fields = objects(object(ex['exercise_definition'])['measurements']);
    return [
      for (final field in fields)
        if (parameters.containsKey(field['key']) || field['mode'] == 'fixed')
          Text(
            '${field['label']} (الهدف): ${displayValue(parameters[field['key']] ?? field['value'])} ${field['unit'] ?? ''}',
          ),
    ];
  }

  List<Widget> _exercise() {
    final ex = exercises[index], definition = object(ex['exercise_definition']);
    final instructions = _instruction(ex);
    final safety = definition['safety_instructions']?.toString().trim() ?? '';
    return [
      Text('التمرين ${index + 1} من ${exercises.length}'),
      _heading(ex['name']?.toString() ?? 'التمرين'),
      if (instructions.isNotEmpty) Text(instructions),
      ..._targets(ex),
      if (safety.isNotEmpty) Text(safety),
      if (instructions.isNotEmpty || safety.isNotEmpty)
        _listen([instructions, safety].join(' ')),
      for (final (i, media) in objects(definition['media']).indexed)
        ExerciseMedia(
          key: ValueKey('${ex['key']}-$i'),
          item: media,
          origin: client.base,
          beforeExternal: _pause,
        ),
      const Divider(height: 32),
      Text('الوقت المنقضي في الحركة: ${durationLabel(seconds)}'),
      _action(txt('إيقاف مؤقت', 'حبس شوية'), _pause, outline: true),
      _action(
        index + 1 == exercises.length ? 'انتهيت من التمارين' : 'التالي',
        _next,
      ),
    ];
  }

  List<Widget> _stopChoices() => [
    _heading(txt('توقفت الحصة', 'الحصة تحبسات')),
    Text(
      txt(
        'إذا احتجت مساعدة عاجلة، اطلبها من شخص قريب الآن.',
        'إلى احتجتي المساعدة دابا، طلبها من شي واحد قريب ليك.',
      ),
    ),
    _action(txt('شعرت بعلامة خطر', 'حسّيت بعلامة خطر'), () async {
      _halt(_Stage.signs);
      await _persist();
    }),
    _action(txt('أحتاج مساعدة', 'محتاج المساعدة'), () async {
      await Navigator.of(
        context,
      ).push(MaterialPageRoute(builder: (_) => _HelpRequest(client: client)));
    }, outline: true),
    TextFormField(
      initialValue: reason,
      maxLength: 2000,
      decoration: const InputDecoration(labelText: 'سبب إنهاء الحصة (اختياري)'),
      onChanged: (v) {
        reason = v;
        _saveSoon();
      },
    ),
    _action(
      'إنهاء الحصة',
      () => _send('${ref!.path(account)}/events', {
        'type': 'interrupt',
        'reason': reason,
      }),
      outline: true,
    ),
  ];
  List<Widget> _signs() => [
    _heading(txt('ماذا شعرت؟', 'بآش حسّيتي؟')),
    Text(
      txt(
        'اطلب مساعدة من شخص قريب الآن.',
        'طلب المساعدة من شي واحد قريب ليك دابا.',
      ),
    ),
    for (final sign in signs)
      if (dangerLabels.containsKey(sign))
        _action(dangerLabels[sign]!, () => _danger(sign: sign), outline: true),
    if (!signs.any(dangerLabels.containsKey))
      const Text('تعذّر تحميل العلامات. اطلب مساعدة قريبة.'),
    _action(txt('العودة إلى خيارات التوقف', 'رجع لاختيارات التوقف'), () async {
      _halt(_Stage.stopped);
      await _persist();
    }, outline: true),
  ];

  Future<void> _score(bool isPain, int value) async {
    updateView(() {
      if (isPain) {
        pain = value;
      } else {
        effort = value;
      }
    });
    final threshold = rules['nrs_stop'];
    if (isPain && (threshold is! num || value >= threshold)) {
      await _danger(observedPain: value);
      return;
    }
    await _persist();
  }

  List<Widget> _scale(bool isPain) {
    final value = isPain ? pain : effort;
    final name = isPain ? 'الألم' : 'الجهد';
    return [
      _heading(
        isPain
            ? txt('ما شدة الألم؟', 'شحال كيوجعك؟')
            : txt('ما مقدار الجهد الذي بذلته؟', 'شحال من مجهود درتي؟'),
      ),
      Text(isPain ? '٠ بلا ألم · ١٠ أشد ألم' : '٠ بلا جهد · ١٠ أقصى جهد'),
      _listen(
        isPain
            ? 'اختر شدة الألم من صفر إلى عشرة.'
            : 'اختر مقدار الجهد من صفر إلى عشرة.',
      ),
      Wrap(
        spacing: 8,
        runSpacing: 8,
        children: [
          for (var n = 0; n <= 10; n++)
            Semantics(
              label: '$name $n من عشرة',
              selected: value == n,
              child: ChoiceChip(
                label: Text('$n'),
                selected: value == n,
                materialTapTargetSize: MaterialTapTargetSize.padded,
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 14,
                ),
                onSelected: busy ? null : (_) => _run(() => _score(isPain, n)),
              ),
            ),
        ],
      ),
      if (value != null) Text('اخترت $value من ١٠'),
    ];
  }

  void _step(int next) {
    updateView(() {
      reportStep = next;
      error = '';
    });
    _saveSoon();
  }

  List<Widget> _reportFields() {
    final legacy = ref!.source == 'legacy';
    final first = legacy ? 1 : 0;
    if (legacy && reportStep == 0) reportStep = 1;
    final entries = exercises
        .where(
          (ex) => objects(
            object(ex['exercise_definition'])['measurements'],
          ).any((f) => f['mode'] != 'fixed'),
        )
        .toList();
    final hasFields = !legacy && entries.isNotEmpty;
    final count = (hasFields ? 4 : 3) - first;
    final last = hasFields ? 3 : 2;
    return [
      Text('الخطوة ${reportStep + 1 - first} من $count'),
      if (reportStep == 0) ...[
        _heading(txt('كيف شعرت أثناء الحصة؟', 'كيفاش حسّيتي فالحصة؟')),
        for (final c in conditions.entries)
          RadioListTile<String>(
            value: c.key,
            groupValue: condition,
            title: Text(c.value),
            onChanged: busy
                ? null
                : (v) {
                    updateView(() => condition = v);
                    _saveSoon();
                  },
          ),
      ] else if (reportStep == 1)
        ..._scale(false)
      else if (reportStep == 2)
        ..._scale(true)
      else
        for (final ex in entries) ..._measurementFields(ex),
      if (reportStep > first)
        _action(
          txt('السابق', 'رجع'),
          () async => _step(reportStep - 1),
          outline: true,
        ),
      _action(
        reportStep == last
            ? txt('مراجعة التقرير', 'راجع التقرير')
            : txt('التالي', 'كمّل'),
        () async {
          if (reportStep == 0 && condition == null ||
              reportStep == 1 && effort == null ||
              reportStep == 2 && pain == null) {
            updateView(() => error = 'اختر إجابة قبل المتابعة.');
            return;
          }
          if (reportStep < last) {
            _step(reportStep + 1);
            return;
          }
          if (hasFields) {
            for (final ex in entries) {
              final values = object(entered[ex['key']]);
              for (final f in objects(
                object(ex['exercise_definition'])['measurements'],
              )) {
                final issue = measurementError(f, values[f['key']]);
                if (issue != null) {
                  updateView(
                    () => error = '${ex['name']} · ${f['label']}: $issue',
                  );
                  return;
                }
              }
            }
          }
          _halt(_Stage.review);
          await _persist();
        },
      ),
    ];
  }

  List<Widget> _measurementFields(Json exercise) {
    final key = exercise['key'].toString();
    final fields = objects(
      object(exercise['exercise_definition'])['measurements'],
    );
    final values = object(entered[key]);
    entered[key] = values;
    void changed(String field, dynamic v) {
      updateView(() => values[field] = v);
      entered[key] = values;
      _saveSoon();
    }

    return [
      _heading(exercise['name'] ?? 'القياسات'),
      for (final f in fields.where((f) => f['mode'] != 'fixed')) ...[
        const SizedBox(height: 12),
        if (f['type'] == 'boolean') ...[
          Text(_fieldLabel(f)),
          Wrap(
            spacing: 8,
            children: [
              for (final b in [true, false])
                ChoiceChip(
                  label: Text(displayValue(b)),
                  selected: values[f['key']] == b,
                  onSelected: (_) => changed(f['key'], b),
                ),
            ],
          ),
        ] else
          TextFormField(
            key: ValueKey('$key-${f['key']}'),
            initialValue: values[f['key']]?.toString(),
            keyboardType: f['type'] == 'text'
                ? TextInputType.text
                : const TextInputType.numberWithOptions(
                    decimal: true,
                    signed: true,
                  ),
            decoration: InputDecoration(labelText: _fieldLabel(f)),
            onChanged: (v) => changed(f['key'], v),
          ),
      ],
    ];
  }

  String _fieldLabel(Json f) => [
    f['label'],
    if (f['unit']?.toString().isNotEmpty == true) f['unit'],
    f['required'] == true ? 'مطلوب' : 'اختياري',
  ].join(' · ');
  List<Widget> _review() => [
    _heading(txt('راجع ما سجلته', 'راجع داكشي اللي سجلتي')),
    if (condition != null) Text('الحالة: ${conditions[condition]}'),
    Text('الجهد: $effort من ١٠'),
    Text('الألم: $pain من ١٠'),
    Text('الوقت المنقضي: ${durationLabel(seconds)}'),
    for (final ex in exercises)
      for (final f in objects(
        object(ex['exercise_definition'])['measurements'],
      ))
        if (object(entered[ex['key']])[f['key']] != null &&
            object(entered[ex['key']])[f['key']] != '')
          Text(
            '${ex['name']} · ${f['label']}: ${displayValue(object(entered[ex['key']])[f['key']])} ${f['unit']}',
          ),
    _action('تأكيد وإرسال التقرير', _report),
    _action('تعديل الإجابات', () async {
      _halt(_Stage.report);
      await _persist();
    }, outline: true),
  ];
}
