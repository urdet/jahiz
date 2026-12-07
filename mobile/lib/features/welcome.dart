import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../mobile_theme.dart';

const welcomeAcceptanceKey = 'jahiz.welcome.demo-terms.v1';
const _privateStore = MethodChannel('jahiz/private_store');

class FirstRunWelcome extends StatefulWidget {
  const FirstRunWelcome({
    super.key,
    required this.useAndroidStore,
    required this.child,
  });

  final bool useAndroidStore;
  final Widget child;

  @override
  State<FirstRunWelcome> createState() => _FirstRunWelcomeState();
}

class _FirstRunWelcomeState extends State<FirstRunWelcome> {
  late Future<bool> _accepted = _readAcceptance();
  bool _completed = false;

  Future<bool> _readAcceptance() async {
    if (widget.useAndroidStore) {
      return await _privateStore.invokeMethod<String>('read', {
            'scope': welcomeAcceptanceKey,
          }) ==
          'accepted';
    }
    return (await SharedPreferences.getInstance()).getBool(
          welcomeAcceptanceKey,
        ) ??
        false;
  }

  Future<void> _accept() async {
    if (widget.useAndroidStore) {
      await _privateStore.invokeMethod<void>('write', {
        'scope': welcomeAcceptanceKey,
        'data': 'accepted',
      });
    } else {
      final saved = await (await SharedPreferences.getInstance()).setBool(
        welcomeAcceptanceKey,
        true,
      );
      if (!saved) throw StateError('Could not save welcome acceptance');
    }
    if (mounted) setState(() => _completed = true);
  }

  @override
  Widget build(BuildContext context) => _completed
      ? widget.child
      : FutureBuilder<bool>(
          future: _accepted,
          builder: (context, state) {
            if (state.connectionState == ConnectionState.done &&
                state.hasData) {
              return state.data!
                  ? widget.child
                  : WelcomeScreens(onFinish: _accept);
            }
            return Scaffold(
              body: SafeArea(
                child: Center(
                  child: state.hasError
                      ? Padding(
                          padding: const EdgeInsets.all(mobileGutter),
                          child: Column(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              const Text(
                                'تعذّر فتح إعدادات الترحيب على هذا الجهاز.',
                              ),
                              TextButton(
                                onPressed: () => setState(
                                  () => _accepted = _readAcceptance(),
                                ),
                                child: const Text('حاول مرة أخرى'),
                              ),
                            ],
                          ),
                        )
                      : const CircularProgressIndicator(
                          semanticsLabel: 'جارٍ فتح جاهز',
                        ),
                ),
              ),
            );
          },
        );
}

const _slides = [
  (
    heading: 'استعدّ للحج مع جاهز',
    description:
        'يساعدك جاهز على التحضير البدني للحج ومتابعة استعدادك مع فريق الإشراف.',
    image: 'assets/images/welcome-haram.webp',
    alignment: Alignment(0, .42),
    photoLabel: 'الحجاج حول الكعبة في المسجد الحرام',
  ),
  (
    heading: 'تابع برنامجك خطوة بخطوة',
    description:
        'اطّلع على حصصك المقرّرة، وسجّل شعورك بعد التمرين، وتابع رسائل المشرف من التطبيق.',
    image: 'assets/images/welcome-makkah.webp',
    alignment: Alignment(0, .6),
    photoLabel: 'المسجد الحرام وأبراج مكة',
  ),
  (
    heading: 'شروط النسخة التجريبية',
    description:
        'استخدم بيانات اختبار فقط. التطبيق مخصّص للتجربة والتحضير البدني، ولا يغني عن توجيهات مختص صحي.',
    image: 'assets/images/welcome-haram.webp',
    alignment: Alignment(0, .85),
    photoLabel: 'ساحة المسجد الحرام أثناء الطواف',
  ),
];

class WelcomeScreens extends StatefulWidget {
  const WelcomeScreens({
    super.key,
    required this.onFinish,
    this.preview = false,
  });

  final Future<void> Function() onFinish;
  final bool preview;

  static Future<void> replay(BuildContext context) =>
      Navigator.of(context).push<void>(
        MaterialPageRoute(
          builder: (context) => WelcomeScreens(
            preview: true,
            onFinish: () async => Navigator.of(context).pop(),
          ),
        ),
      );

  @override
  State<WelcomeScreens> createState() => _WelcomeScreensState();
}

class _WelcomeScreensState extends State<WelcomeScreens> {
  int _step = 0;
  bool _checked = false;
  bool _saving = false;
  bool _failed = false;

