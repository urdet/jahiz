import 'dart:async';
import 'dart:convert';

import 'package:flutter/material.dart';
import '../../data/mobile_client.dart';
import 'session_data.dart';
import 'exercise_media.dart';
part 'runner_views.dart';
part 'safety.dart';

enum _Stage {
  preview,
  exercise,
  paused,
  rest,
  stopped,
  signs,
  report,
  review,
  sending,
  done,
  safety,
}

class SessionRunner extends StatefulWidget {
  const SessionRunner({super.key, required this.client, required this.session});
  final MobileClient client;
  final Json session;
  @override
  State<SessionRunner> createState() => _SessionRunnerState();
}

class _SessionRunnerState extends State<SessionRunner>
    with WidgetsBindingObserver {
  void updateView(VoidCallback change) => setState(change);
  MobileClient get client => widget.client;
  late final int account;
  late final SessionRef? ref;
  late Json session;
  Json overview = {}, entered = {}, command = {};
  _Stage stage = _Stage.preview;
  int index = 0, previousMs = 0, generation = 0, reportStep = 0;
  int? effort, pain;
  String? condition;
  bool initialized = false,
      busy = false,
      foreground = true,
      stale = false,
      checking = false,
      lockedByRunner = false,
      ownsCheckpoint = false;
  String error = '', doneText = '', reason = '';
  final watch = Stopwatch();
  Timer? ticker;
  Future<void> saves = Future.value();
  List<Json> get exercises => objects(session['prescription']);
  int get milliseconds => previousMs + watch.elapsedMilliseconds;
  int get seconds => milliseconds ~/ 1000;
  bool get ownAccount => mounted && client.pid == account;
  bool get active => stage == _Stage.exercise;
  String txt(String ar, String ma) => client.darija ? ma : ar;
  Json get rules => object(overview['safety']);
  List<String> get signs =>
      (rules['danger_signs'] as List? ?? []).whereType<String>().toList();
  List<String> get actions =>
      (session['actions'] as List? ?? []).whereType<String>().toList();

  @override
  void initState() {
    super.initState();
    account = client.pid;
    session = widget.session;
    ref = SessionRef.read(session['ref']);
    client.addListener(_onClient);
    WidgetsBinding.instance.addObserver(this);
    unawaited(_load());
  }

  Future<void> _load() async {
    try {
      overview = object(await client.load('overview'));
      final cp = object(await client.load('activeSession'));
      if (!ownAccount) return;
      if (ref?.matches(cp['ref']) == true) {
        ownsCheckpoint = true;
        index = (cp['index'] as int? ?? 0).clamp(
          0,
          exercises.isEmpty ? 0 : exercises.length - 1,
        );
        entered = object(cp['entered']);
        previousMs = cp['ms'] as int? ?? 0;
        condition = cp['condition'];
        effort = cp['effort'];
        pain = cp['pain'];
        reason = cp['reason'] ?? '';
        reportStep = cp['reportStep'] ?? 0;
        command = object(cp['command']);
        final saved = _Stage.values
            .where((s) => s.name == cp['stage'])
            .firstOrNull;
        stage = switch (saved) {
          _Stage.exercise || null => _Stage.paused,
          _ => saved,
        };
        if (stage == _Stage.sending && command.isEmpty) stage = _Stage.paused;
      } else if (cp.isNotEmpty) {
        stale = true;
        error = 'توجد حصة أخرى غير منتهية. ارجع إلى اليوم لمتابعتها.';
      }
      if ((client.safetyLocked || overview['suspended'] == true) &&
          command.isEmpty) {
        stage = _Stage.safety;
      }
    } catch (_) {
      stale = true;
      error = 'تعذّر فتح السجل المحفوظ. ارجع إلى اليوم وأعد المحاولة.';
    }
    if (ownAccount) setState(() => initialized = true);
  }

  Future<void> _persist() {
    if (!ownAccount || ref == null || !ownsCheckpoint) return Future.value();
    final snapshot = jsonDecode(
      jsonEncode({
        'ref': ref!.json,
        'stage': stage.name,
        'index': index,
        'ms': milliseconds,
        'entered': entered,
        'effort': effort,
        'pain': pain,
        'condition': condition,
        'reportStep': reportStep,
        'reason': reason,
        'command': command,
      }),
    );
    saves = saves.catchError((_) {}).then((_) async {
      if (client.pid == account) await client.save('activeSession', snapshot);
    });
    return saves;
  }

  void _saveSoon() {
    unawaited(
      _persist().catchError((_) {
        if (ownAccount) {
          _halt(_Stage.paused);
          setState(
            () => error = 'تعذّر حفظ الحصة على الجهاز. تحقق من مساحة التخزين.',
          );
        }
      }),
    );
  }

  void _onClient() {
    if (!ownAccount || !initialized) return;
    if (client.safetyLocked &&
        !lockedByRunner &&
        stage != _Stage.safety &&
        command.isEmpty) {
      _halt(_Stage.safety);
      _saveSoon();
    } else if (!client.online && active) {
      _halt(_Stage.paused);
      _saveSoon();
      error = 'توقفت الحصة مؤقتًا. يلزم الاتصال للمتابعة.';
    }
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    foreground = state == AppLifecycleState.resumed;
    if (!foreground) {
      generation++;
      if (active) unawaited(_pause());
      unawaited(client.stopSpeech());
    }
  }

  @override
  void dispose() {
    timerStop();
    WidgetsBinding.instance.removeObserver(this);
    client.removeListener(_onClient);
    unawaited(client.stopSpeech());
    super.dispose();
  }

  void timerStop() {
    ticker?.cancel();
    ticker = null;
    watch.stop();
    previousMs += watch.elapsedMilliseconds;
    watch.reset();
  }

  void _halt(_Stage next) {
    generation++;
    timerStop();
    unawaited(client.stopSpeech());
    if (mounted)
      setState(() {
        stage = next;
        error = '';
      });
  }

  Future<void> _run(Future<void> Function() action) async {
    if (busy || !ownAccount) return;
    setState(() {
      busy = true;
      error = '';
    });
    try {
      await action();
    } catch (e) {
      if (ownAccount) setState(() => error = e.toString());
    } finally {
      if (ownAccount) setState(() => busy = false);
    }
  }

  Future<Json?> _fresh(int epoch) async {
    final base = '/platform/mobile/$account';
    final data = object(await client.get('$base/overview'));
    if (!ownAccount || epoch != generation) return null;
    overview = data;
    if (data['suspended'] == true || client.safetyLocked) {
      _halt(_Stage.safety);
      await _persist();
      return null;
    }
    if (data['consent'] != true || rules['nrs_stop'] is! num || signs.isEmpty) {
      throw const FormatException(
        'يلزم التحقق من الموافقة وقواعد السلامة قبل بدء الحصة.',
      );
    }
    final rows = objects(object(await client.get('$base/sessions'))['items']);
    if (!ownAccount || epoch != generation) return null;
    final row = rows
        .expand((r) => [r, ...objects(r['partial_legacy'])])
        .where((r) => ref!.matches(r['ref']))
        .firstOrNull;
    if (row == null)
      throw const FormatException('لم تعد هذه الحصة متاحة. ارجع إلى خطتي.');
    session = row;
    return row;
  }

  Future<void> _start() async {
    if (ref == null || stale || !foreground) return;
    final epoch = generation;
    final eventsPath = '${ref!.path(account)}/events';
    bool pendingEvent() =>
        client.pendingOperations.any((entry) => entry['path'] == eventsPath);
    if (pendingEvent()) {
      await client.retry();
      if (!ownAccount || !foreground || epoch != generation) return;
      if (pendingEvent()) {
        throw const ApiFailure('زامن حالة الحصة قبل المتابعة.');
      }
    }
    final row = await _fresh(epoch);
    if (row == null || !foreground || epoch != generation) return;
    if ((!actions.contains('start') && !actions.contains('resume')) ||
        exercises.isEmpty) {
      throw const FormatException(
        'الحصة غير متاحة للبدء الآن. راجع الموعد والحالة في خطتي.',
      );
    }
    if (row['status'] == 'paused' || row['status'] == 'resting') {
      await client.write('${ref!.path(account)}/events', {'type': 'resume'});
    }
    if (!ownAccount ||
        !foreground ||
        epoch != generation ||
        client.safetyLocked)
      return;
    ownsCheckpoint = true;
    setState(() => stage = _Stage.exercise);
    await _persist();
    if (!ownAccount || epoch != generation || !active) return;
    watch.start();
    var ticks = 0;
    ticker = Timer.periodic(const Duration(seconds: 1), (_) {
      if (!ownAccount || !active) return;
      setState(() {});
      if (++ticks % 5 == 0) _saveSoon();
      if (ticks % 15 == 0 && !checking) unawaited(_verifyWhileActive());
    });
  }

  Future<void> _verifyWhileActive() async {
    final epoch = generation;
    checking = true;
    try {
      final row = await _fresh(epoch);
      if (row != null &&
          active &&
          (row['status'] != 'planned' ||
              !actions.contains('start') && !actions.contains('report'))) {
        _halt(_Stage.paused);
        _saveSoon();
      }
    } catch (_) {
      if (ownAccount && active && epoch == generation) {
        _halt(_Stage.paused);
        _saveSoon();
        setState(() => error = 'تعذّر التحقق من حالة الحصة. توقفت مؤقتًا.');
      }
    } finally {
      checking = false;
    }
  }

  Future<void> _pause() async {
    if (!active) return;
    _halt(_Stage.paused);
    try {
      await _persist();
      if (ownAccount && !client.safetyLocked) {
        await client.write('${ref!.path(account)}/events', {
          'type': 'pause',
        }, queue: true);
      }
    } catch (e) {
      if (ownAccount) setState(() => error = e.toString());
    }
  }

  Future<void> _next() async {
    final ex = exercises[index],
        rest = exercises[index]['rest_seconds'] as int? ?? 0;
    if (index + 1 >= exercises.length) {
      _halt(_Stage.report);
      await _persist();
      return;
    }
    if (rest > 0) {
      _halt(_Stage.rest);
      await _persist();
      if (ownAccount) {
        await client.write('${ref!.path(account)}/events', {
          'type': 'rest',
          'seconds': ex['rest_seconds'],
        }, queue: true);
      }
    } else {
      setState(() => index++);
      await _persist();
    }
  }

  Future<void> _finishRest() async {
    await _start();
    if (ownAccount && active) {
      setState(() => index++);
      await _persist();
    }
  }

  void _stop() {
    if (!ownsCheckpoint || stage == _Stage.sending) return;
    _halt(_Stage.stopped);
    _saveSoon();
  }

  Future<void> _send(String path, Json body, {bool safety = false}) async {
    command = {
      'path': path,
      'body': body,
      'key': operationKey(),
      'safety': safety,
    };
    _halt(_Stage.sending);
    await _persist();
    await _sendCommand();
  }

  Future<void> _sendCommand() async {
    final danger = command['safety'] == true;
    if (danger) {
      lockedByRunner = true;
      await client.lockSafety();
    }
    if (!ownAccount) return;
    final result = object(
      await client.write(
        command['path'],
        object(command['body']),
        idempotencyKey: command['key'],
        queue: true,
        safety: danger,
      ),
    );
    if (!ownAccount) return;
    if (danger || result['suspended'] == true) {
      lockedByRunner = true;
      await client.lockSafety();
      if (!danger) await client.save('lastSafetyReceipt', result);
      if (!ownAccount) return;
      stage = _Stage.safety;
    } else {
      stage = _Stage.done;
    }
    doneText = result['queued'] == true
        ? (client.durable
              ? 'محفوظ على هذا الهاتف. لم يتأكد الإرسال بعد.'
              : 'بانتظار الإرسال. أبقِ هذه الصفحة مفتوحة حتى يتم التأكيد.')
        : 'سُجّل الطلب لدى فريق المتابعة.';
    if (command['path'].toString().endsWith('/report') &&
        result['queued'] != true) {
      doneText = 'سُجّل تقرير الحصة.';
    }
    await saves.catchError((_) {});
    if (!ownAccount) return;
    await client.save('activeSession', null);
    ownsCheckpoint = false;
    command = {};
    if (ownAccount) setState(() {});
  }

  Future<void> _danger({String? sign, int? observedPain}) async {
    final body = <String, dynamic>{
      'session': ref!.json,
      'signs': [?sign],
      if (observedPain != null) 'pain': observedPain,
    };
    await _send('/mobile/$account/danger', body, safety: true);
  }

  Future<void> _report() async {
    final body = <String, dynamic>{
      'elapsed_seconds': seconds,
      'rpe': effort,
      'pain': pain,
      'danger_signs': <String>[],
    };
    if (ref!.source == 'journey') {
      body.addAll({
        'measurements': measuredResults(exercises, entered),
        'condition': condition,
      });
    }
    await _send('${ref!.path(account)}/report', body);
  }

  Future<void> _leave() async {
    if (active) await _pause();
    if (ownsCheckpoint) await _persist();
    if (ownAccount) Navigator.of(context).pop(true);
  }

  @override
  Widget build(BuildContext context) => _view(context);
}
