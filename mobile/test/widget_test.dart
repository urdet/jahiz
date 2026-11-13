import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:jahiz_mobile/main.dart';

void main() {
  testWidgets('RTL entry includes demo and accessible action', (tester) async {
    await tester.pumpWidget(const JahizApp());
    expect(find.text('تجربة فقط · معلومات وهمية'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('ندخل للتجربة'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('ندخل للتجربة'), findsOneWidget);
    expect(
      Directionality.of(tester.element(find.byType(Scaffold))),
      TextDirection.rtl,
    );
    final button = find
        .ancestor(
          of: find.text('ندخل للتجربة'),
          matching: find.byWidgetPredicate((w) => w is FilledButton),
        )
        .first;
    expect(tester.getSize(button).height, greaterThanOrEqualTo(64));
  });
}
