import 'package:flutter/material.dart';

const mobileForest = Color(0xff064d38);
const mobileGreen = Color(0xff126343);
const mobileEmerald = Color(0xff21966b);
const mobileCanvas = Color(0xfffaf8f2);
const mobileSand = Color(0xfff1ebe1);
const mobileGold = Color(0xffd9a441);
const mobileMuted = Color(0xff59635e);
const mobileInk = Color(0xff202b28);
const mobileError = Color(0xffc03339);
const mobileGutter = 24.0;
const mobileTouch = 48.0;
const mobileCardRadius = 20.0;
const _outline = Color(0xffa6aaa2);

ThemeData mobileTheme() {
  final buttonShape = RoundedRectangleBorder(
    borderRadius: BorderRadius.circular(16),
  );
  final fieldBorder = OutlineInputBorder(
    borderRadius: BorderRadius.circular(12),
    borderSide: const BorderSide(color: _outline),
  );
  return ThemeData(
    useMaterial3: true,
    fontFamily: 'Cairo',
    scaffoldBackgroundColor: mobileCanvas,
    colorScheme: ColorScheme.fromSeed(seedColor: mobileGreen).copyWith(
      primary: mobileGreen,
      onPrimary: Colors.white,
      primaryContainer: const Color(0xffdcece4),
      onPrimaryContainer: mobileForest,
      secondary: mobileForest,
      secondaryContainer: const Color(0xffdfede5),
      onSecondaryContainer: mobileForest,
      tertiary: const Color(0xff79531b),
      tertiaryContainer: const Color(0xfff5e7c8),
      error: mobileError,
      surface: mobileCanvas,
      surfaceContainerLow: Colors.white,
      surfaceContainerHighest: mobileSand,
      onSurface: mobileInk,
      onSurfaceVariant: mobileMuted,
      outline: _outline,
    ),
    textTheme: const TextTheme(
      headlineLarge: TextStyle(
        fontSize: 30,
        fontWeight: FontWeight.w700,
        height: 1.4,
      ),
      titleLarge: TextStyle(
        fontSize: 26,
        fontWeight: FontWeight.w700,
        height: 1.45,
      ),
      titleMedium: TextStyle(
        fontSize: 20,
        fontWeight: FontWeight.w600,
        height: 1.5,
      ),
      bodyLarge: TextStyle(fontSize: 18, height: 1.55),
      bodyMedium: TextStyle(fontSize: 16, height: 1.6),
      bodySmall: TextStyle(fontSize: 14, height: 1.55),
    ),
    appBarTheme: const AppBarTheme(toolbarHeight: 56),
    cardTheme: CardThemeData(
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(mobileCardRadius),
      ),
    ),
    navigationBarTheme: const NavigationBarThemeData(height: 64),
    progressIndicatorTheme: const ProgressIndicatorThemeData(
      color: mobileEmerald,
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        minimumSize: const Size(mobileTouch, mobileTouch),
        shape: buttonShape,
        textStyle: const TextStyle(
          fontFamily: 'Cairo',
          fontSize: 16,
          fontWeight: FontWeight.w700,
        ),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(mobileTouch, mobileTouch),
        shape: buttonShape,
        side: const BorderSide(color: mobileGreen),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        minimumSize: const Size(mobileTouch, mobileTouch),
      ),
    ),
    iconButtonTheme: IconButtonThemeData(
      style: IconButton.styleFrom(
        minimumSize: const Size(mobileTouch, mobileTouch),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      border: fieldBorder,
      enabledBorder: fieldBorder,
      filled: true,
      fillColor: Colors.white,
    ),
  );
}
