import 'dart:math' as math;
import 'package:flutter/material.dart';

// The supplied eight-screen board is the visual authority for this surface.
const refGreen = Color(0xff12332f);
const refGold = Color(0xffc58b2b);
const refCream = Color(0xfff7f0e3);
const refBorder = Color(0xffeadfc9);
const refMuted = Color(0xff71827b);
const refRed = Color(0xffb42318);
const refGood = Color(0xff2d8051);

TextStyle refType(double size, {Color color = refGreen, bool bold = false}) =>
    TextStyle(
      fontFamily: bold ? 'Tajawal' : 'Cairo',
      fontSize: size,
      fontWeight: bold ? FontWeight.w800 : FontWeight.w400,
      height: bold ? 1.35 : 1.65,
      color: color,
    );

ThemeData referenceTheme() => ThemeData(
  useMaterial3: true,
  fontFamily: 'Cairo',
  scaffoldBackgroundColor: refCream,
  colorScheme: const ColorScheme.light(
    primary: refGreen,
    onPrimary: Colors.white,
    secondary: refGold,
    surface: refCream,
    onSurface: refGreen,
    error: refRed,
    outline: refBorder,
  ),
  textTheme: TextTheme(
    bodyMedium: refType(17),
    bodyLarge: refType(18),
    titleLarge: refType(28, bold: true),
    titleMedium: refType(22, bold: true),
  ),
  inputDecorationTheme: InputDecorationTheme(
    filled: true,
    fillColor: Colors.white,
    contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(12),
      borderSide: const BorderSide(color: refBorder),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(12),
      borderSide: const BorderSide(color: refBorder),
    ),
  ),
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size(double.infinity, 60),
      backgroundColor: refGreen,
      foregroundColor: Colors.white,
      textStyle: refType(23, color: Colors.white, bold: true),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    ),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size(double.infinity, 56),
      side: const BorderSide(color: refBorder),
      foregroundColor: refGreen,
      textStyle: refType(20, bold: true),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
    ),
  ),
);

class PatternField extends StatelessWidget {
  final Widget? child;
  const PatternField({super.key, this.child});
  @override
  Widget build(BuildContext context) => CustomPaint(
    painter: _PatternPainter(),
    child: ColoredBox(color: Colors.transparent, child: child),
  );
}

class _PatternPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    canvas.clipRect(Offset.zero & size);
    canvas.drawRect(Offset.zero & size, Paint()..color = refGreen);
    final pen = Paint()
      ..color = refGold.withValues(alpha: .25)
      ..style = PaintingStyle.stroke
      ..strokeWidth = .8;
    const step = 48.0;
    for (double y = 0; y < size.height + step; y += step) {
      for (double x = 0; x < size.width + step; x += step) {
        final center = Offset(x + step / 2, y + step / 2);
        canvas.drawRect(
          Rect.fromCenter(center: center, width: 31, height: 31),
          pen,
        );
        canvas.save();
        canvas.translate(center.dx, center.dy);
        canvas.rotate(math.pi / 4);
        canvas.drawRect(const Rect.fromLTWH(-15.5, -15.5, 31, 31), pen);
        canvas.restore();
      }
    }
  }

  @override
  bool shouldRepaint(_PatternPainter oldDelegate) => false;
}

class KaabaMark extends StatelessWidget {
  final double size;
  const KaabaMark({super.key, this.size = 44});
  @override
  Widget build(BuildContext context) => Semantics(
    label: 'الكعبة',
    image: true,
    child: CustomPaint(size: Size.square(size), painter: _KaabaPainter()),
  );
}

class _KaabaPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    canvas.drawRect(
      Rect.fromLTWH(0, size.height * .08, size.width, size.height * .86),
      Paint()..color = refGreen,
    );
    canvas.drawRect(
      Rect.fromLTWH(0, size.height * .28, size.width, size.height * .13),
      Paint()..color = refGold,
    );
  }

  @override
  bool shouldRepaint(_KaabaPainter oldDelegate) => false;
}

class WelcomeArch extends StatelessWidget {
  const WelcomeArch({super.key});
  @override
  Widget build(BuildContext context) =>
      CustomPaint(painter: _ArchPainter(), child: const SizedBox.expand());
}

