# MarketPulse · G07

Comparaison de Visa et Mastercard au S&P 500 sur un an.

[Cahier des charges](docs/PROJECT_SCOPE.md) · [CSV exemple](examples/prices.csv) · [JSON attendu](examples/snapshot.json)

Les exemples sont fictifs et servent aux tests hors ligne.

## Installation

Avec Python 3.12, lancer depuis la racine du dépôt (Linux ou macOS) :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-app.txt
```

## Dashboard Dash

```bash
python -m src.app.dashboard
```

Ouvrir [http://127.0.0.1:8050](http://127.0.0.1:8050/) dans le navigateur.
Arrêter le serveur avec `Ctrl+C`.

Par défaut, l'application s'ouvre sur **1 an** et lit le
[snapshot d'exemple](examples/snapshot.json), fictif et volontairement espacé.
Une fois les dépendances installées, elle fonctionne hors ligne.

## Collecte et calcul des performances

Pour utiliser les cours de Yahoo Finance, arrêter le serveur puis lancer

```bash
python -m scripts.download
python -m src.analytics
MARKETPULSE_SNAPSHOT=snapshot.json python -m src.app.dashboard
```

Le script écrit `prices.csv` à la racine avec un an de clôtures quotidiennes
Yahoo Finance. Avant 16 h à New York, il exclut la séance du jour, même en
cas de fermeture anticipée. Si une série est indisponible, le précédent
fichier reste en place.

Le module Analytics produit `snapshot.json` à partir de `prices.csv`.

Le sélecteur met à jour les trois courbes et leurs indicateurs sur **1 mois**,
**3 mois** ou **1 an**. Les performances cumulées sont en %, les écarts au
S&P 500 en points de pourcentage. Le graphique affiche les dates communes en
séances et les valeurs normalisées à 100 au début de chaque période. Les
avertissements du snapshot sont affichés, y compris lorsque la période
sélectionnée est indisponible.

## Vérifications hors ligne

```bash
python -m pip install -r requirements.txt
python -m pytest -q
ruff check .
ruff format --check .
```
