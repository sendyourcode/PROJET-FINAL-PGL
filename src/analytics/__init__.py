"""Comparaison des clôtures sur les séances communes."""

import csv
import json
from calendar import monthrange
from datetime import date
from itertools import pairwise
from math import isfinite, prod
from pathlib import Path

STOCKS = ("MA", "V")
INDEX = "^GSPC"
SYMBOLS = (*STOCKS, INDEX)


def read_prices(path):
    prices = {}
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["date", "symbol", "close"]:
            raise ValueError("En-tête attendu : date,symbol,close")
        for row in reader:
            symbol = row["symbol"]
            if symbol not in SYMBOLS:
                continue
            day = date.fromisoformat(row["date"])
            session = prices.setdefault(day, {})
            if not row["close"]:
                continue
            close = float(row["close"])
            if not isfinite(close) or close <= 0:
                raise ValueError(f"Clôture invalide pour {symbol} le {day}")
            if symbol in session:
                raise ValueError(f"Doublon pour {symbol} le {day}")
            session[symbol] = close
    return prices


def months_before(end, months):
    year, month = divmod(end.year * 12 + end.month - 1 - months, 12)
    month += 1
    return date(year, month, min(end.day, monthrange(year, month)[1]))


def daily_returns(closes):
    """Rendements simples entre deux séances communes consécutives."""
    return [current / previous - 1 for previous, current in pairwise(closes)]


def compare(prices, dates):
    curves = {}
    returns = {}
    for symbol in SYMBOLS:
        closes = [prices[day][symbol] for day in dates]
        curves[symbol] = [round(100 * price / closes[0], 6) for price in closes]
        growth = prod(1 + r for r in daily_returns(closes))
        returns[symbol] = 100 * (growth - 1)

    return {
        "dates": [day.isoformat() for day in dates],
        "base100": curves,
        "return_pct": {s: round(returns[s], 6) for s in SYMBOLS},
        "excess_pp": {s: round(returns[s] - returns[INDEX], 6) for s in STOCKS},
    }


def build_snapshot(prices, source):
    common = sorted(day for day, row in prices.items() if len(row) == len(SYMBOLS))
    warnings = []
    if len(common) != len(prices):
        warnings.append(
            f"Dates non alignées : {len(prices) - len(common)} séance(s) exclue(s)."
        )

    snapshot = {"source": source, "warnings": warnings}
    for period, months in (("1y", 12), ("3m", 3), ("1m", 1)):
        dates = []
        if common:
            start = months_before(common[-1], months)
            dates = [day for day in common if day >= start]
        if len(dates) < 2:
            warnings.append(f"{period} : moins de deux séances communes.")
            snapshot[period] = None
        else:
            snapshot[period] = compare(prices, dates)
    return snapshot


def export_snapshot(path="prices.csv", output="snapshot.json"):
    example = Path(__file__).resolve().parents[2] / "examples" / "prices.csv"
    source = "Exemple fictif" if Path(path).resolve() == example else "Yahoo Finance"
    snapshot = build_snapshot(read_prices(path), source)
    Path(output).write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