class _ArchPainter extends CustomPainter {
  @override
  void paint(Canvas c, Size s) {
    final width = math.min(s.width * .54, 220.0), left = (s.width - width) / 2;
    final arch = Rect.fromLTWH(left, 22, width, s.height + 34);
    c.drawRRect(
      RRect.fromRectAndCorners(
        arch,
        topLeft: Radius.circular(width / 2),
        topRight: Radius.circular(width / 2),
      ),
      Paint()..color = refGold,
    );
    c.drawRRect(
      RRect.fromRectAndCorners(
        arch.deflate(12),
        topLeft: Radius.circular(width / 2),
        topRight: Radius.circular(width / 2),
      ),
      Paint()..color = const Color(0xff1b4d45),
    );
    final moon = Offset(s.width / 2, 85);
    c.drawCircle(moon, 16, Paint()..color = const Color(0xff88a69c));
    c.drawCircle(
      moon + const Offset(7, -6),
      15,
      Paint()..color = const Color(0xff1b4d45),
    );
    final box = Rect.fromCenter(
      center: Offset(s.width / 2, 174),
      width: 76,
      height: 68,
    );
    c.drawRect(box, Paint()..color = const Color(0xff10241f));
    c.drawRect(
      Rect.fromLTWH(box.left, box.top + 16, box.width, 9),
      Paint()..color = refGold,
    );
    c.drawRRect(
      RRect.fromRectAndRadius(
        Rect.fromLTWH(box.center.dx - 8, box.bottom - 30, 16, 30),
        const Radius.circular(2),
      ),
      Paint()..color = const Color(0xff9e792c),
    );
    for (final point in [
      const Offset(-60, 249),
      const Offset(40, 243),
      const Offset(65, 257),
    ]) {
      c.drawCircle(
        Offset(s.width / 2 + point.dx, point.dy),
        3,
        Paint()..color = refGold,
      );
    }
  }

  @override
  bool shouldRepaint(_ArchPainter oldDelegate) => false;
}

class RefAudio extends StatelessWidget {
  final VoidCallback onTap;
  final bool onDark;
  const RefAudio({super.key, required this.onTap, this.onDark = true});
  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: 'اسمع الإرشادات',
    onPressed: onTap,
    style: IconButton.styleFrom(
      backgroundColor: onDark ? const Color(0xff345147) : refGreen,
      foregroundColor: refGold,
      minimumSize: const Size(52, 52),
    ),
    icon: const Icon(Icons.volume_up_rounded, size: 27),
  );
}

class RefBack extends StatelessWidget {
  final VoidCallback onTap;
  final bool onDark;
  const RefBack({super.key, required this.onTap, this.onDark = false});
  @override
  Widget build(BuildContext context) => IconButton(
    tooltip: 'رجوع',
    onPressed: onTap,
    style: IconButton.styleFrom(
      backgroundColor: onDark
          ? Colors.white.withValues(alpha: .12)
          : Colors.white,
      foregroundColor: onDark ? Colors.white : refGreen,
      minimumSize: const Size(52, 52),
      side: onDark ? null : const BorderSide(color: refBorder),
    ),
    icon: const Directionality(
      textDirection: TextDirection.ltr,
      child: Icon(Icons.arrow_forward_rounded),
    ),
  );
}

class RefPanel extends StatelessWidget {
  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color color;
  final Color? border;
  final double radius;
  final bool elevated;
  const RefPanel({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(18),
    this.color = Colors.white,
    this.border = refBorder,
    this.radius = 22,
    this.elevated = false,
  });
  @override
  Widget build(BuildContext context) => Container(
    width: double.infinity,
    padding: padding,
    decoration: BoxDecoration(
      color: color,
      borderRadius: BorderRadius.circular(radius),
      border: border == null ? null : Border.all(color: border!),
      boxShadow: elevated
          ? [
              const BoxShadow(
                color: Color(0x180d2b24),
                offset: Offset(0, 5),
                blurRadius: 10,
              ),
            ]
          : null,
    ),
    child: Material(type: MaterialType.transparency, child: child),
  );
}

