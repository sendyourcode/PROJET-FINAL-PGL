import json
from datetime import date
from pathlib import Path

import pytest

from src.analytics import build_snapshot, daily_returns, export_snapshot, read_prices

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def test_example_snapshot(tmp_path):
    output = tmp_path / "snapshot.json"
    export_snapshot(EXAMPLES / "prices.csv", output)
    expected = (EXAMPLES / "snapshot.json").read_text(encoding="utf-8")
    assert json.loads(output.read_text(encoding="utf-8")) == json.loads(expected)


def test_daily_returns():
    assert daily_returns([100, 120, 90, 90]) == pytest.approx([0.2, -0.25, 0])


def test_common_sessions_and_compounding(tmp_path):
    path = tmp_path / "prices.csv"
    path.write_text(
        "date,symbol,close\n"
        "2026-03-31,V,200\n"
        "2026-02-05,V,90\n2026-02-05,MA,50\n2026-02-05,^GSPC,1050\n"
        "2026-02-04,V,150\n2026-02-04,MA,\n2026-02-04,^GSPC,1100\n"
        "2026-02-03,V,120\n2026-02-03,MA,50\n2026-02-03,^GSPC,1000\n"
        "2026-02-02,V,100\n2026-02-02,MA,50\n2026-02-02,^GSPC,1000\n"
    )
    result = build_snapshot(read_prices(path), "Test")
    assert result["warnings"]
    month = result["1m"]
    assert month["dates"] == ["2026-02-02", "2026-02-03", "2026-02-05"]
    assert month["base100"]["V"] == [100, 120, 90]
    assert month["return_pct"] == {"V": -10, "MA": 0, "^GSPC": 5}
    assert month["excess_pp"] == {"V": -15, "MA": -5}


def test_calendar_boundaries():
    days = ["2023-03-30", "2023-03-31", "2023-12-31", "2024-02-29", "2024-03-31"]
    prices = {date.fromisoformat(d): {"MA": 2, "V": 1, "^GSPC": 3} for d in days}
    result = build_snapshot(prices, "Test")
    assert result["1y"]["dates"] == days[1:]
    assert result["3m"]["dates"] == days[2:]
    assert result["1m"]["dates"] == days[3:]


def test_insufficient_sessions():
    prices = read_prices(EXAMPLES / "prices.csv")
    del prices[date(2026, 11, 19)]
    result = build_snapshot(prices, "Test")
    assert result["1m"] is None
    assert result["3m"] is not None
    assert "1m" in result["warnings"][0]
    assert build_snapshot({}, "Test")["1y"] is None


@pytest.mark.parametrize("value", ["0", "-1", "nan", "inf", "abc"])
def test_invalid_close(tmp_path, value):
    path = tmp_path / "prices.csv"
    path.write_text(f"date,symbol,close\n2026-01-02,V,{value}\n")
    with pytest.raises(ValueError):
        read_prices(path)
