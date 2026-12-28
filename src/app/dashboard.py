"""Run the interactive MarketPulse comparison from a local snapshot."""

import os
from pathlib import Path

import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

from .snapshot import (
    PERIODS,
    Comparison,
    Series,
    SnapshotError,
    read_snapshot,
    select_period,
)

DEFAULT_SNAPSHOT = Path(__file__).resolve().parents[2] / "examples" / "snapshot.json"
STYLES = {
    "V": ("#164dce", "solid"),
    "MA": ("#bc481b", "solid"),
    "^GSPC": ("#47586b", "dash"),
}


def signed(value: float, unit: str) -> str:
    if round(value, 2) == 0:
        return f"0,00 {unit}"
    return f"{value:+.2f} {unit}".replace(".", ",").replace("-", "−")


def performance_card(series: Series) -> html.Article:
    comparison = "Indice de référence"
    if series.gap is not None:
        comparison = f"{signed(series.gap, 'pt')} vs S&P 500"
    return html.Article(
        [
            html.H3([series.name, html.Span(series.symbol, className="ticker")]),
            html.P(signed(series.performance, "%"), className="performance"),
            html.P(comparison, className="relative"),
        ],
        className="metric-card",
        style={"--series-color": STYLES[series.symbol][0]},
    )


def comparison_chart(comparison: Comparison) -> go.Figure:
    figure = go.Figure()
    for series in comparison.series:
        color, dash = STYLES[series.symbol]
        figure.add_trace(
            go.Scatter(
                x=comparison.dates,
                y=series.values,
                name=f"{series.name} ({series.symbol})",
                mode="lines+markers" if len(comparison.dates) <= 4 else "lines",
                line={"color": color, "width": 2.6, "dash": dash},
                hovertemplate="%{y:.2f}<extra>%{fullData.name}</extra>",
            )
        )
    figure.add_hline(y=100, line={"color": "#90a2ba", "dash": "dot", "width": 1})
    figure.update_layout(
        template="plotly_white",
        height=365,
        margin={"l": 62, "r": 24, "t": 18, "b": 62},
        hovermode="x unified",
        font={"family": "system-ui, sans-serif", "color": "#33465e", "size": 12},
        legend={"orientation": "h", "x": 0, "y": 1, "yanchor": "bottom"},
        xaxis={
            "title": "Date d’observation",
            "type": "date",
            "hoverformat": "%d/%m/%Y",
            "tickformat": "%d/%m/%Y",
            "nticks": 6,
            "showgrid": False,
            "automargin": True,
        },
        yaxis={
            "title": "Indice (base 100)",
            "gridcolor": "#e5edf5",
            "automargin": True,
        },
        separators=", ",
    )
    return figure


def unavailable(message: str) -> html.Div:
    return html.Div(
        [html.H2("Comparaison indisponible"), html.P(message)],
        role="alert",
        className="notice notice-error",
    )


def dashboard_content(path: Path, window: str) -> html.Div:
    try:
        snapshot = read_snapshot(path)
    except SnapshotError as error:
        return unavailable(str(error))

    notices = html.Div(
        html.Ul([html.Li(warning) for warning in snapshot.warnings]),
        role="status",
        className="notice",
        hidden=not snapshot.warnings,
    )
    try:
        comparison = select_period(snapshot, window)
    except SnapshotError as error:
        return html.Div([notices, unavailable(str(error))])

    frequency = (
        "Échantillon fictif espacé (séances sélectionnées)"
        if snapshot.source == "Exemple fictif"
        else "Quotidienne (séances communes)"
    )
    dates = comparison.dates
    return html.Div(
        [
            notices,
            html.Section(
                [
                    html.H2("Performances cumulées", className="sr-only"),
                    html.Div(
                        [performance_card(series) for series in comparison.series],
                        className="metric-grid",
                    ),
                ],
            ),
            html.Section(
                [
                    html.Div(
                        [
                            html.H2("Évolution des performances"),
                            html.P(
                                f"Du {dates[0]:%d/%m/%Y} au {dates[-1]:%d/%m/%Y}"
                                f" · {len(dates)} observations communes"
                            ),
                        ],
                        className="chart-heading",
                    ),
                    dcc.Graph(
                        figure=comparison_chart(comparison),
                        config={"displayModeBar": False, "responsive": True},
                    ),
                ],
                className="chart-panel",
            ),
            html.Footer(
                [
                    html.Div([html.Strong("Source"), html.Span(snapshot.source)]),
                    html.Div(
                        [
                            html.Strong("Fréquence"),
                            html.Span(frequency),
                        ]
                    ),
                    html.Div(
                        [
                            html.Strong("Unités"),
                            html.Span(
                                "Indice base 100 · performance en %"
                                " · écart en points de pourcentage"
                            ),
                        ]
                    ),
                ],
                className="data-details",
            ),
        ]
    )


def create_app(snapshot_path: str | Path = DEFAULT_SNAPSHOT) -> Dash:
    path = Path(snapshot_path)
    app = Dash(__name__, title="MarketPulse", update_title=None)
    app.layout = html.Main(
        [
            html.Header(
                [
                    html.Div("MarketPulse · Performances cumulées", className="brand"),
                    html.H1("Visa et Mastercard face au S&P 500"),
                ],
                className="hero",
            ),
            html.Div(
                [
                    html.Fieldset(
                        [
                            html.Legend("Période"),
                            dcc.RadioItems(
                                options=[
                                    {"label": label, "value": key}
                                    for key, label in PERIODS.items()
                                ],
                                value="1y",
                                id="period",
                                className="period-options",
                                labelClassName="period-option",
                            ),
                        ],
                        className="period-selector",
                    ),
                    html.Div(
                        dashboard_content(path, "1y"),
                        id="comparison",
                        **{"aria-live": "polite"},
                    ),
                ],
                className="dashboard",
            ),
        ],
        className="shell",
    )

    @app.callback(
        Output("comparison", "children"),
        Input("period", "value"),
        prevent_initial_call=True,
    )
    def update_period(window: str) -> html.Div:
        return dashboard_content(path, window)

    return app


if __name__ == "__main__":
    create_app(os.environ.get("MARKETPULSE_SNAPSHOT", DEFAULT_SNAPSHOT)).run()