class RefButton extends StatelessWidget {
  final String label;
  final IconData? icon;
  final VoidCallback? onTap;
  final Color color;
  final bool outline;
  final double textSize;
  const RefButton(
    this.label, {
    super.key,
    this.icon,
    required this.onTap,
    this.color = refGold,
    this.outline = false,
    this.textSize = 26,
  });
  @override
  Widget build(BuildContext context) {
    final textColor = color == refGold ? refGreen : Colors.white;
    final arrow = icon == Icons.arrow_back_rounded;
    final iconWidget = Directionality(
      textDirection: TextDirection.ltr,
      child: Icon(icon, size: textSize < 23 ? 22 : 25),
    );
    Widget content = Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        if (icon != null && !arrow) ...[iconWidget, const SizedBox(width: 9)],
        Flexible(
          child: Text(
            label,
            textAlign: TextAlign.center,
            style: refType(
              textSize,
              color: outline ? refGreen : textColor,
              bold: true,
            ),
          ),
        ),
        if (arrow) ...[const SizedBox(width: 9), iconWidget],
      ],
    );
    if (color == refRed &&
        textSize <= 20 &&
        MediaQuery.textScalerOf(context).scale(16) > 18) {
      content = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          iconWidget,
          const SizedBox(height: 4),
          Text(
            label,
            maxLines: 1,
            softWrap: false,
            style: refType(textSize, color: textColor, bold: true),
          ),
        ],
      );
    }
    return outline
        ? OutlinedButton(onPressed: onTap, child: content)
        : FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: color,
              foregroundColor: textColor,
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
            ),
            onPressed: onTap,
            child: content,
          );
  }
}

class RefPage extends StatelessWidget {
  final Widget child;
  final Widget? header, bottom, navigation;
  final double headerHeight, overlap;
  final EdgeInsetsGeometry padding;
  final Color background;
  final ScrollController? controller;
  final EdgeInsetsGeometry bottomPadding;
  const RefPage({
    super.key,
    required this.child,
    this.header,
    this.bottom,
    this.navigation,
    this.headerHeight = 0,
    this.overlap = 0,
    this.padding = const EdgeInsets.symmetric(horizontal: 20),
    this.background = refCream,
    this.controller,
    this.bottomPadding = const EdgeInsets.fromLTRB(20, 12, 20, 12),
  });
  @override
  Widget build(BuildContext context) => Scaffold(
    backgroundColor: background,
    body: SafeArea(
      child: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 540),
          child: Column(
            children: [
              Expanded(
                child: SingleChildScrollView(
                  controller: controller,
                  child: Stack(
                    children: [
                      if (header != null)
                        Positioned(
                          top: 0,
                          left: 0,
                          right: 0,
                          height: headerHeight,
                          child: header!,
                        ),
                      Padding(
                        padding: EdgeInsets.only(
                          top: math.max(0, headerHeight - overlap),
                        ),
                        child: Padding(padding: padding, child: child),
                      ),
                    ],
                  ),
                ),
              ),
              if (bottom != null)
                Padding(padding: bottomPadding, child: bottom!),
              ?navigation,
            ],
          ),
        ),
      ),
    ),
  );
}

