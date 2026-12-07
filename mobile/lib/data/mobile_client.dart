import 'dart:async';
import 'dart:convert';
import 'dart:math';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class ApiFailure implements Exception {
  final String message;
  final int? status;
  const ApiFailure(this.message, [this.status]);
  @override
  String toString() => message;
}

class MobileClient extends ChangeNotifier {
  static const originalBase = 'http://192.168.137.1:8000/api';
  final String base;
  final http.Client transport;
  final FlutterTts _tts = FlutterTts();
  static const _store = MethodChannel('jahiz/private_store');
  int _generation = 0;
  int pid = 0;
  String? _token;
  bool online = true;
  bool darija = false;
  bool get authenticated => _token != null;
  final bool memoryOnly;
  bool get durable =>
      !memoryOnly && !kIsWeb && defaultTargetPlatform == TargetPlatform.android;
  bool get safetyLocked =>
      _data['localStop'] == true || _data['overview']?['suspended'] == true;
  Map<String, dynamic> _data = {};
  List<Map<String, dynamic>> get _queue =>
      List<Map<String, dynamic>>.from(_data['outbox'] ?? []);
  int get pendingCount => _queue.length;
  String get _scope => '$base|$pid';
  Future<void> _storageTail = Future.value();
  final Map<String, Future<dynamic>> _sending = {};
  Future<void>? _retrying;
  final Map<String, String> _memory = {};
  MobileClient({String? base, http.Client? transport, this.memoryOnly = false})
    : base =
          (base ??
                  const String.fromEnvironment(
                    'API_URL',
                    defaultValue: kReleaseMode ? '' : originalBase,
                  ))
              .replaceFirst(RegExp(r'/+$'), ''),
      transport = transport ?? http.Client();

  void _check(int generation) {
    if (generation != _generation) {
      throw const ApiFailure('تغيّر الحساب. أعد الدخول.', 401);
    }
  }

  Future<void> initialize() async {
    darija =
        (await SharedPreferences.getInstance()).getBool('jahiz.ui.darija') ??
        false;
    if (!durable) return;
    final raw = await _store.invokeMethod<String>('read', {
      'scope': '$base|signed-in',
    });
    if (raw == null) return;
    final saved = jsonDecode(raw);
    if (saved is! Map || saved['token'] is! String || saved['pid'] is! int) {
      return;
    }
    final jwt = (saved['token'] as String).split('.');
    if (jwt.length != 3) return;
    final expiry = jsonDecode(
      utf8.decode(base64Url.decode(base64Url.normalize(jwt[1]))),
    )['exp'];
    if (expiry is! num ||
        expiry * 1000 <= DateTime.now().millisecondsSinceEpoch) {
      return;
    }
    final scope = '$base|${saved['pid']}';
    final record = await _store.invokeMethod<String>('read', {'scope': scope});
    _data = record == null ? {} : Map<String, dynamic>.from(jsonDecode(record));
    pid = saved['pid'];
    _token = saved['token'];
  }

  Future<void> setDarija(bool value) async {
    darija = value;
    await (await SharedPreferences.getInstance()).setBool(
      'jahiz.ui.darija',
      value,
    );
    notifyListeners();
  }

  int _speechRequest = 0;

  Future<void> speak(String text) async {
    final request = ++_speechRequest;
    try {
      await _tts.stop();
      if (request != _speechRequest) return;
      final languages = darija
          ? ['ar-MA', 'ar', 'ar-SA']
          : ['ar-SA', 'ar', 'ar-MA'];
      String? language;
      for (final candidate in languages) {
        if (await _tts.isLanguageAvailable(candidate) == true) {
          language = candidate;
          break;
        }
        if (request != _speechRequest) return;
      }
      if (language == null) {
        throw const ApiFailure('الصوت العربي غير متاح على هذا الجهاز.');
      }
      if (request != _speechRequest) return;
      await _tts.setLanguage(language);
      await _tts.setSpeechRate(.4);
      if (request == _speechRequest) await _tts.speak(text);
    } on ApiFailure {
      rethrow;
    } catch (_) {
      throw const ApiFailure('تعذّر تشغيل الصوت على هذا الجهاز.');
    }
  }

