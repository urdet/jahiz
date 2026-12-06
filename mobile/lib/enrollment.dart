import 'package:flutter/material.dart';

class EnrollmentForm extends StatefulWidget {
  final Future<void> Function(Map<String, dynamic>) onSubmit;
  final VoidCallback onCancel;
  const EnrollmentForm({
    super.key,
    required this.onSubmit,
    required this.onCancel,
  });
  @override
  State<EnrollmentForm> createState() => _EnrollmentFormState();
}

class _EnrollmentFormState extends State<EnrollmentForm> {
  final form = GlobalKey<FormState>();
  final fields = <String, String>{};
  bool consent = false, busy = false;
  String error = '';
  Widget field(
    String key,
    String label, {
    bool secret = false,
    bool number = false,
    int lines = 1,
  }) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 10),
    child: TextFormField(
      obscureText: secret,
      maxLines: lines,
      keyboardType: number
          ? TextInputType.number
          : key == 'email'
          ? TextInputType.emailAddress
          : TextInputType.text,
      decoration: InputDecoration(
        labelText: label,
        border: const OutlineInputBorder(),
      ),
      validator: (value) {
        final text = value?.trim() ?? '';
        if (text.isEmpty) return 'عمر هاد الخانة';
        if (key == 'email' &&
            !RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(text)) {
          return 'راجع البريد الإلكتروني';
        }
        if (secret && text.length < 12) {
          return 'كلمة السر خاصها 12 حرف على الأقل';
        }
        if (number &&
            ((int.tryParse(text) ?? 0) < 18 || (int.tryParse(text) ?? 0) > 100)) {
          return 'دخل العمر بين 18 و100 سنة';
        }
        if (['name', 'city'].contains(key) && text.length < 2) {
          return 'دخل حرفين على الأقل';
        }
        return null;
      },
      onSaved: (value) => fields[key] = secret ? value! : value!.trim(),
    ),
  );
  @override
  Widget build(BuildContext context) => Form(
    key: form,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(
          'التسجيل والاستبيان الأولي',
          style: Theme.of(context).textTheme.headlineSmall,
        ),
        const Text(
          'المرافق يقدر يعاونك. المختص غادي يراجع الأجوبة ويختار الفئة المناسبة ليك.',
        ),
        field('name', 'الاسم الكامل'),
        field('age', 'العمر', number: true),
        field('city', 'المدينة'),
        field('email', 'البريد الإلكتروني'),
        field('password', 'كلمة السر', secret: true),
        field('objectives', 'شنو الهدف ديالك من التحضير؟', lines: 2),
        field(
          'mobility',
          'كيفاش كتقدر تمشي وتطلع الدروج؟ واش كتحتاج مساعدة؟',
          lines: 3,
        ),
        field(
          'health_declarations',
          'الأمراض، الأدوية، الألم أو صعوبات صحية (كتب لا يوجد إلا ما كاين والو)',
          lines: 3,
        ),
        CheckboxListTile(
          contentPadding: EdgeInsets.zero,
          value: consent,
          onChanged: busy ? null : (v) => setState(() => consent = v ?? false),
          title: const Text(
            'موافق على حفظ معلوماتي الصحية والبدنية ومشاركتها مع فريق الإشراف والإدارة لأجل المتابعة. نقدر نطلب حذفها.',
          ),
        ),
        if (error.isNotEmpty)
          Text(
            error,
            style: TextStyle(color: Theme.of(context).colorScheme.error),
          ),
        FilledButton(
          onPressed: busy
              ? null
              : () async {
                  if (!form.currentState!.validate()) return;
                  if (!consent) {
                    setState(() => error = 'الموافقة مطلوبة قبل التسجيل');
                    return;
                  }
                  form.currentState!.save();
                  setState(() {
                    busy = true;
                    error = '';
                  });
                  try {
                    await widget.onSubmit({
                      'name': fields['name'],
                      'age': int.parse(fields['age']!),
                      'city': fields['city'],
                      'email': fields['email'],
                      'password': fields['password'],
                      'consent': true,
                      'intake': {
                        'objectives': fields['objectives'],
                        'mobility': fields['mobility'],
                        'health_declarations': fields['health_declarations'],
                        'source_note': 'تصريح الحاج عند التسجيل',
                      },
                    });
                  } catch (e) {
                    if (mounted) setState(() => error = e.toString());
                  } finally {
                    if (mounted) setState(() => busy = false);
                  }
                },
          child: Text(busy ? 'كنسجلو المعلومات…' : 'نسجل ونرسل الاستبيان'),
        ),
        TextButton(
          onPressed: busy ? null : widget.onCancel,
          child: const Text('نرجع للدخول'),
        ),
      ],
    ),
  );
}
