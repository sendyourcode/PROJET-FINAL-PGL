"""Validate the JSON published by the analytics layer."""

import json
import math
from dataclasses import dataclass
from datetime import date
from itertools import pairwise
from pathlib import Path

PERIODS = {"1m": "1 mois", "3m": "3 mois", "1y": "1 an"}
SYMBOLS = {"V": "Visa", "MA": "Mastercard", "^GSPC": "S&P 500"}
BENCHMARK = "^GSPC"


class SnapshotError(ValueError):
    """A data problem that can be displayed to the user."""


@dataclass(frozen=True)
class Series:
    symbol: str
    name: str
    values: list[float]
    performance: float
    gap: float | None


@dataclass(frozen=True)
class Snapshot:
    source: str
    warnings: list[str]
    windows: dict


@dataclass(frozen=True)
class Comparison:
    dates: list[date]
    series: list[Series]


def read_snapshot(path: Path) -> Snapshot:
    try:
        with path.open(encoding="utf-8") as file:
            data = json.load(file)
    except OSError as error:
        raise SnapshotError("Impossible d’ouvrir le snapshot des données.") from error
    except (ValueError, RecursionError) as error:
        raise SnapshotError("Le snapshot ne contient pas de JSON valide.") from error

    if not isinstance(data, dict):
        raise SnapshotError("Le snapshot doit contenir un objet JSON.")

    source = data.get("source")
    if not isinstance(source, str) or not source.strip():
        raise SnapshotError("La source du snapshot est absente ou invalide.")

    warnings = data.get("warnings")
    if not isinstance(warnings, list) or any(
        not isinstance(warning, str) or not warning.strip() for warning in warnings
    ):
        raise SnapshotError("La liste des avertissements est absente ou invalide.")

    return Snapshot(source.strip(), warnings, {key: data.get(key) for key in PERIODS})


def read_number(value: object) -> float:
    if type(value) not in (int, float):
        raise SnapshotError("Une valeur numérique est manquante ou invalide.")
    try:
        number = float(value)
    except OverflowError as error:
        raise SnapshotError("Une valeur numérique est hors limites.") from error
    if not math.isfinite(number):
        raise SnapshotError("Une valeur numérique est hors limites.")
    return number


def read_dates(raw_dates: list) -> list[date]:
    if not isinstance(raw_dates, list) or len(raw_dates) < 2:
        raise SnapshotError(
            "Il faut au moins deux dates communes pour comparer les séries."
        )

    dates = [date.fromisoformat(day) for day in raw_dates]
    if any(
        raw != parsed.isoformat() for raw, parsed in zip(raw_dates, dates, strict=True)
    ):
        raise SnapshotError("Les dates doivent être au format AAAA-MM-JJ.")
    if any(first >= second for first, second in pairwise(dates)):
        raise SnapshotError("Les dates doivent être uniques et croissantes.")
    return dates


def read_curve(raw_values: list, symbol: str, length: int) -> list[float]:
    if not isinstance(raw_values, list) or len(raw_values) != length:
        raise SnapshotError(
            f"La série {symbol} doit avoir une valeur par date commune."
        )
    values = [read_number(value) for value in raw_values]
    if any(value <= 0 for value in values):
        raise SnapshotError(f"Les niveaux de la série {symbol} doivent être positifs.")
    if not math.isclose(values[0], 100.0, rel_tol=0.0, abs_tol=1e-6):
        raise SnapshotError(f"La courbe de {symbol} doit commencer à 100.")
    return values


def select_period(snapshot: Snapshot, window: str) -> Comparison:
    if window not in PERIODS:
        raise SnapshotError("Sélectionnez une période valide.")
    period = snapshot.windows[window]
    if period is None:
        raise SnapshotError(f"Aucune donnée disponible sur {PERIODS[window]}.")
    try:
        dates = read_dates(period["dates"])
        series = [
            Series(
                symbol,
                name,
                read_curve(period["base100"][symbol], symbol, len(dates)),
                read_number(period["return_pct"][symbol]),
                read_number(period["excess_pp"][symbol])
                if symbol != BENCHMARK
                else None,
            )
            for symbol, name in SYMBOLS.items()
        ]
    except SnapshotError:
        raise
    except (KeyError, ValueError, TypeError) as error:
        raise SnapshotError(
            "Les données de cette période sont incomplètes ou invalides."
        ) from error
    # Allow for independently rounded values in the published JSON.
    benchmark = period["return_pct"][BENCHMARK]
    for item in series:
        if abs(item.values[-1] - 100 - item.performance) > 0.011:
            raise SnapshotError(f"Performance incohérente pour {item.symbol}.")
        if (
            item.gap is not None
            and abs(item.performance - benchmark - item.gap) > 0.016
        ):
            raise SnapshotError(f"Écart au S&P 500 incohérent pour {item.symbol}.")
    return Comparison(dates, series)