  Future<void> stopSpeech() async {
    _speechRequest++;
    try {
      await _tts.stop();
    } catch (_) {
      /* Voice engine unavailable. */
    }
  }

  Future<void> authenticate(String path, Map<String, dynamic> body) async {
    final generation = ++_generation;
    final result = await _request(path, 'POST', body, generation);
    _check(generation);
    pid = result['pilgrim_id'] as int;
    final scope = _scope;
    try {
      await _storageTail;
      final raw = durable
          ? await _store.invokeMethod<String>('read', {'scope': scope})
          : _memory[scope];
      _check(generation);
      _data = raw == null ? {} : Map<String, dynamic>.from(jsonDecode(raw));
      _token = result['access_token'] as String;
      await _importLegacy(generation);
      if (durable) {
        await _store.invokeMethod<void>('write', {
          'scope': '$base|signed-in',
          'data': jsonEncode({'pid': pid, 'token': _token}),
        });
      }
      _check(generation);
    } catch (_) {
      if (generation == _generation) await signOut();
      rethrow;
    }
  }

  Future<void> _importLegacy(int generation) async {
    if (base != originalBase || !durable) return;
    final prefs = await SharedPreferences.getInstance();
    _check(generation);
    final prefix = 'jahiz.$pid.';
    final pending = prefs.getString('${prefix}pending');
    final danger = prefs.getString('${prefix}danger');
    final stop = prefs.getBool('${prefix}localStopped') == true;
    if (danger != null || pending != null || stop) {
      await _change((data) {
        if (stop || danger != null) data['localStop'] = true;
        final queue = List<Map<String, dynamic>>.from(data['outbox'] ?? []);
        void import(String key, String path, dynamic body, bool safety) {
          if (!queue.any((e) => e['key'] == key)) {
            queue.add({
              'key': key,
              'path': path,
              'body': body,
              'method': 'POST',
              'safety': safety,
              'legacy': true,
            });
          }
        }

        if (danger != null) {
          import(
            'legacy-danger-$pid',
            '/mobile/$pid/danger',
            jsonDecode(danger),
            true,
          );
        }
        if (pending != null) {
          final item = jsonDecode(pending);
          import(
            'legacy-report-$pid-${item['sid']}',
            '/mobile/$pid/sessions/${item['sid']}/report',
            item['body'],
            false,
          );
        }
        data['outbox'] = queue;
      });
      _check(generation);
      for (final key in ['pending', 'danger', 'localStopped']) {
        await prefs.remove('$prefix$key');
      }
    }
    await prefs.remove('${prefix}profile');
  }

  Future<void> signOut() async {
    _generation++;
    _token = null;
    pid = 0;
    _data = {};
    _sending.clear();
    _retrying = null;
    unawaited(stopSpeech());
    notifyListeners();
    if (durable) {
      await _store.invokeMethod<void>('write', {
        'scope': '$base|signed-in',
        'data': '{}',
      });
    }
  }

  Future<void> _change(void Function(Map<String, dynamic>) change) {
    final generation = _generation, scope = _scope;
    final job = _storageTail.then((_) async {
      _check(generation);
      if (!authenticated) throw const ApiFailure('يرجى دخول الحساب.', 401);
      final next = Map<String, dynamic>.from(_data);
      change(next);
      final encoded = jsonEncode(next);
      if (durable) {
        await _store.invokeMethod<void>('write', {
          'scope': scope,
          'data': encoded,
        });
      } else {
        _memory[scope] = encoded;
      }
      _check(generation);
      _data = next;
      notifyListeners();
    });
    _storageTail = job.catchError((Object _) {});
    return job;
  }

  Future<dynamic> load(String key) async {
    await _storageTail;
    return _data[key] == null ? null : jsonDecode(jsonEncode(_data[key]));
  }

  Future<void> save(String key, dynamic value) => _change((data) {
    if (value == null) {
      data.remove(key);
    } else {
      data[key] = value;
    }
  });

  List<Map<String, dynamic>> get pendingOperations =>
      List<Map<String, dynamic>>.from(jsonDecode(jsonEncode(_queue)));

