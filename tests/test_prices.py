from datetime import datetime

import pytest

from src.data.prices import export_prices, normalize


def sample(symbol, prices=(20, 10)):
    return {
        "meta": {"symbol": symbol},
        "timestamp": [1735862400, 1735776000, 1735776000][: len(prices)],
        "indicators": {"quote": [{"close": prices}]},
    }


def test_export(tmp_path):
    path = tmp_path / "prices.csv"
    assert export_prices(path, sample) == 6
    assert path.read_text().splitlines() == [
        "date,symbol,close",
        "2025-01-01,MA,10",
        "2025-01-01,V,10",
        "2025-01-01,^GSPC,10",
        "2025-01-02,MA,20",
        "2025-01-02,V,20",
        "2025-01-02,^GSPC,20",
    ]


def test_missing_and_duplicate():
    expected = normalize(sample("V"))
    assert normalize(sample("V", [20, 10, None])) == expected
    assert normalize(sample("V", [20, 10, 10])) == expected
    with pytest.raises(ValueError, match="contradictoires"):
        normalize(sample("V", [20, 10, 11]))


@pytest.mark.parametrize("price", [0, -1, float("nan"), float("inf"), None])
def test_bad_price(price):
    with pytest.raises(ValueError):
        normalize(sample("V", [20, price]))


def test_missing_session(tmp_path):
    def provider(symbol):
        series = sample(symbol)
        if symbol == "V":
            series["timestamp"].append(1735948800)
            series["indicators"]["quote"][0]["close"] = [20, 10, 30]
        return series

    with pytest.warns(UserWarning, match="2 séances communes"):
        assert export_prices(tmp_path / "prices.csv", provider) == 7


def test_failed_download_preserves_csv(tmp_path):
    def provider(symbol):
        if symbol == "^GSPC":
            raise TimeoutError("délai dépassé")
        return sample(symbol)

    path = tmp_path / "prices.csv"
    path.write_text("ancien export")
    with pytest.raises(ValueError, match="GSPC"):
        export_prices(path, provider)
    assert path.read_text() == "ancien export"


def test_session_in_progress():
    series = sample("V", [20, 10, 30])
    series["timestamp"][2] = 1735948800
    assert len(normalize(series, datetime(2025, 1, 3, 15, 30))) == 2
    assert len(normalize(series, datetime(2025, 1, 3, 16, 5))) == 3
