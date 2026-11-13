# Vérifications — 13 novembre 2026

## Mise à jour noir/or et serveur LAN

- **Docker actif et vérifié** : services `db`, `api` et `web` sains. Le volume PostgreSQL existant a été conservé.
- Site compilé servi par **Nginx** : `http://localhost:8080` et `http://192.168.137.1:8080`.
- Connexion et consultation des dossiers vérifiées via le proxy `/api` sur ces deux adresses. API mobile vérifiée sur `http://192.168.137.1:8000/health`.
- **2 tests navigateur réussis sur le site Docker**, dont chargement effectif de Manrope, intervention, navigation à 390 px et bascule RTL sans débordement.
- Flutter : analyse sans problème, test RTL/accessibilité réussi, APK Android debug et version web compilées.
- L'inspection de **l'APK réellement produite** confirme l'adresse `http://192.168.137.1:8000/api` et la présence du même fichier Cairo que la source.
- Captures desktop, mobile web et entrée Flutter mises à jour et inspectées. Noir/or appliqué aux deux applications ; Cairo/Manrope auto-hébergées.
- Contrastes calculés : bouton principal **9,74:1**, corps de texte **16,38:1**, texte secondaire **8,39:1**, alerte critique **8,91:1**.

Vérifications reproductibles : `tools/check_docker_site.py`, `tools/check_mobile_apk.py`, `JAHIZ_TEST_URL=http://127.0.0.1:8080` pour Playwright. Le contrôle depuis un téléphone physique reste à faire ; les requêtes vers l'IP LAN ont été effectuées depuis le PC.

Les résultats ci-dessous décrivent la validation initiale, avant cette mise à jour Docker/LAN.

## Validation initiale

| Vérification | Résultat |
|---|---|
| Backend `pytest backend/tests -q` | **31 tests réussis** |
| TypeScript et build Vite | **Réussis**, build de production généré dans `web/dist` |
| Playwright dashboard | **2 tests réussis** : recherche, dossier, intervention ; navigation mobile 390 px, RTL, absence de débordement |
| `flutter analyze` | **Aucun problème détecté** |
| `flutter test` | **1 test réussi** : RTL, information de démonstration, action principale ≥64 dp |
| Flutter web release | **Compilé**, ressources CanvasKit locales, testé dans Chrome |
| Flutter Android debug | **APK générée** : `mobile/build/app/outputs/flutter-apk/app-debug.apk` |
| Scénario Flutter → API → dashboard | **Réussi**, sur base isolée `tmp/e2e.db` |
| Migration Alembic SQLite | **Appliquée** sur base de développement et sur base isolée fraîche |
| Migration PostgreSQL | **SQL produit en mode offline**, pas de connexion serveur |
| Syntaxe Docker Compose | **Configuration validée** avec `.env.example` ; avertissement d'accès au fichier Docker utilisateur sans effet sur cette vérification |
| Docker / PostgreSQL live | **Non vérifié** : moteur Docker non démarré sur la machine |
| Installation et utilisation sur téléphone Android | **Non vérifiées** : aucun appareil physique piloté |

## Preuve du parcours prioritaire

Le script `web/tests/mobile-flow.mjs` a piloté les commandes accessibles de la **version Flutter compilée**, sans injecter de rapport depuis le test : connexion, consentement, séance simulée, effort, douleur 4/10, enregistrement. Le backend a enregistré le rapport, appliqué R4, suspendu Ahmed et créé l'alerte. L'interface web a affiché cette alerte puis enregistré une intervention avec orientation vers le référent.

Le test a été repris après un délai dépassé lors d'une capture d'écran facultative, alors que la déclaration Flutter avait déjà réussi. La reprise a utilisé la suspension existante pour terminer l'intervention ; elle n'a ni réinitialisé le dossier ni contourné l'arrêt. Le script gère cette reprise explicite. Pour un nouveau parcours complet, utiliser une nouvelle base synthétique selon le README.

Les tests backend vérifient indépendamment la persistance de la suspension après clôture et l'impossibilité de la contourner avec une attribution de programme ou une validation Admin.

## Captures inspectées

- `dashboard-desktop.png` : données chargées, alertes et dossiers.
- `dashboard-mobile.png` : écran 390 px après correction d'un libellé lecteur d'écran qui causait un débordement.
- `flutter-entry.png` : interface RTL, grands boutons, audio et compte fictif.
- `flutter-alert.png` : arrêt affiché après déclaration NRS 4/10.
- `intervention-flutter.png` : dashboard après enregistrement du suivi du cas Flutter.

## Corrections de compilation

Windows stocke les plugins Flutter sur C: et le projet sur D:. Les caches Kotlin incrémentaux ont échoué sur cette différence de racines. `kotlin.incremental=false` et l'exécution en processus ont permis la compilation Android. Le plugin `flutter_tts` émet un avertissement concernant une future migration Kotlin ; il ne bloque pas cette APK. Les tests FastAPI émettent un avertissement de dépréciation du client de test httpx, sans échec.

La première APK ciblait l'émulateur `10.0.2.2:8000`. **L'APK actuelle utilise 192.168.137.1:8000**, avec Cairo intégrée. La redirection USB et les autres adresses restent possibles via `--dart-define=API_URL=…`, comme indiqué dans le README. La disponibilité effective d'une voix darija sur appareil reste à vérifier.

## Limites de validation

Ces vérifications prouvent le fonctionnement technique sur données fictives. Elles ne valident ni un protocole médical, ni les performances de l'IA sur des personnes réelles, ni l'accessibilité auprès d'utilisateurs âgés. Les consignes gestuelles détaillées et les paramètres individuels restent à faire valider. L'application ne lève jamais automatiquement une suspension.