  Future<void> reviewPending(String key, {bool discard = false}) async {
    final command = _queue.where((e) => e['key'] == key).firstOrNull;
    if (command == null) return;
    if (discard) {
      if (command['safety'] == true || command['error'] == null) {
        throw const ApiFailure('تجب مزامنة هذه العملية.');
      }
      await _change((data) {
        data['outbox'] = [
          for (final e in _queue)
            if (e['key'] != key) e,
        ];
      });
      return;
    }
    await _send(command);
  }

  Future<void> lockSafety() => save('localStop', true);

  Future<dynamic> _request(
    String path,
    String method,
    Map<String, dynamic>? body,
    int generation, {
    String? key,
  }) async {
    _check(generation);
    final origin = Uri.tryParse(base);
    if (origin == null ||
        !origin.hasAuthority ||
        !['https', 'http'].contains(origin.scheme) ||
        (kReleaseMode && origin.scheme != 'https')) {
      throw const ApiFailure(
        'عنوان خدمة جاهز غير مضبوط. تواصل مع فريق المتابعة.',
      );
    }
    if (!path.startsWith('/') || path.startsWith('//')) {
      throw ArgumentError('Invalid API path');
    }
    final request = http.Request(method, Uri.parse('$base$path'));
    request.headers.addAll({
      'Accept': 'application/json',
      if (_token != null) 'Authorization': 'Bearer $_token',
      if (key != null) 'Idempotency-Key': key,
    });
    if (body != null) {
      request.headers['Content-Type'] = 'application/json';
      request.body = jsonEncode(body);
    }
    http.Response response;
    try {
      response = await transport
          .send(request)
          .then(http.Response.fromStream)
          .timeout(const Duration(seconds: 12));
    } catch (_) {
      _check(generation);
      if (online) {
        online = false;
        notifyListeners();
      }
      throw const ApiFailure(
        'تعذّر الاتصال. تحقق من الإنترنت ثم أعد المحاولة.',
      );
    }
    _check(generation);
    if (!online) {
      online = true;
      notifyListeners();
    }
    dynamic result;
    if (response.bodyBytes.isNotEmpty) {
      try {
        result = jsonDecode(utf8.decode(response.bodyBytes));
      } on FormatException {
        if (response.statusCode < 400) {
          throw const ApiFailure('وصل رد غير مكتمل. أعد المحاولة.', 502);
        }
      }
    }
    if (response.statusCode >= 400) {
      final code = response.statusCode;
      if (code == 401 && authenticated) await signOut();
      final message = switch (code) {
        401 => 'تحقق من بيانات الدخول أو سجّل الدخول مجددًا.',
        403 => 'لا تملك صلاحية هذا الإجراء.',
        404 => 'لم تعد هذه المعلومة متاحة.',
        409 => 'تغيّرت المعلومات. حدّث الصفحة وراجع إجابتك.',
        422 => 'راجع القيم المطلوبة ثم أعد الإرسال.',
        _ => 'تعذّر إتمام الطلب. أعد المحاولة.',
      };
      final detail = result is Map ? result['detail'] : null;
      final fields = detail is List
          ? detail
                .whereType<Map>()
                .map((e) => (e['loc'] as List?)?.lastOrNull)
                .whereType<String>()
                .join('، ')
          : '';
      throw ApiFailure(fields.isEmpty ? message : '$message ($fields)', code);
    }
    return result ?? <String, dynamic>{};
  }

  Future<dynamic> get(String path) async {
    final result = await _request(path, 'GET', null, _generation);
    if (path == '/platform/mobile/$pid/overview') {
      await _change((data) {
        data['overview'] = result;
        if (result['suspended'] == true) data['localStop'] = true;
      });
    }
    return result;
  }

