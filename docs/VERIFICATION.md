# Current implementation verification — 2026-12-05

Current evidence supersedes historical deployment/test claims below.

| Check | Result |
|---|---|
| `.venv/Scripts/python -m pytest backend/tests -q` | 61 passed in 116.95s; one upstream deprecation warning |
| TypeScript/Vite production build | Passed in the isolated browser runner |
| All Playwright specs | 14 passed; Chrome, one worker, fresh migrated/seeded synthetic database |
| API restart persistence | Active exercise library and uploaded PNG bytes unchanged; stable-secret token remains valid |
| Migrations | 0001–0005 upgrade/downgrade, data preservation and head metadata checked by backend tests |
| Concurrency | Independent SQLite transactions cover last capacity slot and reminder duplicate prevention; PostgreSQL not run |
| Protected files | 55 manifest entries, 0 changes relative to the preserved baseline; includes mobile, retained data/secrets and index |
| Whitespace | `git diff --check` passed |

Run: `.venv/Scripts/python tools/verify_platform.py`. It builds, creates an isolated SQLite file, migrates/seeds, starts only its own API/preview, sets an explicit Playwright URL, runs all specs, restarts the API for persistence confirmation and stops its processes. Latest full-suite artifacts: `tmp/implementation/checks-f5ef34a2/`. Browser writes must never target retained data. Screenshots: `.impeccable/review/final/`; landing captures: `.impeccable/review/landing-final-*.png`.

Coverage includes all 17 major desktop destinations; 1440/1024/390 responsive checks; homepage assets/APK/anchors/reduced motion; supervisor CRUD/assignment/cohorts; dynamic content versions/builders; questionnaire and reviewed assessments/category; compatible comparison; 14-day copying and immutable source template; activation, zero pain, critical suspension and non-resumption after resolution; scoped two-way messaging; reminder action; role/API authorization; same-tab account replacement; delayed old responses; non-JSON 401 invalidation; unavailable/retry dashboard state. Scoped Cairo headings/Tajawal body loading is asserted, alongside keyboard skip-link route preservation and compact menu dismissal/focus return.

The final correction pass confirmed mobile table containment and horizontal scrolling, RTL fractions, truthful historic labels/version numbers, save feedback, public anchors, favicon and legacy-font isolation. Captures and browser checks are synthetic demonstration evidence, not professional validation.

PostgreSQL verification was attempted but Docker's daemon pipe was unavailable. SQLite success does not establish PostgreSQL row-lock/capacity guarantees. Email/push providers and an external reminder schedule remain deployment work; Flutter was not changed or retested for new endpoints. Known development credentials must remain confined to synthetic demonstration use.

## Exercise editor verification

The current 14-case suite adds local file upload, disabled save during upload, live preview, YouTube embed URL, broken-image error, compact layouts and immutable media version history. YouTube transport is mocked to keep verification deterministic; real video availability remains controlled by its owner. Additional real Chrome MediaRecorder WebM upload and native 160×100 decode passed against a separate disposable stack (`tmp/implementation/checks-e9d94edb/`).

Eight upload backend cases are included in the 61-test total. Compose configuration validates with `docker compose config --quiet`; live Compose/Nginx runtime was not exercised. Nginx is configured for 101 MiB streaming upload requests, with stricter API file limits. Screenshots: `.impeccable/review/exercise-editor/`. All temporary verification servers were stopped.

## Exercise navigation follow-up

Added in-form Next/Previous navigation, removed the floating bottom action bar and moved saving/cancellation to Review. Production build and all 14 browser cases passed (1.8m), including Next progression, upload blocking, version saving and absence of the removed bar. Desktop capture confirms Next below the safety instructions.

## Historical records

# Vérifications — 13 novembre 2026

> Historical verification record. Current Phase-1 evidence (2026-12-04), isolated test setup and remaining limits: [CLEANUP_REPORT.md](CLEANUP_REPORT.md). Counts, addresses and deployment claims below are historical, not a current runtime guarantee.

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