class RefNavigation extends StatelessWidget {
  final int selected;
  final ValueChanged<int> onSelect;
  const RefNavigation({
    super.key,
    required this.selected,
    required this.onSelect,
  });
  @override
  Widget build(BuildContext context) => Container(
    decoration: const BoxDecoration(
      color: Colors.white,
      border: Border(top: BorderSide(color: refBorder)),
    ),
    child: Row(
      children: [
        for (final entry in const [
          (Icons.route_rounded, 'البرنامج'),
          (Icons.directions_walk_rounded, 'الحصة'),
          (Icons.spa_rounded, 'تقدمي'),
          (Icons.mosque_rounded, 'الحج'),
        ].indexed)
          Expanded(
            child: Semantics(
              selected: selected == entry.$1,
              child: InkWell(
                onTap: () => onSelect(entry.$1),
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 9),
                  child: Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Icon(
                        entry.$2.$1,
                        color: selected == entry.$1 ? refGold : refMuted,
                        size: 25,
                      ),
                      const SizedBox(height: 3),
                      Text(
                        entry.$2.$2,
                        style: refType(
                          14,
                          color: selected == entry.$1 ? refGreen : refMuted,
                          bold: true,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
      ],
    ),
  );
}

class DayOrbit extends StatelessWidget {
  final int day, total, completed;
  const DayOrbit({
    super.key,
    required this.day,
    required this.total,
    required this.completed,
  });
  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final side = math.min(constraints.maxWidth, 286.0);
      final dot = side * .13;
      final count = total.clamp(1, 28);
      final accessible = MediaQuery.textScalerOf(context).scale(16) > 18;
      final summary = Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text('اليوم $day', style: refType(40, bold: true)),
          Text(
            'من $total · بقي ${math.max(0, total - day)} أيام',
            textAlign: TextAlign.center,
            style: refType(16, color: const Color(0xffb35c35), bold: true),
          ),
        ],
      );
      return Center(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            SizedBox(
              width: side,
              height: side,
              child: Stack(
                alignment: Alignment.center,
                children: [
                  Column(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      KaabaMark(size: side * .14),
                      const SizedBox(height: 9),
                      if (!accessible)
                        SizedBox(width: side * .60, child: summary),
                    ],
                  ),
                  for (int i = 0; i < count; i++)
                    Positioned(
                      left:
                          side / 2 +
                          math.sin(i * 2 * math.pi / count) * side * .415 -
                          dot / 2,
                      top:
                          side / 2 -
                          math.cos(i * 2 * math.pi / count) * side * .415 -
                          dot / 2,
                      child: Container(
                        width: dot,
                        height: dot,
                        alignment: Alignment.center,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: i < completed
                              ? refGreen
                              : i + 1 == day
                              ? refGold
                              : Colors.white,
                          border: Border.all(
                            color: i < completed || i + 1 == day
                                ? Colors.transparent
                                : const Color(0xffddc99f),
                            width: 1.5,
                          ),
                        ),
                        child: i < completed
                            ? const Icon(Icons.check, size: 21, color: refGold)
                            : Text(
                                '${i + 1}',
                                style: refType(
                                  14,
                                  color: i + 1 == day
                                      ? refGreen
                                      : const Color(0xff8b7d5e),
                                  bold: true,
                                ),
                              ),
                      ),
                    ),
                ],
              ),
            ),
            if (accessible) ...[const SizedBox(height: 10), summary],
          ],
        ),
      );
    },
  );
}

class FaceScale extends StatelessWidget {
  final String label;
  final IconData icon;
  final int value;
  final ValueChanged<int> onChange;
  final String leftLabel, rightLabel;
  const FaceScale({
    super.key,
    required this.label,
    required this.icon,
    required this.value,
    required this.onChange,
    required this.leftLabel,
    required this.rightLabel,
  });
  @override
  Widget build(BuildContext context) => RefPanel(
    padding: const EdgeInsets.all(18),
    child: Column(
      children: [
        Row(
          children: [
            Icon(icon, color: label == 'الألم' ? refRed : refGold, size: 23),
            const SizedBox(width: 8),
            Text(label, style: refType(24, bold: true)),
            const Spacer(),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 3),
              decoration: BoxDecoration(
                color: const Color(0xffeee2c9),
                borderRadius: BorderRadius.circular(30),
              ),
              child: Text('اختر', style: refType(15, bold: true)),
            ),
          ],
        ),
        const SizedBox(height: 12),
        LayoutBuilder(
          builder: (context, constraints) {
            final columns = constraints.maxWidth < 292 ? 3 : 6;
            final width = (constraints.maxWidth - (columns - 1) * 7) / columns;
            return Wrap(
              spacing: 7,
              runSpacing: 8,
              children: [
                for (int i = 0; i < 6; i++)
                  Semantics(
                    button: true,
                    selected: value == i * 2,
                    label: '$label ${i * 2} من عشرة',
                    child: InkWell(
                      borderRadius: BorderRadius.circular(13),
                      onTap: () => onChange(i * 2),
                      child: Container(
                        width: width,
                        constraints: const BoxConstraints(minHeight: 80),
                        padding: const EdgeInsets.symmetric(vertical: 7),
                        decoration: BoxDecoration(
                          color: value == i * 2 ? Colors.white : refCream,
                          borderRadius: BorderRadius.circular(13),
                          border: Border.all(
                            color: value == i * 2 ? refGreen : refBorder,
                            width: value == i * 2 ? 2 : 1.5,
                          ),
                        ),
                        child: Column(
                          children: [
                            RefFace(
                              level: i,
                              color: const [
                                refGood,
                                Color(0xff72a144),
                                refGold,
                                Color(0xffd87a25),
                                Color(0xffd34b2d),
                                refRed,
                              ][i],
                            ),
                            Text('${i * 2}', style: refType(16, bold: true)),
                          ],
                        ),
                      ),
                    ),
                  ),
              ],
            );
          },
        ),
        const SizedBox(height: 7),
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(rightLabel, style: refType(14, color: refMuted)),
            Text(leftLabel, style: refType(14, color: refMuted)),
          ],
        ),
      ],
    ),
  );
}