  Future<dynamic> write(
    String path,
    Map<String, dynamic> body, {
    String method = 'POST',
    bool queue = false,
    bool safety = false,
    String? idempotencyKey,
  }) async {
    if (!queue) {
      return _request(path, method, body, _generation, key: idempotencyKey);
    }
    final identical = _queue
        .where(
          (entry) =>
              entry['path'] == path &&
              entry['method'] == method &&
              jsonEncode(entry['body']) == jsonEncode(body),
        )
        .firstOrNull;
    final key =
        idempotencyKey ??
        identical?['key'] as String? ??
        List.generate(
          16,
          (_) => Random.secure().nextInt(256).toRadixString(16).padLeft(2, '0'),
        ).join();
    final command = {
      'key': key,
      'path': path,
      'body': body,
      'method': method,
      'safety': safety,
    };
    await _change((data) {
      final list = List<Map<String, dynamic>>.from(data['outbox'] ?? []);
      if (!list.any((e) => e['key'] == key)) {
        list.add(command);
        if (path.endsWith('/danger'))
          data['lastSafetyReceipt'] = {'queued': true};
      }
      data['outbox'] = list;
    });
    final prior = _queue.takeWhile((e) => e['key'] != key);
    if (!safety &&
        prior.any(
          (e) =>
              e['path'] == path ||
              _sessionScope(e) == _sessionScope(command) &&
                  _sessionScope(e) != null,
        )) {
      return {'queued': true};
    }
    return _send(command);
  }

  String? _sessionScope(Map<String, dynamic> e) =>
      RegExp(r'^.*/sessions/\d+/').firstMatch(e['path'] as String)?.group(0);

  Future<dynamic> _send(Map<String, dynamic> command) {
    final key = command['key'] as String, generation = _generation;
    return _sending.putIfAbsent(
      key,
      () => _sendOnce(command, generation).whenComplete(() {
        if (generation == _generation) _sending.remove(key);
      }),
    );
  }

  Future<dynamic> _sendOnce(
    Map<String, dynamic> command,
    int generation,
  ) async {
    final key = command['key'] as String, path = command['path'] as String;
    final body = Map<String, dynamic>.from(command['body']);
    dynamic result;
    try {
      if (safetyLocked &&
          path.endsWith('/events') &&
          body['type'] == 'resume') {
        result = {'superseded': true};
      } else {
        result = await _request(
          path,
          command['method'],
          body,
          generation,
          key: key,
        );
      }
    } on ApiFailure catch (e) {
      if (e.status == 401) rethrow;
      if (e.status == null || e.status! >= 500) return {'queued': true};
      if (command['legacy'] == true &&
          e.status == 409 &&
          path.endsWith('/report')) {
        final legacy = await get('/mobile/$pid');
        final sid = int.tryParse(path.split('/').reversed.elementAt(1));
        final matched = (legacy['reports'] as List).whereType<Map>().any(
          (r) =>
              r['session_id'] == sid &&
              body.entries.every(
                (entry) => jsonEncode(r[entry.key]) == jsonEncode(entry.value),
              ),
        );
        if (matched) result = {'reconciled': true};
      }
      if (result == null) {
        await _change((data) {
          data['outbox'] = [
            for (final e in _queue)
              if (e['key'] == key)
                {...e, 'error': e['error'] ?? 'تحتاج العملية إلى المراجعة.'}
              else
                e,
          ];
        });
        rethrow;
      }
    }
    _check(generation);
    await _change((data) {
      data['outbox'] = [
        for (final e in _queue)
          if (e['key'] != key) e,
      ];
      if (result is Map && result['suspended'] == true) {
        data['localStop'] = true;
      }
      if (path.endsWith('/danger') && result is Map) {
        data['lastSafetyReceipt'] = result;
      }
    });
    return result;
  }

  Future<void> retry() {
    final generation = _generation;
    return _retrying ??= _retry(generation).whenComplete(() {
      if (_generation == generation) _retrying = null;
    });
  }

  Future<void> _retry(int generation) async {
    final items = _queue;
    final blocked = <String>{};
    for (final command in [
      ...items.where((e) => e['safety'] == true),
      ...items.where((e) => e['safety'] != true),
    ]) {
      _check(generation);
      final route = _sessionScope(command) ?? command['path'] as String;
      if (command['error'] != null) {
        blocked.add(route);
        continue;
      }
      if (blocked.contains(route) && command['safety'] != true) continue;
      try {
        final response = await _send(command);
        if (response is Map && response['queued'] == true) break;
      } on ApiFailure catch (e) {
        if (e.status == 401) rethrow;
        blocked.add(route);
      }
    }
  }
}
