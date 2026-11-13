# Référentiel et décisions

Les fichiers originaux sont conservés dans `documents/`. L'extraction reproductible se trouve dans `tools/extract_sources.py` (dépendances documentaires facultatives : pypdf, python-pptx).

| Élément | Source | Implémentation |
|---|---|---|
| R1–R6, seuils RPE/NRS, 10 %, inactivité | `Presentation_Defi_Jahiz_MVP_4semaines_AR (2).pptx`, diapositive 14, tableau | `shared/rules/v1.json`, `backend/rules/engine.py` |
| Priorité de l'humain, IA de classement mesurée | Même présentation, diapositive 16 | `backend/ai/prioritizer.py` |
| Six capacités, tests fonctionnels | `دليل مسار الحاج والتأهيل الحركي الوظيفي + النماذج.pdf`, p.14, p.25 | Évaluations T0/T1 |
| Marche, station debout avec transfert de poids, lever du sol avec/sans aide, équilibre/déplacement | Même guide, p.24 | Catalogue des activités et libellés arabes repris du guide |
| Critères d'arrêt immédiat | Même guide p.25 ; présentation diapositive 14 | Endpoint `/danger`, règle STOP prioritaire |
| Contenu à faire valider par un spécialiste | Même guide p.24 ; présentation diapositives 10–11 | Séances explicitement simulées, aucune prescription |

Les six règles sont confirmées par la clarification utilisateur du 13 novembre 2026 et par le tableau extrait de la présentation. L'extraction des PDF du kit comporte des caractères non décodables ; le tableau de la présentation et le guide sont les sources opérationnelles lisibles.

## Informations absentes : aucune invention

- Aucune durée, intensité, fréquence ou répétition d'entraînement approuvée pour un pèlerin individuel. `target_seconds` reste null. Le chronomètre mesure le temps écoulé d'une **simulation**.
- Aucune amplitude de réduction R3. Le moteur demande une réduction à définir humainement, sans appliquer de pourcentage inventé.
- Aucun objectif 6MWT universel. R6 compare à l'objectif individuel saisi au T0. Sans cet objectif, la décision est impossible et expliquée.
- Aucun numéro de référent fourni. Le mobile enregistre une demande interne et explique qu'une prise de contact extérieure par le proche reste nécessaire ; aucune promesse de réponse immédiate.
- Aucune validation médicale des seuils. Tous conservent le statut `PENDING_MEDICAL_VALIDATION`.
- R3 observe les deux dernières séances dans ce MVP ; la fenêtre exacte d'interprétation du terme « deux séances » doit être confirmée avec le spécialiste avant activation réelle.

## Configuration

Le moteur charge `shared/rules/v1.json`. Les paramètres de comparaison sont lus dans cette configuration, et chaque décision sauvegarde sa version et ses entrées. Une modification exige une nouvelle version du fichier, revue et tests. Le dashboard permet de déposer des propositions versionnées qui restent des brouillons, sans activation ni validation médicale par l'administrateur.

## Arrêt et reprise

Un arrêt est persistant. La clôture d'une alerte, l'IA, l'attribution de programme et l'approbation d'une augmentation ne lèvent jamais la suspension. Une procédure clinique de reprise n'étant pas fournie, aucune reprise n'est implémentée. La validation humaine de R1 est enregistrée, sans appliquer de charge à un programme non validé. R6 propose une fin ou un nouveau cycle, sans déclarer une aptitude médicale.
