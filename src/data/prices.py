import csv
import json
from datetime import datetime
from math import isfinite
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import quote
from urllib.request import Request, urlopen
from warnings import warn
from zoneinfo import ZoneInfo

SYMBOLS = ("MA", "V", "^GSPC")
NY = ZoneInfo("America/New_York")


def fetch(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}?range=1y&interval=1d"
    request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=20) as response:
        chart = json.load(response)["chart"]
    if chart.get("error"):
        raise ValueError(chart["error"]["description"])
    if not chart.get("result"):
        raise ValueError("aucune série reçue")
    return chart["result"][0]


def normalize(series, now=None):
    now = now or datetime.now(NY)
    timestamps = series["timestamp"]
    closes = series["indicators"]["quote"][0]["close"]
    prices = {}
    for timestamp, close in zip(timestamps, closes, strict=True):
        if close is None:
            continue
        day = datetime.fromtimestamp(timestamp, NY).date()
        if day == now.date() and now.hour < 16:
            continue
        if not isfinite(close) or close <= 0:
            raise ValueError(f"clôture invalide le {day}")
        if day in prices and prices[day] != close:
            raise ValueError(f"clôtures contradictoires le {day}")
        prices[day] = close
    if len(prices) < 2:
        raise ValueError("moins de deux clôtures disponibles")
    return prices


def export_prices(path="prices.csv", provider=fetch):
    path = Path(path)
    now = datetime.now(NY)
    data = {}
    for symbol in SYMBOLS:
        try:
            series = provider(symbol)
            if series["meta"]["symbol"] != symbol:
                raise ValueError("symbole reçu incorrect")
            data[symbol] = normalize(series, now)
        except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
            raise ValueError(f"{symbol} : {error}") from error

    dates = [set(prices) for prices in data.values()]
    common = set.intersection(*dates)
    if len(common) < 2:
        raise ValueError("moins de deux séances communes")
    if any(days != common for days in dates):
        warn(f"Dates non alignées : {len(common)} séances communes")

    rows = sorted(
        (day, symbol, price)
        for symbol, prices in data.items()
        for day, price in prices.items()
    )
    with NamedTemporaryFile(
        "w", dir=path.parent, delete=False, newline="", encoding="utf-8"
    ) as file:
        temporary = Path(file.name)
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["date", "symbol", "close"])
        writer.writerows(rows)
    temporary.replace(path)
    return len(rows)
