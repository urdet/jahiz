# JAHIZ — جاهز

> Full admin/supervisor web and additive backend implemented under the 2026-12-04 follow-up. Current [product](docs/PRODUCT.md), [design](docs/DESIGN_SYSTEM.md), [contracts](docs/API_CONTRACTS.md), [status](docs/TASKS.md) and [verification](docs/VERIFICATION.md). Apply migrations through0005 before launch. Existing mobile and retained data are preserved; earlier deployment notes below remain contextual.

Nouveau parcours : [inscription, questionnaire et groupes supervisés](docs/enrollment-and-cohorts.md). La page publique est à `/`, l’espace professionnel à `/#login`. Appliquer `alembic -c backend/alembic.ini upgrade head` avant de lancer la nouvelle version.

MVP intégré de préparation fonctionnelle des pèlerins : **Flutter Android**, **React / TypeScript / Tailwind / composants shadcn**, **FastAPI / SQLAlchemy / PostgreSQL**. Données exclusivement fictives. Aucun diagnostic ni prescription automatisée.

Le parcours prioritaire fonctionne sur une séance de **simulation**, sans durée d'exercice inventée : consultation mobile → déclaration RPE/NRS → R4 ou arrêt → alerte explicable → intervention humaine tracée.

## Démarrage rapide local (PowerShell)

Depuis la racine :

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
.\.venv\Scripts\alembic -c backend/alembic.ini upgrade head
.\.venv\Scripts\python -m backend.seed
$env:DEMO_MODE = 'true'
.\.venv\Scripts\python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Ce mode utilise `jahiz.db` SQLite pour se lancer sans Docker. L'application n'initialise ni ne peuple silencieusement une base au démarrage. Les migrations et le seed sont explicites et le seed est idempotent.

Dans un second terminal :

```powershell
cd web
npm.cmd ci
npm.cmd run dev
```

Dashboard : **http://127.0.0.1:5173**. Documentation API : **http://127.0.0.1:8000/docs**.

## Exercise editor and uploaded media

Admin → مكتبة التمارين → إضافة تمرين / تعديل. The editor has four sections, a live phone preview and section navigation and Review saving. In الوسائط, choose files from your PC or paste a YouTube/direct media link. JPEG/PNG/WebP: 10 MiB; GIF: 20 MiB; MP4/WebM: 100 MiB. Install the updated backend requirements or rebuild the API/web images. No new migration is required for media uploads.

Local uploads persist in `var/media/` or `JAHIZ_MEDIA_DIR`. Compose uses the additional `exercise_media` volume. Preserve/back up this volume alongside the database. See [exercise workspace](docs/exercise-editor.md).

## Current verification and reminders

```powershell
.\.venv\Scripts\python -m pytest backend/tests -q
cd web
npm.cmd run build
cd ..
.\.venv\Scripts\python tools/verify_platform.py
```

The browser runner creates, migrates and seeds its own synthetic database and stops only its own servers. Never aim mutating browser tests at retained data. Screenshots: `.impeccable/review/final/`.

For daily reminders, schedule `.venv\Scripts\python tools/dispatch_reminders.py` with an explicitly selected `DATABASE_URL` after migration. It dispatches once per invocation with durable duplicate protection and timezone handling. Administrators can also dispatch today's reminders in Settings. Email/push need configured providers; the current external delivery status is blocked.

## PostgreSQL avec Docker Compose

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Remplacer POSTGRES_PASSWORD et JWT_SECRET par des valeurs aléatoires dans .env.
docker compose up -d --build
```

Docker Desktop doit être démarré. Compose exécute **PostgreSQL + FastAPI + le dashboard compilé servi par Nginx**. Le backend applique Alembic et charge les profils fictifs de façon idempotente. La base persiste dans un volume, sans port PostgreSQL exposé. Ne pas remplacer un `.env` existant ni effacer le volume pour une mise à jour.

- Site sur le PC : **http://localhost:8080**.
- Site depuis le même réseau / point d'accès : **http://192.168.137.1:8080**.
- API pour Flutter : **http://192.168.137.1:8000/api**.
- Vérification réseau : **http://192.168.137.1:8000/health**.

Nginx transmet `/api/…` à `api:8000` dans le réseau Docker : le navigateur utilise la même origine pour le site et les appels API. Aucun réglage d'IP dans le JavaScript web n'est nécessaire. Le web de développement sur 5173 reste facultatif.

Les ports 8080 et 8000 écoutent sur toutes les interfaces pour le téléphone. `JAHIZ_BIND_ADDRESS=127.0.0.1` dans `.env` limite l'accès au PC ; `JAHIZ_WEB_PORT` permet de changer le port web. Le téléphone doit être connecté au réseau/point d'accès de ce PC. Si Windows bloque les connexions entrantes, autoriser les ports TCP 8000 et 8080 sur ce réseau local. `DEMO_MODE` reste réservé à la compétition ; ne pas publier ce déploiement sur Internet.

## Mobile Flutter

```powershell
cd mobile
flutter pub get
# Adresse par défaut, également utilisée par l'APK fournie.
flutter run --dart-define=API_URL=http://192.168.137.1:8000/api
```

Pour un téléphone Android connecté par USB :

```powershell
adb reverse tcp:8000 tcp:8000
flutter run --dart-define=API_URL=http://127.0.0.1:8000/api
```

L'APK générée se trouve dans `mobile/build/app/outputs/flutter-apk/app-debug.apk` et la derni?re compilation de livraison utilise **127.0.0.1:8000 via USB** (`adb reverse tcp:8000 tcp:8000`). La configuration est dans `JahizApi.base` de `mobile/lib/main.dart`. Pour changer d'adresse, utiliser `--dart-define=API_URL=…` et reconstruire l'application. Pour un émulateur : `http://10.0.2.2:8000/api`. Pour un téléphone avec redirection USB : `flutter build apk --debug --dart-define=API_URL=http://127.0.0.1:8000/api`.

