import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'data/mobile_client.dart';
import 'features/welcome.dart';
import 'mobile_theme.dart';
import 'reference_screens.dart';

void main() => runApp(const JahizApp());

class JahizApp extends StatefulWidget {
  final MobileClient? client;
  const JahizApp({super.key, this.client});
  @override
  State<JahizApp> createState() => _JahizAppState();
}

class _JahizAppState extends State<JahizApp> {
  late final client = widget.client ?? MobileClient();
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'جاهز',
    debugShowCheckedModeBanner: false,
    locale: const Locale('ar'),
    supportedLocales: const [Locale('ar')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: mobileTheme(),
    home: FirstRunWelcome(
      useAndroidStore: client.durable,
      child: AccountShell(client: client),
    ),
  );
}
