import 'dart:math';

typedef Json = Map<String, dynamic>;
Json object(dynamic value) => value is Map ? Json.from(value) : {};
List<Json> objects(dynamic value) =>
    value is List ? value.whereType<Map>().map(Json.from).toList() : [];

class SessionRef {
  final String source;
  final int id;
  const SessionRef(this.source, this.id);
  static SessionRef? read(dynamic value) {
    final map = object(value);
    if (!const {'journey', 'legacy'}.contains(map['source']) ||
        map['id'] is! int ||
        map['id'] <= 0)
      return null;
    return SessionRef(map['source'], map['id']);
  }

  Json get json => {'source': source, 'id': id};
  bool matches(dynamic value) {
    final other = read(value);
    return other?.id == id && other?.source == source;
  }

  String path(int pilgrim) =>
      '${source == 'journey' ? '/platform' : ''}/mobile/$pilgrim/sessions/$id';
}

String operationKey() {
  final random = Random.secure();
  return List.generate(
    16,
    (_) => random.nextInt(256).toRadixString(16).padLeft(2, '0'),
  ).join();
}

const dangerLabels = {
  'chest_pain': 'ألم في الصدر',
  'dizziness': 'دوار',
  'fainting': 'إغماء',
  'unusual_breathlessness': 'ضيق تنفّس غير معتاد',
  'acute_joint_pain': 'ألم حاد في المفاصل',
};
const conditions = {
  'bad': 'شعرت بصعوبة',
  'good': 'كنت بخير',
  'great': 'كنت بحال جيدة جدًا',
};

String normalizeNumber(String input) {
  const digits = '٠١٢٣٤٥٦٧٨٩', eastern = '۰۱۲۳۴۵۶۷۸۹';
  var text = input.trim().replaceAll('٫', '.').replaceAll(',', '.');
  for (var i = 0; i < 10; i++) {
    text = text.replaceAll(digits[i], '$i').replaceAll(eastern[i], '$i');
  }
  return text;
}

String? measurementError(Json field, dynamic value) {
  if (field['mode'] == 'fixed') return null;
  if (value == null || value is String && value.trim().isEmpty) {
    return field['required'] == true ? 'أدخل هذا القياس.' : null;
  }
  switch (field['type']) {
    case 'boolean':
      return value is bool ? null : 'اختر نعم أو لا.';
    case 'text':
      return value is String && value.length <= 4000 ? null : 'اختصر النص.';
    default:
      final n = num.tryParse(normalizeNumber(value.toString()));
      if (n == null || !n.isFinite) return 'أدخل رقمًا صحيحًا.';
      if (field['type'] == 'repetitions' && (n < 0 || n.truncate() != n) ||
          field['type'] == 'timer' && n < 0)
        return 'راجع العدد المدخل.';
      if (field['min'] is num && n < field['min'] ||
          field['max'] is num && n > field['max'])
        return 'القياس خارج المجال المحدد في الوصفة.';
      return null;
  }
}

Json measuredResults(List<Json> prescriptions, Json entered) {
  final results = <String, dynamic>{};
  for (final exercise in prescriptions) {
    final key = exercise['key'].toString();
    final fields = objects(
      object(exercise['exercise_definition'])['measurements'],
    );
    final values = object(entered[key]), exerciseResults = <String, dynamic>{};
    for (final field in fields) {
      final fieldKey = field['key'] as String;
      final value = values[fieldKey];
      if (field['mode'] == 'fixed') continue;
      final error = measurementError(field, value);
      if (error != null) throw FormatException(error);
      if (value == null || value is String && value.trim().isEmpty) continue;
      exerciseResults[fieldKey] = switch (field['type']) {
        'boolean' || 'text' => value,
        _ => num.parse(normalizeNumber(value.toString())),
      };
    }
    if (exerciseResults.isNotEmpty) results[key] = exerciseResults;
  }
  return results;
}

String displayValue(dynamic value) => value == true
    ? 'نعم'
    : value == false
    ? 'لا'
    : value.toString();
String durationLabel(int seconds) => '${seconds ~/ 60} د و ${seconds % 60} ث';
String scheduleLabel(Json session) {
  final raw = session['scheduled_at']?.toString() ?? '';
  if (DateTime.tryParse(raw) == null || raw.length < 16) return '';
  return '${raw.substring(0, 10)} · ${raw.substring(11, 16)}'
      '${session['schedule_timezone'] == null ? '' : '  (${session['schedule_timezone']})'}';
}