Le HTTP local est autorisé uniquement dans la variante **debug**. Une version de production doit utiliser HTTPS. Compilation Android : `flutter build apk --debug`.

Alternative de démonstration avec le même code Flutter :

```powershell
flutter run -d chrome --web-port 8081 --dart-define=API_URL=http://192.168.137.1:8000/api
```

Si les ressources web externes sont bloquées : `flutter build web --no-web-resources-cdn --no-wasm-dry-run`, puis `python -m http.server 8081 --directory build/web --bind 127.0.0.1`. Le port 8080 appartient désormais au dashboard Docker. Les polices Manrope/Cairo sont intégrées localement. La voix darija dépend des voix disponibles sur l'appareil. Aucune connexion externe à un modèle IA n'est nécessaire.

## Comptes fictifs

Mot de passe commun : **`Jahiz-Demo-2026!`**.

| Compte | Périmètre |
|---|---|
| `admin@jahiz.example` | Gestion globale ; aucune habilitation médicale |
| `encadrant@jahiz.example` | Salma, dossiers 1–10 ; habilitation explicite fictive |
| `encadrant2@jahiz.example` | Youssef, dossiers 11–12 ; aucune habilitation |

Le login mobile de démonstration emploie le compte encadrant prérempli et délivre un jeton distinct, limité au **dossier fictif d'Ahmed (#1)**. Il ne permet pas de choisir librement un autre dossier. Ce mécanisme de compétition doit être remplacé par un enrôlement réel avant tout pilote.

## Scénario de démonstration

1. Ouvrir le dashboard avec le compte de Salma. Ahmed est présent sans alerte ; d'autres cas fictifs illustrent R4 et R5.
2. Ouvrir Flutter, entrer dans la démonstration, écouter et accepter le consentement.
3. Choisir « نشوف الحصة ديالي », puis terminer la **simulation**. Aucun exercice réel n'est prescrit.
4. Déclarer l'effort puis porter la douleur à **4/10** avec le bouton « + » et enregistrer.
5. Flutter affiche l'arrêt. L'API suspend le dossier et crée l'alerte **R4**, avec raison, version de règle et classement IA subordonné à la sécurité.
6. Actualiser le dashboard (automatique toutes les 30 s), ouvrir l'alerte d'Ahmed, saisir le contact et l'orientation, enregistrer l'intervention.
7. Vérifier l'historique et l'audit. La clôture de l'alerte **ne lève pas** la suspension.

Pour rejouer sans effacer l'audit, créer une nouvelle base de démonstration : arrêter l'API, définir `$env:DATABASE_URL='sqlite:///./jahiz-demo-2.db'`, puis appliquer migration et seed et relancer. Ne pas utiliser de données réelles.

## Vérifications

```powershell
.\.venv\Scripts\python -m pytest backend/tests -q
.\.venv\Scripts\python -m backend.ai.prioritizer
cd web
npm run build
# Backend et serveur Vite démarrés :
npx playwright test
cd ../mobile
flutter analyze
flutter test
flutter build web --release --no-web-resources-cdn --no-wasm-dry-run
```

Les tests navigateur emploient Chrome installé à son emplacement Windows standard (adapter `web/playwright.config.ts` ailleurs). Ils ajoutent une intervention fictive ; les tests backend utilisent une base isolée en mémoire. La vérification Flutter vérifie RTL et taille du bouton principal. Les tests métier couvrent seuils et priorités, consentement, validation, RBAC, doublons et arrêt persistant.

Le scénario UI intégré est fourni dans `web/tests/mobile-flow.mjs`. Pour le rejouer, utiliser une base synthétique fraîche, lancer le dashboard et l'API Docker, servir `mobile/build/web` sur le port 8081, puis exécuter `node tests/mobile-flow.mjs` depuis `web`. `JAHIZ_TEST_URL` et `JAHIZ_MOBILE_URL` permettent de changer les URL de test. La vérification en lecture seule du jeu isolé initial (`tmp/e2e.db`) s'exécute depuis la racine avec `python -m tools.verify_demo`.

Vérifications du déploiement réseau : `python tools/check_docker_site.py`. Vérification de l'adresse et de la police dans l'APK construite : `python tools/check_mobile_apk.py`.

## Structure et documentation

```text
backend/  api, core, models, schemas, services, rules, ai, migrations, tests
web/      dashboard React, composants ui, tests Playwright
mobile/   application Flutter, Android, version web et test widget
shared/   règles JSON versionnées
documents/ sources fournies, conservées
docs/     architecture, référentiel, carte du modèle, vérifications
```

- [Architecture et contrats API](docs/ARCHITECTURE.md)
- [Sources, règles et informations absentes](docs/REFERENTIEL.md)
- [Carte du modèle et limites](docs/MODEL_CARD.md)
- [Journal des décisions IA de construction](docs/AI_USAGE.md)
- [État des vérifications](docs/VERIFICATION.md)

Les seuils sont **`PENDING_MEDICAL_VALIDATION`**. Une hausse de charge est toujours une proposition humaine ; aucun paramètre d'exercice non fourni n'est inventé. R3 ne peut appliquer une réduction chiffrée sans amplitude validée. Les originaux donnent des exemples d'activités, pas un protocole individuel exploitable. Le contenu guidé des exercices, les médias validés, l'identité réelle, la traduction web intégrale et une procédure clinique de reprise restent nécessaires avant un pilote.
