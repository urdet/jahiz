# JAHIZ — جاهز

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
Identité noir et or demandée par l'utilisateur. Typographie locale Manrope/Cairo, prise en charge du français et de l'arabe.

## Deployment
Web, API et PostgreSQL exécutés dans Docker Compose. Adresse serveur mobile du réseau local : 192.168.137.1, API sur 8000, dashboard sur 8080. Les données PostgreSQL existantes sont conservées.
