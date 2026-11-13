# Carte du modèle — priorisation synthétique

## Usage

Classer les dossiers fictifs nécessitant une attention humaine, en complément de la priorité des règles. Aucune prédiction diagnostique, prescription ou augmentation de charge.

## Modèle et données

Régression logistique entraînée en Python, sans dépendance ML supplémentaire. Quatre caractéristiques normalisées : NRS, RPE, jours sans séance, signe de danger. Les contributions `poids × caractéristique` sont retournées comme explications, sans interprétation causale.

Graine : 20261113. 1 200 observations artificielles ; 900 pour l'entraînement, 300 pour le test. Pas de données réelles. Les étiquettes reflètent les règles et une convention synthétique d'attention à l'effort/inactivité. Elles ne proviennent pas de professionnels : les performances mesurent la reproduction de ces conventions, **pas une validité clinique**.

Artefact : `backend/ai/model.json`. Régénération : `python -m backend.ai.prioritizer`.

## Résultats reproductibles

- Jeu de test : 300 cas, dont 224 critiques synthétiques.
- Sensibilité du modèle sur ces cas critiques : 100 %.
- Exactitude synthétique : 95,33 %.
- Sensibilité de la combinaison règles + IA sur les cas critiques : 100 %. Cette couverture est garantie par le routage déterministe de ces critères dans le benchmark, elle n'est pas une preuve d'efficacité clinique.

Les alertes sont ordonnées par priorité déterministe avant le score IA. `safety_override` indique ce routage. Une prédiction faible n'abaisse jamais une alerte d'arrêt. La version, le score et l'application de cette priorité sont journalisés.

## Limites et prochaine évaluation

Forte dépendance des étiquettes aux règles, distribution artificielle, absence d'annotation indépendante et d'essai terrain. Aucune calibration clinique. Avant un pilote : valider les règles, annoter un jeu de cas indépendant avec des professionnels, mesurer faux négatifs, faux positifs, sensibilité par sous-groupe, calibration et temps de réponse humain.
