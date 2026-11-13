# Déploiement local Docker et téléphone

## Adresses utilisées

| Usage | Adresse |
|---|---|
| Dashboard sur le PC | http://localhost:8080 |
| Dashboard depuis le réseau du PC | http://192.168.137.1:8080 |
| API du mobile | http://192.168.137.1:8000/api |
| Test de disponibilité API | http://192.168.137.1:8000/health |

Le téléphone doit être connecté au réseau ou point d'accès de ce PC. L'adresse 192.168.137.1 a été constatée sur son interface réseau au moment de la configuration.

## Services

`docker compose up -d --build` construit et lance PostgreSQL, l'API et Nginx. Nginx sert la version compilée React et transmet `/api/…` au service `api:8000`. Le navigateur n'a pas d'IP serveur codée en dur. Le volume PostgreSQL existant est réutilisé.

`docker compose ps` affiche leur état. Pour consulter les journaux : `docker compose logs --tail 100 web api`. Arrêter sans effacer la base : `docker compose stop`. Ne pas supprimer le volume pour une simple mise à jour.

## Modifier l'adresse mobile

La valeur par défaut est dans `JahizApi.base` de `mobile/lib/main.dart`. Elle s'applique à Android et à Flutter web. Un changement nécessite de reconstruire l'application :

```powershell
cd mobile
flutter build apk --debug --dart-define=API_URL=http://192.168.137.1:8000/api
```

APK à installer : `mobile/build/app/outputs/flutter-apk/app-debug.apk`. Le HTTP local est autorisé dans cette variante debug. Les versions de production doivent utiliser HTTPS.

## Ports et interface

Par défaut, les ports TCP 8000 et 8080 sont publiés sur les interfaces du PC afin de permettre l'accès au téléphone. `JAHIZ_BIND_ADDRESS` et `JAHIZ_WEB_PORT` dans `.env` permettent de limiter l'interface ou de changer le port web. `0.0.0.0` est une adresse d'écoute serveur ; le téléphone utilise **192.168.137.1**, pas 0.0.0.0.

Si le PC fonctionne mais pas le téléphone, vérifier d'abord le même réseau/point d'accès puis le filtrage Windows des ports TCP 8000 et 8080. Aucun accès Internet public n'est nécessaire pour cette démonstration.

## Contrôles

Depuis la racine :

```powershell
.\.venv\Scripts\python tools/check_docker_site.py
.\.venv\Scripts\python tools/check_mobile_apk.py
```

Ces contrôles vérifient l'adresse LAN, le proxy authentifié, les fichiers de polices et les ressources intégrées dans l'APK. Ils ne remplacent pas un essai sur téléphone physique.
