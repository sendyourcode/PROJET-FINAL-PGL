# MarketPulse G07

[Dépôt](https://github.com/sendyourcode/PROJET-FINAL-PGL) · Cadrage du 28/12/2026.
Validation des instruments confirmée par Antoine le 28/12/2026. Référent proposé : Antoine.

Sur un an, laquelle de Visa et Mastercard a le plus progressé et de combien
chacune s'écarte-t-elle du marché américain ? Un investisseur peut comparer
ces deux réseaux de paiement américains cotés au NYSE (V et MA), tous deux
membres du S&P 500, à cet indice large (^GSPC).

## Interfaces

1. Données → [prices.csv](../examples/prices.csv). CSV UTF-8 à virgules,
   en-tête `date,symbol,close`. Une ligne par séance et symbole, tri par date
   puis symbole. Date ISO AAAA-MM-JJ à New York, clôture Yahoo Finance
   (`Close`, ajustée des divisions, hors dividendes) positive, en USD pour
   les actions et en points pour l'indice. Historique quotidien sur un an.
   Ignorer les cours absents, sans interpolation. Signaler les dates décalées.
2. Calculs → [snapshot.json](../examples/snapshot.json). Conserver uniquement
   les dates communes. Pour chaque fenêtre 1m, 3m, 1y, reculer de 1, 3 ou 12
   mois calendaires depuis la dernière date commune, bornes incluses.
   `dates` croissantes et `base100` par symbole dans le même ordre
   (100 × cours / premier cours). Rendement quotidien = cours / précédent − 1.
   `return_pct` = dernière base 100 − 100. `excess_pp` = rendement cumulé
   du titre moins celui de l'indice en points de pourcentage. Calculer avant
   arrondi. À la racine, `source` et liste `warnings`. Si moins de deux
   séances, mettre la fenêtre à null et ajouter un avertissement.
3. Dash lit le JSON. Sélecteur de période, trois courbes en base 100,
   performances et écarts, dates, fréquence, unités, source et avertissements.
   Aucun cours en temps réel. Les exemples sont fictifs et espacés pour les tests.

## Travail et validation

| Issue et critères | Responsable | Relecture |
| --- | --- | --- |
| [#1 Collecte](https://github.com/sendyourcode/PROJET-FINAL-PGL/issues/1) · src/data/ | Antoine | Arnaud |
| [#2 Calculs et CI](https://github.com/sendyourcode/PROJET-FINAL-PGL/issues/2) · src/analytics/ | Arnaud | Iliana |
| [#3 Dashboard](https://github.com/sendyourcode/PROJET-FINAL-PGL/issues/3) · src/app/ | Iliana | Antoine |

Depuis la racine, installer les dépendances puis lancer la collecte, les calculs
et Dash dans cet ordre. Commandes ajoutées au README avec chaque module.
Tests hors ligne avec `python -m pytest -q` et `ruff check .`.
Yahoo peut limiter ou interrompre les requêtes. Conserver le dernier export
en cas d'échec et vérifier la période affichée.
