# Architecture MVP

```mermaid
flowchart LR
 M[Flutter RTL + audio] -->|JWT mobile limité au dossier| A[FastAPI / OpenAPI]
 W[React Admin / Encadrant] -->|JWT staff + RBAC| A
 A --> D[(PostgreSQL / SQLAlchemy)]
 A --> R[Règles déterministes versionnées]
 R --> S[Arrêt persistant / propositions]
 S --> I[IA : classement complémentaire]
 I --> H[Décision et intervention humaines]
 H --> D
```

## Contrats

OpenAPI dynamique : `http://127.0.0.1:8000/docs`, schéma `http://127.0.0.1:8000/openapi.json`. Tous les endpoints métier sont sous `/api`.

| Opération | Endpoint | Autorisation |
|---|---|---|
| Connexion staff | POST `/auth/login` | E-mail/mot de passe |
| Dossiers / fiche | GET `/pilgrims`, `/pilgrims/{id}` | Admin tous ; encadrant affectés |
| Alertes / suivi | GET `/alerts`, POST `/alerts/{id}/interventions` | Même périmètre |
| T0/T1 | POST `/pilgrims/{id}/assessments` | Périmètre + habilitation explicite |
| Catalogue / attribution | GET `/programs`, POST `/pilgrims/{id}/program` | Staff, suspension respectée |
| Absences | POST `/follow-up/inactivity` | Staff, périmètre, idempotence des alertes ouvertes |
| Audit, règles, IA | GET `/audit`, `/rules`, `/ai/metrics` | Staff, audit filtré |
| Comptes, affectations | `/users`, `/pilgrims/{id}/assignment` | Admin |
| Entrée démo mobile | POST `/demo/mobile-login` | `DEMO_MODE=true`, compte démo authentifié, dossier 1 fixe |
| Dossier mobile | GET `/mobile/{id}` | Jeton pèlerin du même dossier |
| Consentement / état | POST `/mobile/{id}/consent`, `/checkin` | Même dossier |
| Déclaration | POST `/mobile/{id}/sessions/{sid}/report` | Consentement, séance non déclarée, absence de suspension |
| Danger immédiat | POST `/mobile/{id}/danger` | Même dossier, aucun score inventé |

Rapport : `{rpe:0..10,pain:0..10,elapsed_seconds:0..86400,danger_signs:[]}`. Réponse : rapport, décisions explicables et état de suspension. Une contrainte unique protège contre les doubles rapports ; PostgreSQL verrouille le dossier et la séance pendant la transaction.

## Sécurité et frontières

- Deux rôles staff : ADMIN et ENCADRANT. `clinical_authority` est une habilitation distincte, jamais déduite du rôle.
- Hachage Argon2, JWT HS256 avec audience/émetteur/expiration de deux heures, vérification de l'état actif à chaque appel staff. Sans secret configuré, une clé aléatoire par processus invalide les jetons au redémarrage.
- Secrets dans l'environnement ; pas de secret serveur dans le frontend. CORS limité aux origines locales documentées.
- Les objets sont autorisés avant consultation/mutation. Les jetons mobiles n'accèdent pas aux routes staff.
- Audit append-only via l'API : consentement, séances, règles, usages IA, interventions, affectations et comptes.
- Les alertes sont les notifications internes ; l'application n'envoie aucun SMS ni message à un service tiers.
- Les paramètres de demo et comptes connus rendent ce MVP **impropre à une exposition publique en l'état**. Ajouter HTTPS, gestion d'identité réelle, renouvellement/révocation de jetons, limitation de débit, sauvegardes, rétention, revue de sécurité et procédure clinique avant toute utilisation réelle.

## Offline mobile

Cache local limité au dossier fictif, horodatages conservés. Une séance ne démarre pas hors connexion. Les rapports non transmis et les signes de danger sont conservés pour réessai explicite. Le mobile distingue « sauvegardé localement » et « transmis ». Un arrêt local est persistant ; il n'attend pas une prédiction IA. Le stockage SharedPreferences n'est prévu que pour les données fictives de cette compétition ; un stockage chiffré sera nécessaire pour des données réelles.

## Limites assumées

SQLite est un mode de développement, pas une substitution au déploiement PostgreSQL. L'exécution planifiée de R5 est à brancher sur un ordonnanceur ; le MVP fournit un endpoint déclenchable et un bouton. Les séances manquées sont inférées par les jours sans déclaration ; aucune politique de calendrier médical n'est inventée. L'arabe web couvre navigation et direction RTL ; la traduction intégrale du contenu professionnel reste à compléter. La voix darija utilise le moteur TTS de l'appareil, avec disponibilité et qualité variables ; l'interface de transcription est définie mais non activée. Les pictogrammes d'activités sont explicites, sans tutoriel gestuel non validé. L'habilitation est initialisée par le jeu de démonstration ; pas de libre élévation de droits via l'Admin.
