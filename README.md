# MarketPulse · G07

Comparaison de Visa et Mastercard au S&P 500 sur un an.

[Cahier des charges](docs/PROJECT_SCOPE.md) · [CSV exemple](examples/prices.csv) · [JSON attendu](examples/snapshot.json)

Les exemples sont fictifs et servent aux tests hors ligne.

## Collecte

Depuis la racine, avec Python 3.10+ sous Linux ou macOS :

```bash
python3 -m scripts.download
```

Le script écrit `prices.csv` à la racine avec un an de clôtures quotidiennes
Yahoo Finance. Avant 16 h à New York, il exclut la séance du jour, même en
cas de fermeture anticipée. Si une série est indisponible, le précédent
fichier reste en place.

## Vérifications hors ligne

```bash
python3 -m pip install -r requirements.txt
python3 -m pytest -q
ruff check .
```