  Future<void> _finish() async {
    setState(() {
      _saving = true;
      _failed = false;
    });
    try {
      await widget.onFinish();
    } catch (_) {
      if (mounted) setState(() => _failed = true);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final slide = _slides[_step];
    final last = _step == _slides.length - 1;
    final type = Theme.of(context).textTheme;
    final localizations = MaterialLocalizations.of(context);
    final current = localizations.formatDecimal(_step + 1);
    final total = localizations.formatDecimal(_slides.length);
    return PopScope(
      canPop: _step == 0 && !_saving,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop && _step > 0 && !_saving) setState(() => _step--);
      },
      child: Scaffold(
        body: SafeArea(
          child: Align(
            alignment: Alignment.topCenter,
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 500),
              child: SingleChildScrollView(
                key: ValueKey(_step),
                padding: const EdgeInsets.fromLTRB(
                  mobileGutter,
                  8,
                  mobileGutter,
                  mobileGutter,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Image.asset(
                          'assets/brand/jahiz-green.png',
                          height: 52,
                          width: 68,
                          semanticLabel: 'جاهز',
                        ),
                        if (widget.preview)
                          IconButton(
                            tooltip: 'إغلاق العرض',
                            onPressed: () => Navigator.of(context).pop(),
                            icon: const Icon(Icons.close),
                          ),
                      ],
                    ),
                    const SizedBox(height: 16),
                    ClipRRect(
                      borderRadius: BorderRadius.circular(mobileCardRadius),
                      child: SizedBox(
                        height:
                            (MediaQuery.sizeOf(context).height *
                                    (last ? .25 : .39))
                                .clamp(144.0, last ? 232.0 : 352.0),
                        child: Image.asset(
                          slide.image,
                          fit: BoxFit.cover,
                          alignment: slide.alignment,
                          semanticLabel: slide.photoLabel,
                        ),
                      ),
                    ),
                    const SizedBox(height: 20),
                    Semantics(
                      liveRegion: true,
                      label: 'الخطوة $current من $total',
                      excludeSemantics: true,
                      child: Row(
                        children: [
                          for (var index = 0; index < _slides.length; index++)
                            Container(
                              width: index == _step ? 28 : 8,
                              height: 8,
                              margin: const EdgeInsetsDirectional.only(end: 6),
                              decoration: BoxDecoration(
                                color: index == _step
                                    ? mobileGreen
                                    : index < _step
                                    ? mobileGold
                                    : mobileSand,
                                borderRadius: BorderRadius.circular(4),
                              ),
                            ),
                          const SizedBox(width: 6),
                          Text(
                            '$current من $total',
                            style: type.bodySmall?.copyWith(color: mobileMuted),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 12),
                    Semantics(
                      header: true,
                      child: Text(
                        slide.heading,
                        style: type.headlineLarge?.copyWith(
                          color: mobileForest,
                        ),
                      ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      slide.description,
                      style: type.bodyLarge?.copyWith(color: mobileMuted),
                    ),
                    if (last) ...[
                      const SizedBox(height: 16),
                      Material(
                        color: mobileSand,
                        borderRadius: BorderRadius.circular(12),
                        child: CheckboxListTile(
                          controlAffinity: ListTileControlAffinity.leading,
                          contentPadding: const EdgeInsetsDirectional.only(
                            start: 4,
                            end: 12,
                          ),
                          title: const Text(
                            'قرأت شروط النسخة التجريبية وأوافق عليها',
                          ),
                          value: _checked,
                          onChanged: _saving
                              ? null
                              : (value) =>
                                    setState(() => _checked = value == true),
                        ),
                      ),
                      if (_failed)
                        Padding(
                          padding: const EdgeInsets.only(top: 8),
                          child: Semantics(
                            liveRegion: true,
                            child: const Text(
                              'تعذّر حفظ الموافقة. حاول مرة أخرى.',
                              style: TextStyle(color: mobileError),
                            ),
                          ),
                        ),
                    ],
                    const SizedBox(height: 24),
                    FilledButton(
                      onPressed: last
                          ? (_checked && !_saving ? _finish : null)
                          : () => setState(() => _step++),
                      child: Text(
                        !last
                            ? 'التالي'
                            : _saving
                            ? 'جارٍ الحفظ…'
                            : widget.preview
                            ? 'إنهاء العرض'
                            : 'أوافق وأبدأ',
                      ),
                    ),
                    if (_step > 0)
                      TextButton(
                        onPressed: _saving
                            ? null
                            : () => setState(() => _step--),
                        child: const Text('السابق'),
                      ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
