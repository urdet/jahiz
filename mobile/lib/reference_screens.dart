part of 'main.dart';

extension _ReferenceScreens on _PilgrimHomeState {
  List get sessions => profile?['sessions'] as List? ?? [];
  List get reports => profile?['reports'] as List? ?? [];
  List get assessments => profile?['assessments'] as List? ?? [];
  Map get baseline =>
      assessments.where((a) => a['phase'] == 'T0').lastOrNull?['results']
          as Map? ??
      {};
  Map get followup =>
      assessments.where((a) => a['phase'] == 'T1').lastOrNull?['results']
          as Map? ??
      {};
  int get totalDays =>
      ((profile?['cohort']?['weeks'] as int? ?? 2) * 7).clamp(1, 28);
  int get programmeDay {
    if (profile?['programme_day'] is int) {
      return (profile!['programme_day'] as int).clamp(1, totalDays);
    }
    final created = DateTime.tryParse(profile?['created_at']?.toString() ?? '');
    if (created == null) return 1;
    return (DateTime.now().difference(created.toLocal()).inDays + 1).clamp(
      1,
      totalDays,
    );
  }

  int get painStop => (profile?['safety']?['nrs_stop'] as num? ?? 4).toInt();
  String get supervisorName =>
      (profile?['cohort']?['supervisors'] as List?)?.firstOrNull?['name']
          ?.toString() ??
      'المشرف';
  bool get hasPending =>
      prefs?.getString('jahiz.$pilgrimId.pending') != null ||
      prefs?.getString('jahiz.$pilgrimId.danger') != null;

  Widget referenceBuild(BuildContext context) => PopScope(
    canPop: ['welcome', 'login'].contains(screen),
    onPopInvokedWithResult: (didPop, result) {
      if (!didPop) {
        if (screen == 'session') update(() => paused = true);
        go(api.token == null ? 'welcome' : 'home');
      }
    },
    child: switch (screen) {
      'welcome' || 'consent' => welcomeScreen(),
      'login' => loginScreen(),
      'register' => registrationScreen(),
      'home' || 'week' => programmeScreen(),
      'profile' => assessmentScreen(),
      'session' => exerciseScreen(),
      'effort' || 'pain' => reportScreen(),
      'progress' => progressScreen(),
      'checkin' => hajjScreen(),
      'alert' => safetyScreen(),
      'danger' => dangerScreen(),
      _ => statusScreen(),
    },
  );

  Widget text(
    String value, {
    double size = 17,
    bool bold = false,
    Color color = refGreen,
    TextAlign? align,
  }) => Text(
    value,
    style: refType(size, bold: bold, color: color),
    textAlign: align,
  );

  Widget gap([double height = 14]) => SizedBox(height: height);

  Widget topControls({
    bool dark = false,
    String? explanation,
    bool back = true,
  }) => Row(
    textDirection: TextDirection.ltr,
    children: [
      RefAudio(
        onDark: dark,
        onTap: () =>
            speak(explanation ?? 'جاهز معاك خطوة بخطوة. اختار الزر باش تكمل.'),
      ),
      const Spacer(),
      if (back)
        RefBack(
          onDark: dark,
          onTap: () => go(api.token == null ? 'welcome' : 'home'),
        ),
    ],
  );

