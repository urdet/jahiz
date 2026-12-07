import 'package:flutter/material.dart';

class EnrollmentForm extends StatefulWidget {
  final Future<void> Function(Map<String, dynamic>) onSubmit;
  final VoidCallback onCancel;
  final bool darija;
  final Future<void> Function(String)? speak;
  const EnrollmentForm({
    super.key,
    required this.onSubmit,
    required this.onCancel,
    this.darija = false,
    this.speak,
  });
  @override
  State<EnrollmentForm> createState() => _EnrollmentState();
}

class _EnrollmentState extends State<EnrollmentForm> {
  static const steps = [
    [('name', 'الاسم الكامل'), ('age', 'العمر'), ('city', 'المدينة')],
    [('email', 'البريد الإلكتروني'), ('password', 'كلمة السر')],
    <(String, String)>[],
    [
      ('objectives', 'هدفك من التحضير'),
      ('mobility', 'كيف تمشي وتصعد الدرج؟'),
      (
        'health_declarations',
        'حالتك الصحية والأدوية والألم. اكتب «لا يوجد» عند الاقتضاء.',
      ),
    ],
  ];
  final form = GlobalKey<FormState>();
  final fields = {
    for (final step in steps)
      for (final (key, _) in step) key: TextEditingController(),
  };
  int index = 0;
  bool consent = false, busy = false, reveal = false;
  String error = '';
  static const digits = '٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹';
  String age(String text) => text.replaceAllMapped(
    RegExp('[$digits]'),
    (m) => (digits.indexOf(m[0]!) % 10).toString(),
  );
  String get heading =>
      ['معلوماتك', 'بيانات الدخول', 'موافقتك', 'كيف يمكننا مساعدتك؟'][index];
  @override
  void dispose() {
    for (final c in fields.values) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> next() async {
    if (index == 2 && !consent) {
      setState(() => error = 'تجب موافقتك قبل إدخال البيانات الصحية.');
      return;
    }
    if (!form.currentState!.validate()) return;
    if (index < 3) {
      setState(() {
        index++;
        error = '';
      });
      return;
    }
    setState(() {
      busy = true;
      error = '';
    });
    String value(String key) => fields[key]!.text.trim();
    try {
      await widget.onSubmit({
        'name': value('name'),
        'age': int.parse(age(value('age'))),
        'city': value('city'),
        'email': value('email'),
        'password': fields['password']!.text,
        'consent': consent,
        'intake': {
          for (final (key, _) in steps.last) key: value(key),
          'source_note': 'تصريح الحاج عند التسجيل',
        },
      });
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Widget field(String key, String label) {
    final personal = index < 3,
        secret = key == 'password',
        mail = key == 'email';
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: TextFormField(
        key: ValueKey(key),
        controller: fields[key],
        enabled: !busy,
        maxLines: personal ? 1 : 3,
        obscureText: secret && !reveal,
        textDirection: secret || mail ? TextDirection.ltr : null,
        keyboardType: mail
            ? TextInputType.emailAddress
            : key == 'age'
            ? TextInputType.number
            : TextInputType.text,
        autofillHints: mail
            ? const [AutofillHints.newUsername]
            : secret
            ? const [AutofillHints.newPassword]
            : null,
        decoration: InputDecoration(
          labelText: label,
          suffixIcon: secret
              ? IconButton(
                  tooltip: reveal ? 'إخفاء كلمة السر' : 'إظهار كلمة السر',
                  icon: Icon(reveal ? Icons.visibility_off : Icons.visibility),
                  onPressed: () => setState(() => reveal = !reveal),
                )
              : null,
        ),
        validator: (raw) {
          final val = raw?.trim() ?? '';
          if (val.isEmpty) return 'أكمل هذه الخانة.';
          if (mail &&
              (val.length > 180 ||
                  !RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(val)))
            return 'راجع البريد الإلكتروني.';
          if (secret && (raw!.length < 12 || raw.length > 200))
            return 'أدخل من 12 إلى 200 حرف.';
          if (key == 'age') {
            final value = int.tryParse(age(val));
            if (value == null || value < 18 || value > 100)
              return 'أدخل العمر بين 18 و100 سنة.';
          }
          if (['name', 'city'].contains(key) &&
              (val.length < 2 || val.length > 100))
            return 'أدخل من حرفين إلى 100 حرف.';
          if (!personal &&
              val.length > (key == 'health_declarations' ? 3000 : 2000))
            return 'اختصر الإجابة.';
          return null;
        },
      ),
    );
  }

  @override
  Widget build(BuildContext context) => Form(
    key: form,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text('الخطوة ${index + 1} من ${steps.length}'),
        Semantics(
          header: true,
          child: Text(heading, style: Theme.of(context).textTheme.titleLarge),
        ),
        Text(
          widget.darija
              ? 'يمكن لشي واحد كتثق فيه يعاونك.'
              : 'يمكن لشخص تثق به مساعدتك.',
        ),
        if (widget.speak != null)
          TextButton.icon(
            onPressed: busy
                ? null
                : () => widget.speak!(
                    [
                      heading,
                      ...steps[index].map((field) => field.$2),
                      if (index == 2)
                        'احفظ معلوماتي وشاركها مع فريق المتابعة بعد موافقتي.',
                    ].join('. '),
                  ),
            icon: const Icon(Icons.volume_up),
            label: const Text('استمع'),
          ),
        const SizedBox(height: 12),
        if (index == 2)
          CheckboxListTile(
            value: consent,
            onChanged: (value) => setState(() => consent = value == true),
            title: const Text(
              'أوافق على حفظ معلوماتي الصحية والبدنية ومشاركتها مع فريق الإشراف والإدارة للمتابعة. يمكنني طلب حذفها.',
            ),
          ),
        for (final (key, label) in steps[index]) field(key, label),
        if (error.isNotEmpty) Semantics(liveRegion: true, child: Text(error)),
        FilledButton(
          onPressed: busy ? null : next,
          child: Text(
            busy
                ? 'جارٍ التسجيل'
                : index == 3
                ? 'إنشاء الحساب'
                : 'التالي',
          ),
        ),
        OutlinedButton(
          onPressed: busy
              ? null
              : index == 0
              ? widget.onCancel
              : () => setState(() {
                  index--;
                  error = '';
                }),
          child: const Text('رجوع'),
        ),
      ],
    ),
  );
}
