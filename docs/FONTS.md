# Typographie JAHIZ

> Historical typography note. Current implemented web fonts are Cairo headings and Tajawal body; see [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md). Regular/medium/bold Tajawal are locally served from web/public/fonts with their SIL license; tools/fetch_web_fonts.py records official sources/hashes. Mobile font assets and code remain unchanged.

- **Manrope variable**, pour le français, les titres et les données du dashboard.
- **Cairo variable**, pour l'arabe du dashboard et toute l'application Flutter.

Les fichiers sont servis par le projet, sans requête à un CDN lors de l'utilisation : `web/public/fonts/` et `mobile/assets/fonts/`. `font-display: swap` conserve la lisibilité pendant le chargement web. Flutter embarque Cairo dans l'APK.

Sources officielles : dépôt Google Fonts, dossiers `ofl/manrope` et `ofl/cairo`. Les licences SIL Open Font License sont conservées à côté des polices (`Manrope-OFL.txt`, `Cairo-OFL.txt`). `tools/fetch_fonts.py` reproduit le téléchargement depuis l'API du dépôt officiel et affiche les sommes SHA-256.