class RefFace extends StatelessWidget {
  final int level;
  final Color color;
  const RefFace({super.key, required this.level, required this.color});
  @override
  Widget build(BuildContext context) => CustomPaint(
    size: const Size.square(29),
    painter: _FacePainter(level, color),
  );
}

class _FacePainter extends CustomPainter {
  final int level;
  final Color color;
  _FacePainter(this.level, this.color);
  @override
  void paint(Canvas c, Size s) {
    c.translate(s.width / 2, s.height / 2);
    c.drawCircle(Offset.zero, s.width / 2, Paint()..color = color);
    final white = Paint()..color = Colors.white;
    c.drawCircle(const Offset(-4.5, -3), 1.5, white);
    c.drawCircle(const Offset(4.5, -3), 1.5, white);
    final mouth = Paint()
      ..color = Colors.white
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..strokeCap = StrokeCap.round;
    if (level == 2) {
      c.drawLine(const Offset(-4, 5), const Offset(4, 5), mouth);
    } else if (level < 2) {
      c.drawArc(
        const Rect.fromLTWH(-6, -1, 12, 11),
        .1 * math.pi,
        .8 * math.pi,
        false,
        mouth,
      );
    } else {
      c.drawArc(
        const Rect.fromLTWH(-6, 3, 12, 10),
        1.1 * math.pi,
        .8 * math.pi,
        false,
        mouth,
      );
      if (level == 5) c.drawCircle(const Offset(-8, 3), 1.4, white);
    }
  }

  @override
  bool shouldRepaint(_FacePainter old) =>
      old.level != level || old.color != color;
}

class ComparisonMetric extends StatelessWidget {
  final String label, unit;
  final IconData icon;
  final num? before, after;
  const ComparisonMetric({
    super.key,
    required this.label,
    required this.unit,
    required this.icon,
    this.before,
    this.after,
  });
  @override
  Widget build(BuildContext context) {
    final maximum = math.max(before?.toDouble() ?? 0, after?.toDouble() ?? 0);
    return RefPanel(
      padding: const EdgeInsets.fromLTRB(13, 12, 13, 9),
      radius: 18,
      child: Column(
        children: [
          Row(
            children: [
              Icon(icon, color: refGold, size: 21),
              const SizedBox(width: 8),
              Expanded(child: Text(label, style: refType(19, bold: true))),
              if (after != null)
                Container(
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 2,
                  ),
                  decoration: BoxDecoration(
                    color: const Color(0xffe0ece3),
                    borderRadius: BorderRadius.circular(20),
                  ),
                  child: Text(
                    before != null && after! > before! ? 'أفضل' : 'تم القياس',
                    style: refType(12, color: refGood, bold: true),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 8),
          for (final row in [
            (before, const Color(0xffe9dabc)),
            (after, refGold),
          ])
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 3),
              child: Row(
                textDirection: TextDirection.ltr,
                children: [
                  SizedBox(
                    width: 55,
                    child: Text(
                      row.$1 == null ? '—' : '${row.$1}',
                      style: refType(15, bold: true),
                    ),
                  ),
                  Expanded(
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(12),
                      child: LinearProgressIndicator(
                        value: row.$1 == null || maximum == 0
                            ? 0
                            : row.$1!.toDouble() / maximum,
                        minHeight: 17,
                        color: row.$2,
                        backgroundColor: const Color(0xfff2ebdf),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          Align(
            alignment: AlignmentDirectional.centerEnd,
            child: Text('الوحدة: $unit', style: refType(11, color: refMuted)),
          ),
        ],
      ),
    );
  }
}
