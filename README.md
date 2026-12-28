# MarketPulse · G07

Comparaison de Visa et Mastercard au S&P 500 sur un an.

[Cahier des charges](docs/PROJECT_SCOPE.md) · [CSV exemple](examples/prices.csv) · [JSON attendu](examples/snapshot.json)

Les exemples sont fictifs et servent aux tests hors ligne.

## Dashboard Dash

Avec Python 3.12, lancer depuis la racine du dépôt (Linux ou macOS) :

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-app.txt
python -m src.app.dashboard
```

Ouvrir [http://127.0.0.1:8050](http://127.0.0.1:8050/) dans le navigateur.
Arrêter le serveur avec `Ctrl+C`.

Par défaut, l'application s'ouvre sur **1 an** et lit le
[snapshot d'exemple](examples/snapshot.json), fictif et volontairement espacé.
Une fois les dépendances installées, elle fonctionne hors ligne. Pour afficher
le JSON produit par l'équipe Analytics :

```bash
MARKETPULSE_SNAPSHOT=/chemin/vers/snapshot.json python -m src.app.dashboard
```

Le sélecteur met à jour les trois courbes et leurs indicateurs sur **1 mois**,
**3 mois** ou **1 an**. Les performances cumulées sont en %, les écarts au
S&P 500 en points de pourcentage. Le graphique affiche les dates communes en
séances et les valeurs normalisées à 100 au début de chaque période. Les
avertissements du snapshot sont affichés, y compris lorsque la période
sélectionnée est indisponible.

### Tester le dashboard

```bash
python -m pip install pytest ruff
python -m pytest -q tests/test_dashboard.py
python -m ruff check src/app tests/test_dashboard.py
```