  Widget header(
    String title, {
    String? subtitle,
    String? explanation,
    bool back = false,
    Widget? trailing,
  }) => PatternField(
    child: Padding(
      padding: const EdgeInsets.fromLTRB(22, 18, 22, 20),
      child: back
          ? Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                topControls(dark: true, explanation: explanation ?? title),
                if (subtitle != null) text(subtitle, size: 16, color: refGold),
                text(title, size: 34, bold: true, color: Colors.white),
              ],
            )
          : Stack(
              children: [
                Positioned(
                  top: 0,
                  left: 0,
                  child: RefAudio(onTap: () => speak(explanation ?? title)),
                ),
                Padding(
                  padding: EdgeInsets.only(
                    top: screen == 'checkin' ? 38 : 14,
                    left: 58,
                  ),
                  child: InkWell(
                    onTap: ['home', 'week'].contains(screen)
                        ? () => go('profile')
                        : null,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        if (subtitle != null)
                          text(subtitle, size: 16, color: refGold),
                        text(title, size: 34, bold: true, color: Colors.white),
                      ],
                    ),
                  ),
                ),
                if (trailing != null)
                  Positioned(top: 0, right: 0, child: trailing),
              ],
            ),
    ),
  );

  Widget feedback() => Column(
    children: [
      if (busy) const LinearProgressIndicator(minHeight: 3, color: refGold),
      if (offline)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: notice(
            'بلا اتصال · آخر معلومات محفوظة',
            Icons.cloud_off_outlined,
          ),
        ),
      if (error.isNotEmpty)
        Padding(
          padding: const EdgeInsets.only(bottom: 10),
          child: Semantics(
            liveRegion: true,
            child: notice(error, Icons.error_outline, critical: true),
          ),
        ),
    ],
  );

  Widget page({
    required Widget child,
    Widget? headerWidget,
    double headerHeight = 0,
    double overlap = 0,
    Widget? bottom,
    int? selected,
    EdgeInsetsGeometry? padding,
    Color background = refCream,
    EdgeInsetsGeometry? bottomPadding,
  }) => RefPage(
    key: ValueKey(screen),
    controller: contentScroll,
    header: headerWidget,
    headerHeight:
        headerHeight +
        (MediaQuery.textScalerOf(context).scale(16) / 16 - 1).clamp(0, 2) * 200,
    overlap: MediaQuery.textScalerOf(context).scale(16) > 18 ? 0 : overlap,
    padding: padding ?? const EdgeInsets.symmetric(horizontal: 20),
    background: background,
    bottomPadding: bottomPadding ?? const EdgeInsets.fromLTRB(20, 12, 20, 12),
    bottom: bottom,
    navigation: selected == null
        ? null
        : RefNavigation(
            selected: selected,
            onSelect: (index) {
              switch (index) {
                case 0:
                  go('home');
                case 1:
                  run(() async {
                    await refresh();
                    start();
                  });
                case 2:
                  go('progress');
                case 3:
                  go('checkin');
              }
            },
          ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [feedback(), child],
    ),
  );

  Widget button(
    String label, {
    IconData? icon,
    required VoidCallback onTap,
    Color color = refGold,
    bool outline = false,
    double textSize = 26,
  }) => RefButton(
    label,
    icon: icon,
    onTap: busy ? null : onTap,
    color: color,
    outline: outline,
    textSize: textSize,
  );

  Widget notice(String message, IconData icon, {bool critical = false}) =>
      RefPanel(
        radius: 14,
        color: critical ? const Color(0xfff4dcd0) : const Color(0xfff1e3c8),
        border: critical ? const Color(0xffdf7867) : const Color(0xffe4c78e),
        padding: const EdgeInsets.all(13),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              icon,
              size: 24,
              color: critical ? refRed : const Color(0xffb66232),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: text(
                message,
                size: critical ? 16 : 18,
                bold: critical,
                color: critical ? refRed : refGreen,
              ),
            ),
          ],
        ),
      );

  Widget welcomeScreen() {
    final panel = RefPanel(
      radius: 32,
      border: null,
      color: refCream,
      padding: const EdgeInsets.fromLTRB(24, 24, 24, 5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text.rich(
            TextSpan(
              children: [
                TextSpan(text: 'جاهز: ', style: refType(34, bold: true)),
                TextSpan(
                  text: 'مرحبًا بك',
                  style: refType(28, bold: true, color: refGold),
                ),
              ],
            ),
            textAlign: TextAlign.right,
          ),
          gap(5),
          text(
            'أربعة عشر يومًا من المشي والتمارين الخفيفة، بمرافقة مشرف، لتصل إلى الحج بقوة وأمان.',
            size: 20,
          ),
          gap(15),
          text('اختر لغة الإرشاد', size: 16, bold: true, color: refMuted),
          gap(6),
          languageChoices(),
          gap(13),
          RefPanel(
            radius: 15,
            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 7),
            child: CheckboxListTile(
              contentPadding: EdgeInsets.zero,
              dense: true,
              controlAffinity: ListTileControlAffinity.leading,
              value: consentChecked,
              activeColor: refGreen,
              onChanged: (value) =>
                  update(() => consentChecked = value ?? false),
              title: text(
                'أوافق على المشاركة في البرنامج وعلى أن يتابع المشرف حالتي الصحية.',
                size: 17,
              ),
            ),
          ),
        ],
      ),
    );
    return page(
      headerHeight: 374,
      overlap: 44,
      padding: EdgeInsets.zero,
      headerWidget: PatternField(
        child: Stack(
          children: [
            const Positioned(
              top: 64,
              left: 0,
              right: 0,
              bottom: -8,
              child: WelcomeArch(),
            ),
            Positioned(
              top: 22,
              left: 22,
              child: RefAudio(
                onTap: () => speak(
                  'مرحبا بيك فجاهز. أربعة عشر يوم من التحضير بمرافقة المشرف. اختار اللغة ووافق باش تبدا.',
                ),
              ),
            ),
            Positioned(
              top: 29,
              right: 24,
              child: Text(
                'JAHIZ',
                style: refType(24, bold: true, color: refGold),
              ),
            ),
          ],
        ),
      ),
      child: panel,
      bottom: button(
        'ابدأ رحلتي',
        icon: Icons.arrow_back_rounded,
        onTap: () {
          if (!consentChecked) {
            update(() => error = 'وافق على المشاركة باش تبدا.');
            return;
          }
          if (api.token == null) {
            go('login');
          } else {
            run(consent);
          }
        },
      ),
    );
  }

  Widget languageChoices() => LayoutBuilder(
    builder: (context, constraints) {
      final options = [
        languageOption(
          'العربية',
          selected: !darija,
          onTap: () {
            update(() => darija = false);
            tts.setLanguage('ar-SA');
          },
        ),
        languageOption(
          'الدارجة',
          selected: darija,
          onTap: () {
            update(() => darija = true);
            tts.setLanguage('ar-MA');
          },
        ),
      ];
      if (constraints.maxWidth < 300 &&
          MediaQuery.textScalerOf(context).scale(16) > 18) {
        return Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [options[0], gap(10), options[1]],
        );
      }
      return Row(
        children: [
          Expanded(child: options[0]),
          const SizedBox(width: 12),
          Expanded(child: options[1]),
        ],
      );
    },
  );

  Widget languageOption(
    String label, {
    required bool selected,
    required VoidCallback onTap,
  }) => SizedBox(
    height: 64,
    child: FilledButton(
      style: FilledButton.styleFrom(
        backgroundColor: selected ? refGreen : Colors.white,
        foregroundColor: selected ? Colors.white : refGreen,
        side: selected ? null : const BorderSide(color: refBorder),
      ),
      onPressed: onTap,
      child: Row(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          if (selected) ...[
            const Icon(Icons.check, size: 21),
            const SizedBox(width: 6),
          ],
          Flexible(
            child: Text(
              label,
              style: refType(
                20,
                color: selected ? Colors.white : refGreen,
                bold: true,
              ),
            ),
          ),
        ],
      ),
    ),
  );

  Widget loginScreen() => page(
    headerHeight: 225,
    headerWidget: header(
      'مرحبًا بك في جاهز',
      subtitle: 'خطوتك الأولى نحو الحج',
      back: true,
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        gap(25),
        Center(
          child: ClipRRect(
            borderRadius: BorderRadius.circular(20),
            child: Image.asset(
              'assets/brand/jahiz-green.png',
              width: 88,
              height: 88,
              semanticLabel: 'شعار جاهز',
            ),
          ),
        ),
        gap(18),
        text('سجّل الدخول لمتابعة رحلتك', size: 25, bold: true),
        gap(16),
        TextField(
          controller: email,
          keyboardType: TextInputType.emailAddress,
          textDirection: TextDirection.ltr,
          decoration: const InputDecoration(labelText: 'البريد الإلكتروني'),
        ),
        gap(),
        TextField(
          controller: password,
          obscureText: true,
          textDirection: TextDirection.ltr,
          decoration: const InputDecoration(labelText: 'كلمة السر'),
        ),
        gap(14),
        SwitchListTile(
          contentPadding: EdgeInsets.zero,
          title: text('حساب تجريبي', size: 16),
          value: !realLogin,
          onChanged: (value) => update(() {
            realLogin = !value;
            email.text = value ? 'encadrant@jahiz.example' : '';
            password.text = value ? 'Jahiz-Demo-2026!' : '';
          }),
        ),
        gap(12),
        button(
          'نسجل لأول مرة',
          icon: Icons.person_add_alt_1,
          outline: true,
          onTap: () => go('register'),
        ),
        gap(14),
        text(
          'نسخة تجريبية · بيانات وهمية',
          size: 12,
          color: refMuted,
          align: TextAlign.center,
        ),
      ],
    ),
    bottom: button(
      realLogin ? 'نسجل الدخول' : 'ندخل للتجربة',
      icon: Icons.login,
      onTap: () => run(login),
    ),
  );

  Widget registrationScreen() => page(
    headerHeight: 210,
    headerWidget: header('التسجيل الأولي', back: true),
    child: Padding(
      padding: const EdgeInsets.only(top: 24, bottom: 24),
      child: EnrollmentForm(
        onCancel: () => go('login'),
        onSubmit: (body) async {
          final result = await api.call('/enrollment/register', body: body);
          pilgrimId = result['pilgrim_id'];
          api.token = result['access_token'];
          await refresh();
          go('profile');
        },
      ),
    ),
  );

  static const assessmentMetrics = [
    (
      'chair_reps',
      'القيام من الكرسي',
      'مرة',
      Icons.chair_outlined,
      'سجل عدد مرات القيام الذي يقيسه المشرف.',
    ),
    (
      'walk_m',
      'المشي 6 دقائق',
      'متر',
      Icons.directions_walk_rounded,
      'سجل المسافة التي يقيسها المشرف بالمتر.',
    ),
    (
      'standing_seconds',
      'التوازن',
      'ثانية',
      Icons.balance_rounded,
      'سجل مدة الوقوف التي يقيسها المشرف.',
    ),
    (
      'grip_kg',
      'قوة القبضة',
      'كغ',
      Icons.front_hand_rounded,
      'اضغط على الجهاز بقوة يدك المفضلة. يقرأ المشرف الرقم.',
    ),
    (
      'tug_seconds',
      'القيام والمشي (3 أمتار)',
      'ثانية',
      Icons.directions_walk_rounded,
      'يقيس المشرف زمن القيام والمشي والعودة.',
    ),
  ];

  num? measured(String key) {
    final value =
        measurements[key] ??
        profile?['intake']?['assessment_draft']?['results']?[key] ??
        baseline[key];
    return value is num ? value : null;
  }

  void adjustMeasurement(String key, int amount) {
    final current = measured(key) ?? 0;
    final limit = switch (key) {
      'walk_m' => 3000,
      'chair_reps' => 100,
      'grip_kg' => 200,
      'tug_seconds' => 600,
      _ => 86400,
    };
    update(
      () => measurements[key] = (current + amount).clamp(
        key == 'tug_seconds' ? 1 : 0,
        limit,
      ),
    );
  }

  Future<void> saveAssessmentDraft() async {
    final values = <String, dynamic>{
      for (final metric in assessmentMetrics)
        if (measured(metric.$1) != null)
          metric.$1: metric.$1 == 'chair_reps'
              ? measured(metric.$1)!.toInt()
              : measured(metric.$1),
    };
    if (values.isEmpty) {
      update(() => error = 'سجل قياسًا واحدًا على الأقل مع المشرف.');
      return;
    }
    await api.call('/mobile/$pilgrimId/assessment-draft', body: values);
    await refresh();
    await prefs?.setBool('jahiz.$pilgrimId.assessmentSeen', true);
    update(() => message = 'تسجل التقييم وباقي ينتظر مراجعة المشرف.');
    go('home');
  }

  Widget assessmentScreen() {
    final metric = assessmentMetrics[assessmentIndex];
    final value = measured(metric.$1);
    return page(
      headerHeight: 220,
      headerWidget: PatternField(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(22, 24, 22, 18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  RefBack(onDark: true, onTap: () => go('home')),
                  const Spacer(),
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 14,
                      vertical: 6,
                    ),
                    decoration: BoxDecoration(
                      color: refGold.withValues(alpha: .18),
                      borderRadius: BorderRadius.circular(24),
                      border: Border.all(color: refGold.withValues(alpha: .45)),
                    ),
                    child: Row(
                      children: [
                        const Icon(
                          Icons.person_outline,
                          color: refGold,
                          size: 18,
                        ),
                        const SizedBox(width: 5),
                        text(
                          'وضع المرافق',
                          size: 14,
                          bold: true,
                          color: refGold,
                        ),
                      ],
                    ),
                  ),
                ],
              ),
              gap(13),
              text('التقييم الأولي', size: 31, bold: true, color: Colors.white),
              text(
                'خمسة اختبارات بسيطة، يسجلها المشرف',
                size: 16,
                color: const Color(0xffb7c7b9),
              ),
              gap(10),
              Row(
                children: [
                  for (int i = 0; i < 5; i++)
                    Expanded(
                      child: Container(
                        height: 6,
                        margin: const EdgeInsets.symmetric(horizontal: 3),
                        decoration: BoxDecoration(
                          color: i <= assessmentIndex
                              ? refGold
                              : const Color(0xff718071),
                          borderRadius: BorderRadius.circular(5),
                        ),
                      ),
                    ),
                ],
              ),
            ],
          ),
        ),
      ),
      child: Column(
        children: [
          gap(17),
          Wrap(
            spacing: 7,
            runSpacing: 7,
            children: [
              for (int i = 0; i < 3; i++)
                ActionChip(
                  backgroundColor: const Color(0xffdce3ce),
                  side: BorderSide.none,
                  onPressed: () => update(() => assessmentIndex = i),
                  avatar: measured(assessmentMetrics[i].$1) == null
                      ? null
                      : const Icon(Icons.check, color: refGood, size: 18),
                  label: text(
                    const ['الكرسي', 'المشي', 'التوازن'][i],
                    size: 15,
                    bold: true,
                    color: refGood,
                  ),
                ),
            ],
          ),
          gap(13),
          RefPanel(
            border: refGold,
            radius: 25,
            padding: const EdgeInsets.all(20),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    Container(
                      width: 60,
                      height: 60,
                      decoration: BoxDecoration(
                        color: refGreen,
                        borderRadius: BorderRadius.circular(16),
                      ),
                      child: Icon(metric.$4, size: 31, color: refGold),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          text(
                            'الاختبار ${assessmentIndex + 1} من 5',
                            size: 14,
                            bold: true,
                            color: const Color(0xffb96134),
                          ),
                          text(metric.$2, size: 27, bold: true),
                        ],
                      ),
                    ),
                  ],
                ),
                gap(14),
                text(metric.$5, size: 17),
                gap(18),
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  textDirection: TextDirection.ltr,
                  children: [
                    measurementButton(
                      Icons.remove,
                      'نقص القياس',
                      () => adjustMeasurement(metric.$1, -1),
                      false,
                    ),
                    Flexible(
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        textDirection: TextDirection.rtl,
                        children: [
                          text(
                            value == null ? '—' : number(value),
                            size: 48,
                            bold: true,
                          ),
                          const SizedBox(width: 8),
                          text(metric.$3, size: 17, color: refMuted),
                        ],
                      ),
                    ),
                    measurementButton(
                      Icons.add,
                      'زد القياس',
                      () => adjustMeasurement(metric.$1, 1),
                      true,
                    ),
                  ],
                ),
              ],
            ),
          ),
          gap(16),
          if (assessmentIndex < 4)
            InkWell(
              onTap: () => update(() => assessmentIndex++),
              child: RefPanel(
                radius: 14,
                color: const Color(0xffeee4cd),
                border: null,
                child: Row(
                  children: [
                    const Icon(
                      Icons.arrow_forward_rounded,
                      color: refMuted,
                      size: 20,
                    ),
                    const SizedBox(width: 8),
                    Expanded(
                      child: text(
                        'الاختبار ${assessmentIndex + 2}: ${assessmentMetrics[assessmentIndex + 1].$2}',
                        size: 16,
                        color: refMuted,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          gap(11),
          text(
            'القياسات تنتظر مراجعة المشرف قبل اعتمادها.',
            size: 12,
            color: refMuted,
          ),
        ],
      ),
      bottom: button(
        'حفظ وإنهاء التقييم',
        icon: Icons.arrow_back_rounded,
        onTap: () => run(saveAssessmentDraft),
      ),
    );
  }

  String number(num value) =>
      value == value.toInt() ? '${value.toInt()}' : value.toStringAsFixed(1);

  Widget measurementButton(
    IconData icon,
    String label,
    VoidCallback onTap,
    bool filled,
  ) => IconButton(
    tooltip: label,
    onPressed: busy ? null : onTap,
    style: IconButton.styleFrom(
      minimumSize: const Size(60, 60),
      backgroundColor: filled ? refGreen : const Color(0xffeee1c6),
      foregroundColor: filled ? Colors.white : refGreen,
    ),
    icon: Icon(icon, size: 31),
  );

  Widget programmeScreen() => page(
    headerHeight: 154,
    overlap: 45,
    selected: 0,
    headerWidget: header(
      profile?['name']?.toString() ?? 'مرحبا بك',
      subtitle: 'صباح الخير يا الحاج',
      explanation:
          'البرنامج ديالك. ابدأ الحصة المبرمجة اليوم بعد موافقة المشرف.',
    ),
    child: Column(
      children: [
        RefPanel(
          radius: 30,
          border: null,
          elevated: true,
          padding: const EdgeInsets.all(15),
          child: DayOrbit(
            day: programmeDay,
            total: totalDays,
            completed: reports.length.clamp(0, totalDays),
          ),
        ),
        gap(16),
        if (profile?['suspended'] == true || localStopped)
          notice(
            'البرنامج متوقف. تواصل مع المشرف قبل استئناف التمارين.',
            Icons.front_hand,
            critical: true,
          )
        else
          notice(
            message.isNotEmpty
                ? message
                : reports.isEmpty
                ? 'رحلتك كتبدأ اليوم. المشرف معاك خطوة بخطوة.'
                : 'أحسنت! أنهيت ${reports.length} حصص. لرفع الشدة غدًا انتظر موافقة المشرف.',
            Icons.person_rounded,
          ),
        gap(14),
        button(
          hasPending
              ? 'إرسال التصريح المحفوظ'
              : localStopped || profile?['suspended'] == true
              ? 'عرض تنبيه التوقف'
              : 'ابدأ حصة اليوم',
          icon: Icons.play_arrow_rounded,
          color: refGreen,
          onTap: () => run(() async {
            if (hasPending) {
              await retryPending();
            } else {
              await refresh();
              start();
            }
          }),
        ),
        gap(14),
        RefPanel(
          radius: 15,
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 2),
          child: Column(
            children: [
              InkWell(
                onTap: () => update(() => showIntensity = !showIntensity),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  child: Row(
                    children: [
                      const Icon(
                        Icons.shield_rounded,
                        color: refGold,
                        size: 22,
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: text('كيف نضبط شدتك؟', size: 17, bold: true),
                      ),
                      Icon(
                        showIntensity
                            ? Icons.keyboard_arrow_up
                            : Icons.keyboard_arrow_down,
                        size: 24,
                      ),
                    ],
                  ),
                ),
              ),
              if (showIntensity)
                Padding(
                  padding: const EdgeInsets.only(bottom: 15),
                  child: text(
                    'سجل الجهد والألم بعد الحصة. المشرف يراجع حالتك ويوافق على أي تغيير في البرنامج.',
                    size: 15,
                  ),
                ),
            ],
          ),
        ),
        if (screen == 'week') ...[
          gap(15),
          for (final session in sessions.where((s) => s['status'] == 'planned'))
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: RefPanel(
                radius: 16,
                child: ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.directions_walk, color: refGold),
                  title: text(session['exercise']['name_ar'], bold: true),
                  subtitle: text(
                    DateTime.parse(
                      session['scheduled_at'],
                    ).toLocal().toString().substring(0, 16),
                    size: 14,
                  ),
                ),
              ),
            ),
        ],
        gap(15),
      ],
    ),
  );

  Widget exerciseScreen() {
    final exercise = currentSession?['exercise'] as Map? ?? {};
    final prescribed = currentSession?['target_seconds'] as int?;
    final instructions =
        currentSession?['instructions']?.toString() ??
        exercise['instructions']?.toString();
    final time =
        '${(seconds ~/ 60).toString().padLeft(1, '0')}:${(seconds % 60).toString().padLeft(2, '0')}';
    return page(
      padding: EdgeInsets.zero,
      bottomPadding: const EdgeInsets.only(top: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 8, bottom: 12),
            child: Row(
              textDirection: TextDirection.ltr,
              children: [
                RefAudio(
                  onDark: false,
                  onTap: () => speak(
                    instructions ?? 'الحصة محاكاة. اتبع تعليمات المشرف.',
                  ),
                ),
                Expanded(
                  child: Column(
                    children: [
                      text(
                        'اليوم $programmeDay · حصة اليوم',
                        size: 15,
                        color: const Color(0xffb96134),
                        bold: true,
                      ),
                      gap(3),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.center,
                        children: [
                          for (int i = 0; i < 5; i++)
                            Container(
                              width: 26,
                              height: 6,
                              margin: const EdgeInsets.symmetric(horizontal: 3),
                              decoration: BoxDecoration(
                                color: i == 4
                                    ? refGreen
                                    : i == 3
                                    ? refGold
                                    : refBorder,
                                borderRadius: BorderRadius.circular(5),
                              ),
                            ),
                        ],
                      ),
                    ],
                  ),
                ),
                RefBack(
                  onTap: () {
                    update(() => paused = true);
                    go('home');
                  },
                ),
              ],
            ),
          ),
          ClipRRect(
            borderRadius: BorderRadius.circular(23),
            child: SizedBox(
              height: 220,
              child: Stack(
                fit: StackFit.expand,
                children: [
                  const PatternField(),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 36),
                    child: Image.asset(
                      'assets/images/exercise-reference.webp',
                      fit: BoxFit.contain,
                      semanticLabel: 'رسم توضيحي للقيام والجلوس من الكرسي',
                    ),
                  ),
                  Positioned(
                    top: 12,
                    right: 14,
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 11,
                        vertical: 3,
                      ),
                      decoration: BoxDecoration(
                        color: refCream,
                        borderRadius: BorderRadius.circular(20),
                      ),
                      child: text('شرح صوتي', size: 12, bold: true),
                    ),
                  ),
                  Center(
                    child: IconButton(
                      tooltip: explanationPlaying ? 'أوقف الشرح' : 'شغل الشرح',
                      style: IconButton.styleFrom(
                        backgroundColor: refGold,
                        foregroundColor: refGreen,
                        minimumSize: const Size(68, 68),
                      ),
                      onPressed: () {
                        update(() => explanationPlaying = !explanationPlaying);
                        if (explanationPlaying) {
                          speak(
                            instructions ?? 'هذه محاكاة. اتبع تعليمات المشرف.',
                          );
                        } else {
                          tts.stop();
                        }
                      },
                      icon: Icon(
                        explanationPlaying
                            ? Icons.pause
                            : Icons.play_arrow_rounded,
                        size: 39,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          gap(17),
          text(
            exercise['name_ar']?.toString() ?? 'القيام والجلوس من الكرسي',
            size: 29,
            bold: true,
          ),
          gap(5),
          text(
            instructions ??
                'محاكاة فقط. يحدد المشرف المدة والتعليمات المناسبة لك.',
            size: 17,
            color: refMuted,
          ),
          gap(16),
          RefPanel(
            radius: 24,
            padding: const EdgeInsets.all(14),
            child: Row(
              children: [
                SizedBox(
                  width: 90,
                  height: 90,
                  child: Stack(
                    alignment: Alignment.center,
                    children: [
                      SizedBox.square(
                        dimension: 82,
                        child: CircularProgressIndicator(
                          strokeWidth: 8,
                          value: prescribed == null
                              ? 0
                              : (seconds / prescribed).clamp(0, 1),
                          color: refGold,
                          backgroundColor: refBorder,
                        ),
                      ),
                      Text(
                        time,
                        textDirection: TextDirection.ltr,
                        style: refType(27, bold: true),
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    children: [
                      text(
                        prescribed == null
                            ? 'الوقت المنقضي'
                            : 'المدة: $prescribed ثانية',
                        size: 16,
                        bold: true,
                      ),
                      gap(7),
                      RefButton(
                        paused ? 'متابعة' : 'إيقاف مؤقت',
                        textSize: 20,
                        color: refGreen,
                        icon: paused ? Icons.play_arrow : Icons.pause,
                        onTap: () => update(() => paused = !paused),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          gap(13),
          notice(
            'توقف فورًا عند الدوخة أو ألم في الصدر.',
            Icons.warning_rounded,
            critical: true,
          ),
          gap(10),
        ],
      ),
      bottom: Row(
        children: [
          Expanded(
            flex: 2,
            child: button(
              'أنهيت التمرين',
              icon: Icons.check,
              onTap: () {
                timer?.cancel();
                go(
                  'effort',
                  audio:
                      'كيف كانت حصة اليوم؟ اختار الجهد والألم من صفر حتى عشرة.',
                );
              },
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: button(
              'توقف',
              textSize: 20,
              color: refRed,
              icon: Icons.front_hand,
              onTap: () {
                timer?.cancel();
                go('danger');
              },
            ),
          ),
        ],
      ),
    );
  }

  Widget reportScreen() => page(
    padding: EdgeInsets.zero,
    bottomPadding: const EdgeInsets.only(top: 12),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        topControls(
          explanation: 'اضغط على الوجه اللي كيشبه الجهد والألم ديالك.',
        ),
        text('كيف كانت حصة اليوم؟', size: 35, bold: true),
        text('اضغط على الوجه الذي يشبهك.', size: 17, color: refMuted),
        gap(18),
        FaceScale(
          label: 'الجهد',
          icon: Icons.directions_walk,
          value: rpe,
          onChange: (value) {
            update(() => rpe = value);
            speak('الجهد $value من عشرة');
          },
          leftLabel: 'مرهق جدًا',
          rightLabel: 'مريح جدًا',
        ),
        gap(15),
        FaceScale(
          label: 'الألم',
          icon: Icons.monitor_heart_rounded,
          value: pain,
          onChange: (value) {
            update(() => pain = value);
            speak('الألم $value من عشرة');
          },
          leftLabel: 'ألم شديد',
          rightLabel: 'بلا ألم',
        ),
        gap(16),
        notice(
          'إذا اخترت ألمًا $painStop أو أكثر، توقف عن التمارين وأعلم المشرف.',
          Icons.warning_rounded,
          critical: true,
        ),
        gap(14),
      ],
    ),
    bottom: button('تأكيد', icon: Icons.check, onTap: () => run(finishReport)),
  );

  Widget progressScreen() {
    final goal = baseline['goal_m'] as num?;
    final walking = followup['walk_m'] as num?;
    final percent = goal != null && goal > 0 && walking != null
        ? ((walking / goal) * 100).round().clamp(0, 100)
        : null;
    return page(
      headerHeight: 123,
      selected: 2,
      headerWidget: PatternField(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(22, 26, 22, 15),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    text('تقدمي', size: 31, bold: true, color: Colors.white),
                    text(
                      'اليوم 1 ← اليوم $totalDays',
                      size: 15,
                      color: const Color(0xffb7c7b9),
                    ),
                  ],
                ),
              ),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 13,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: refGold,
                  borderRadius: BorderRadius.circular(18),
                ),
                child: Column(
                  children: [
                    text(
                      percent == null ? '—' : '$percent%',
                      size: 28,
                      bold: true,
                    ),
                    text('من هدف المشي', size: 12, bold: true),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
      child: Column(
        children: [
          gap(13),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              const Icon(Icons.circle, size: 13, color: refBorder),
              const SizedBox(width: 5),
              text('اليوم 1', size: 14, bold: true),
              const SizedBox(width: 18),
              const Icon(Icons.circle, size: 13, color: refGold),
              const SizedBox(width: 5),
              text('اليوم $totalDays', size: 14, bold: true),
            ],
          ),
          gap(12),
          for (final metric in const [
            ('chair_reps', 'الوقوف من الكرسي', 'مرة', Icons.chair_outlined),
            ('walk_m', 'المشي 6 دقائق', 'م', Icons.directions_walk_rounded),
            ('standing_seconds', 'التوازن', 'ثانية', Icons.balance_rounded),
            ('grip_kg', 'قوة القبضة', 'كغ', Icons.front_hand_rounded),
          ]) ...[
            ComparisonMetric(
              label: metric.$2,
              unit: metric.$3,
              icon: metric.$4,
              before: baseline[metric.$1] as num?,
              after: followup[metric.$1] as num?,
            ),
            gap(10),
          ],
          if (assessments.isEmpty)
            text(
              'تظهر المقارنة بعد تسجيل التقييم مع المشرف.',
              size: 15,
              color: refMuted,
            ),
        ],
      ),
      bottom: button(
        'أنا جاهز للحج',
        color: refGreen,
        icon: Icons.mosque_rounded,
        onTap: () => go('readiness'),
      ),
    );
  }

  Widget hajjScreen() => page(
    headerHeight: 185,
    selected: 3,
    headerWidget: header(
      'كيف حالك الآن؟',
      subtitle: 'مكة المكرمة · اليوم $programmeDay',
      explanation: 'كيف حالك الآن؟ بخير، متعب، أو أحتاج مساعدة؟',
    ),
    child: Column(
      children: [
        gap(16),
        hajjChoice(
          'بخير',
          'الحمد لله',
          Icons.sentiment_very_satisfied,
          refGood,
          () => run(() => checkin('well')),
        ),
        gap(12),
        hajjChoice(
          'متعب',
          'سنذكرك بالراحة والماء',
          Icons.sentiment_neutral,
          refGold,
          () => run(() => checkin('tired')),
        ),
        gap(12),
        hajjChoice(
          'أحتاج مساعدة',
          'أعلم المشرف فورًا',
          Icons.front_hand_rounded,
          refRed,
          () => run(() => checkin('help')),
        ),
        if (message.isNotEmpty) ...[
          gap(12),
          Semantics(liveRegion: true, child: text(message, size: 15)),
        ],
        gap(24),
        text(
          'المرافقة أثناء الحج تجريبية في هذه النسخة',
          size: 11,
          color: refMuted,
        ),
        gap(15),
      ],
    ),
  );

  Widget hajjChoice(
    String title,
    String description,
    IconData icon,
    Color color,
    VoidCallback onTap,
  ) => ConstrainedBox(
    constraints: const BoxConstraints(
      minWidth: double.infinity,
      minHeight: 141,
    ),
    child: FilledButton(
      style: FilledButton.styleFrom(
        backgroundColor: color,
        foregroundColor: color == refGold ? refGreen : Colors.white,
        padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 18),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(26)),
        elevation: 2,
        shadowColor: const Color(0x220f3027),
      ),
      onPressed: busy ? null : onTap,
      child: Row(
        children: [
          Icon(icon, size: 50),
          const SizedBox(width: 20),
          Expanded(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              mainAxisAlignment: MainAxisAlignment.center,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                text(
                  title,
                  size: 33,
                  bold: true,
                  color: color == refGold ? refGreen : Colors.white,
                ),
                text(
                  description,
                  size: 16,
                  color: color == refGold ? refGreen : const Color(0xffe6efe3),
                ),
              ],
            ),
          ),
        ],
      ),
    ),
  );

  Widget safetyScreen() => page(
    background: refCream,
    headerHeight: 319,
    overlap: 35,
    padding: EdgeInsets.zero,
    headerWidget: ColoredBox(
      color: refRed,
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            gap(13),
            Container(
              width: 100,
              height: 100,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: Colors.white,
                border: Border.all(color: const Color(0xffd6c6c6), width: 2),
              ),
              child: const Icon(
                Icons.front_hand_rounded,
                color: refRed,
                size: 51,
              ),
            ),
            gap(17),
            text('توقف الآن', size: 38, bold: true, color: Colors.white),
            text(
              'أوقفنا التمارين لسلامتك',
              size: 21,
              bold: true,
              color: Colors.white,
            ),
          ],
        ),
      ),
    ),
    child: RefPanel(
      color: refCream,
      border: null,
      radius: 32,
      padding: const EdgeInsets.fromLTRB(22, 22, 22, 8),
      child: Column(
        children: [
          RefPanel(
            radius: 16,
            border: notificationDelivered ? const Color(0xff94b79c) : refBorder,
            padding: const EdgeInsets.all(14),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 27,
                  backgroundColor: const Color(0xffe6e9df),
                  child: Text(
                    supervisorName.characters.first,
                    style: refType(23, bold: true),
                  ),
                ),
                const SizedBox(width: 13),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(
                            notificationDelivered
                                ? Icons.check_circle
                                : Icons.schedule,
                            color: notificationDelivered ? refGood : refGold,
                            size: 19,
                          ),
                          const SizedBox(width: 5),
                          Flexible(
                            child: text(
                              notificationDelivered
                                  ? 'تم إشعار المشرف'
                                  : 'تواصل مع المشرف',
                              size: 17,
                              bold: true,
                            ),
                          ),
                        ],
                      ),
                      text(
                        notificationDelivered
                            ? 'وصل تنبيهك إلى $supervisorName'
                            : 'اطلب المساعدة من شخص قريب.',
                        size: 13,
                        color: refMuted,
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          gap(18),
          safetyInstruction(Icons.chair_outlined, 'اجلس واسترح'),
          gap(13),
          safetyInstruction(Icons.local_drink_outlined, 'اشرب قليلًا من الماء'),
          gap(13),
          safetyInstruction(Icons.air_rounded, 'تنفس ببطء'),
          gap(17),
          text(
            'لن نستأنف التمارين إلا بعد موافقة المشرف.',
            size: 13,
            color: refMuted,
          ),
          if (hasPending) ...[
            gap(13),
            button(
              'إعادة إرسال التنبيه',
              outline: true,
              icon: Icons.sync,
              onTap: () => run(retryPending),
            ),
          ],
        ],
      ),
    ),
    bottom: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        button(
          'اتصل بالمشرف',
          icon: Icons.phone,
          color: refGreen,
          onTap: () => run(() => checkin('help')),
        ),
        gap(10),
        button('العودة إلى البرنامج', outline: true, onTap: () => go('home')),
      ],
    ),
  );

  Widget safetyInstruction(IconData icon, String label) => Row(
    children: [
      CircleAvatar(
        radius: 23,
        backgroundColor: refGreen,
        child: Icon(icon, color: refGold, size: 23),
      ),
      const SizedBox(width: 16),
      Expanded(child: text(label, size: 20, bold: true)),
    ],
  );

  Widget dangerScreen() => page(
    headerHeight: 175,
    headerWidget: ColoredBox(
      color: refRed,
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Icon(Icons.front_hand_rounded, color: Colors.white, size: 45),
            gap(10),
            text('توقف الآن', size: 35, bold: true, color: Colors.white),
          ],
        ),
      ),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        gap(22),
        text('ماذا شعرت؟', size: 29, bold: true),
        text('اختر العلامة لنخبر المشرف. اطلب المساعدة من شخص قريب.', size: 17),
        gap(18),
        for (final symptom in const [
          ('chest_pain', 'ألم أو ضغط في الصدر'),
          ('dizziness', 'دوخة'),
          ('fainting', 'إغماء'),
          ('unusual_breathlessness', 'ضيق نفس غير عادي'),
          ('acute_joint_pain', 'ألم حاد في المفصل'),
        ])
          Padding(
            padding: const EdgeInsets.only(bottom: 12),
            child: button(
              symptom.$2,
              color: refRed,
              icon: Icons.warning_rounded,
              onTap: () => run(() => dangerSignal(symptom.$1)),
            ),
          ),
      ],
    ),
  );

  Widget statusScreen() {
    final (title, description, icon) = switch (screen) {
      'waiting' => (
        'في انتظار المشرف',
        'ملفك قيد المراجعة. سيحدد المختص البرنامج والمواعيد المناسبة لك.',
        Icons.pending_actions,
      ),
      'done' => (
        'أحسنت!',
        'تم تسجيل حصة اليوم. كل خطوة تقربك من هدفك.',
        Icons.check_circle_outline,
      ),
      'pending' => (
        'التصريح محفوظ',
        'التصريح محفوظ في هاتفك ولم يصل إلى المشرف بعد. أعد الإرسال عند عودة الاتصال.',
        Icons.cloud_off,
      ),
      'contact' => (
        'طلب المساعدة',
        'اطلب من المرافق الاتصال بالمشرف. رقم الهاتف غير متوفر في هذه النسخة. لا تنتظر التطبيق في حالة مستعجلة.',
        Icons.support_agent,
      ),
      'readiness' => (
        'جاهز للحج؟',
        'المشرف يراجع التقييم النهائي ويؤكد جاهزيتك. الأرقام المعروضة لا تعوّض تقييم المختص.',
        Icons.mosque_rounded,
      ),
      _ => ('الحصص السابقة', 'متابعة حصصك المسجلة مع المشرف.', Icons.history),
    };
    return page(
      headerHeight: 225,
      headerWidget: header(title, back: true),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          gap(30),
          Icon(icon, color: refGold, size: 70),
          gap(24),
          text(description, size: 21, align: TextAlign.center),
          if (screen == 'history') ...[
            gap(18),
            for (final report in reports.reversed)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: RefPanel(
                  child: text(
                    'الحصة ${report['session_id']} · الجهد ${report['rpe']} · الألم ${report['pain']}',
                    size: 17,
                  ),
                ),
              ),
          ],
        ],
      ),
      bottom: screen == 'pending'
          ? button(
              'إعادة الإرسال',
              icon: Icons.sync,
              onTap: () => run(retryPending),
            )
          : button('العودة إلى البرنامج', onTap: () => go('home')),
    );
  }
}
