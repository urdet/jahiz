# JAHIZ — جاهز

> Current web/product requirements: [docs/PRODUCT.md](docs/PRODUCT.md) and [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md), implementation dated 2026-12-05. They supersede conflicting web direction below. Historical context and mobile constraints are retained; The current implementation does not modify mobile.

## Platform
adaptive

## Stack
Flutter Android, React TypeScript Tailwind/shadcn, FastAPI SQLAlchemy PostgreSQL.

## Users
Pèlerins fictifs de 55–80 ans, parfois analphabètes, arabophones/darijophones ; encadrants et administrateurs francophones.

## Product Purpose
Préparer fonctionnellement le pèlerin sous supervision humaine. Démonstration : séance → déclaration → règle → alerte → intervention.

## Constraints
Données synthétiques uniquement. Aucun diagnostic. Six règles fournies par l'utilisateur et documents dans documents/. Seuils indicatifs PENDING_MEDICAL_VALIDATION. Augmentation toujours soumise à validation humaine. Admin sans autorité médicale implicite.

## Accessibility
Mobile RTL, commandes de 56 dp minimum, audio, vocabulaire simple, accompagnant et navigation guidée. Web clavier, contraste et états explicites.

## Brand Commitments
Web encadrant et administrateur : identité émeraude et ivoire approuvée par l'utilisateur, émeraude profonde #003F2F et primaire #075B42, fond #FAF7F0, cartes blanches, accents or #D8A03F, texte #17352C, secondaire #726D64 et bordures #E9E1D5. Arabe RTL par défaut avec navigation à droite ; français et anglais LTR avec navigation à gauche. Typographie locale Cairo pour l'arabe, Manrope pour le français et l'anglais.

Mobile Flutter : la demande actuelle rejette la précédente refonte et désigne la planche fournie de huit écrans comme autorité visuelle. Vert #12332F, or #C58B2B, crème #F7F0E3 et rouge de sécurité #B42318 ; titres Tajawal ExtraBold, corps Cairo de 17–20 sp, titres principaux de 30–40 sp et actions de pied de page dorées de 60 dp minimum. Cartes blanches arrondies, motifs islamiques de deux carrés limités aux en-têtes, arche et géométrie de la Kaaba à l'accueil remplacent la direction photographique précédente. Arabe RTL, audio, accompagnement et supervision humaine restent requis. Une seule page réunit effort et douleur ; navigation programme, séance, progrès et Hajj. L'illustration transparente `exercise-reference.webp` et l'icône de lancement fournie sur fond blanc sont conservées. Les brouillons de mesures restent PENDING_REVIEW et ne créent aucune évaluation clinique autorisée. Les comparaisons utilisent les données enregistrées ; un pourcentage éventuel décrit l'objectif de marche, jamais une aptitude clinique. Le système web reste inchangé. Voir `docs/mobile-redesign.md` pour le périmètre et les limites de vérification.

## Deployment
Web, API et PostgreSQL exécutés dans Docker Compose. Adresse serveur mobile du réseau local : 192.168.137.1, API sur 8000, dashboard sur 8080. Les données PostgreSQL existantes sont conservées.
