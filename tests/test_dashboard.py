import json
from datetime import date

import pytest

from src.app.dashboard import DEFAULT_SNAPSHOT, create_app
from src.app.snapshot import PERIODS, SnapshotError, read_snapshot, select_period


@pytest.mark.parametrize("window", PERIODS)
def test_example_follows_project_contract(window):
    snapshot = read_snapshot(DEFAULT_SNAPSHOT)
    comparison = select_period(snapshot, window)
    visa, mastercard, benchmark = comparison.series

    assert snapshot.source == "Exemple fictif"
    assert [series.symbol for series in comparison.series] == ["V", "MA", "^GSPC"]
    assert comparison.dates[-1] == date(2026, 12, 18)
    assert benchmark.gap is None
    for series in comparison.series:
        assert series.values[0] == 100
        assert series.values[-1] - 100 == pytest.approx(series.performance, abs=1e-6)
    for series in (visa, mastercard):
        assert series.gap == pytest.approx(
            series.performance - benchmark.performance, abs=1e-6
        )


def update_period(client, window):
    response = client.post(
        "/_dash-update-component",
        json={
            "output": "comparison.children",
            "outputs": {"id": "comparison", "property": "children"},
            "inputs": [{"id": "period", "property": "value", "value": window}],
            "state": [],
            "changedPropIds": ["period.value"],
        },
    )
    assert response.status_code == 200
    return response.get_json()["response"]["comparison"]["children"]


def test_dash_updates_chart_and_metrics_for_each_window():
    client = create_app().server.test_client()
    assert client.get("/").status_code == 200
    assert client.get("/assets/dashboard.css").status_code == 200
    assert "18/12/2026" in str(client.get("/_dash-layout").get_json())

    dates = []
    for period in PERIODS:
        page = update_period(client, period)["props"]["children"]
        graph = page[2]["props"]["children"][1]["props"]["figure"]
        traces = graph["data"]
        assert [trace["name"] for trace in traces] == [
            "Visa (V)",
            "Mastercard (MA)",
            "S&P 500 (^GSPC)",
        ]
        assert all(
            trace["y"][0] == 100 and trace["x"] == traces[0]["x"] for trace in traces
        )
        dates.append(traces[0]["x"][0])
        cards = page[1]["props"]["children"][1]["props"]["children"]
        visa, _, benchmark = [card["props"]["children"] for card in cards]
        assert "%" in visa[1]["props"]["children"]
        assert "pt vs S&P 500" in visa[2]["props"]["children"]
        assert benchmark[2]["props"]["children"] == "Indice de référence"
    assert dates[0] > dates[1] > dates[2]


def test_missing_and_invalid_snapshot(tmp_path):
    path = tmp_path / "snapshot.json"
    client = create_app(path).server.test_client()
    assert "Comparaison indisponible" in client.get("/_dash-layout").get_data(
        as_text=True
    )
    path.write_text("not json", encoding="utf-8")
    page = update_period(client, "1m")["props"]
    assert page["role"] == "alert"
    assert "JSON valide" in page["children"][1]["props"]["children"]


def test_null_window_keeps_pipeline_warning_visible(tmp_path):
    path = tmp_path / "snapshot.json"
    data = json.loads(DEFAULT_SNAPSHOT.read_text(encoding="utf-8"))
    data["3m"] = None
    data["warnings"] = ["Moins de deux séances sur 3 mois."]
    path.write_text(json.dumps(data), encoding="utf-8")

    client = create_app(path).server.test_client()
    page = update_period(client, "3m")["props"]["children"]
    assert page[0]["props"]["hidden"] is False
    assert data["warnings"][0] in str(page[0])
    assert page[1]["props"]["role"] == "alert"
    assert "Aucune donnée" in str(page[1])


def test_curve_must_match_common_dates(tmp_path):
    path = tmp_path / "snapshot.json"
    data = json.loads(DEFAULT_SNAPSHOT.read_text(encoding="utf-8"))
    data["1m"]["base100"]["MA"].pop()
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(SnapshotError, match="valeur par date commune"):
        select_period(read_snapshot(path), "1m")


@pytest.mark.parametrize("field", ["return_pct", "excess_pp"])
def test_inconsistent_metrics_do_not_hide_other_periods(tmp_path, field):
    data = json.loads(DEFAULT_SNAPSHOT.read_text(encoding="utf-8"))
    data["1m"][field]["V"] += 1
    path = tmp_path / "snapshot.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    client = create_app(path).server.test_client()
    assert "incohérent" in str(update_period(client, "1m"))
    assert "Échantillon fictif espacé" in str(update_period(client, "3m"))
