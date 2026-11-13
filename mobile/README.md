# JAHIZ Mobile — جاهز

Application Flutter accessible, arabe RTL, audio et mode accompagnant. Thème noir et or, police Cairo embarquée.

Serveur par défaut : **http://192.168.137.1:8000/api**, défini dans `JahizApi.base` (`lib/main.dart`). Le téléphone doit être connecté au réseau / point d'accès du PC.

Lancer `docker compose up -d --build` depuis la racine. Depuis ce dossier : `flutter pub get`, puis `flutter run` ou `flutter build apk --debug --dart-define=API_URL=http://192.168.137.1:8000/api`.

APK : `build/app/outputs/flutter-apk/app-debug.apk`. Voir [le guide complet](../README.md) et [le déploiement réseau](../docs/DEPLOYMENT.md).

## Documentation Flutter

This project is a starting point for a Flutter application.

A few resources to get you started if this is your first Flutter project:

- [Learn Flutter](https://docs.flutter.dev/get-started/learn-flutter)
- [Write your first Flutter app](https://docs.flutter.dev/get-started/codelab)
- [Flutter learning resources](https://docs.flutter.dev/reference/learning-resources)

For help getting started with Flutter development, view the
[online documentation](https://docs.flutter.dev/), which offers tutorials,
samples, guidance on mobile development, and a full API reference.
