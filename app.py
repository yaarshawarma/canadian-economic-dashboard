"""Canadian Economic Dashboard. Run: uv run app.py, then open http://127.0.0.1:8050"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

import fetch

HERE = Path(__file__).parent
FIRST_YEAR = 1962
BLUE, ORANGE = "#257de0", "#f47230"
MUTED, GRID, AXIS = "#666666", "#e7e7e7", "#c2c2c2"

# title, subtitle, [(indicator, label)], unit suffix, decimals, reference line (value, first year)
CHARTS = {
    "gdp": ("Economic growth", "Real GDP, change from a year earlier", [("gdp_growth", "GDP growth")], "%", 1, None),
    "inflation": ("Inflation", "Consumer prices, change from a year earlier. Dotted line: 2% target, from the end of 1995", [("inflation", "Inflation")], "%", 1, (2, 1996)),
    "jobs": ("Unemployment", "Share of the labour force, from 1976", [("unemployment", "Unemployment rate")], "%", 1, None),
    "rates": ("Interest rates", "Monthly", [("bank_rate", "Bank Rate"), ("long_bond_yield", "Government bonds, over 10 years")], "%", 2, None),
    "homes": ("New home prices", "Change from a year earlier, from 1982", [("new_home_price_growth", "New home prices")], "%", 1, None),
    "starts": ("Housing starts", "Thousands of homes, annual rate, from 1990", [("housing_starts", "Housing starts")], "K", 0, None),
    "debt": ("Household debt", "Share of disposable income, from 1990", [("household_debt", "Debt to income")], "%", 0, None),
}


def load(db=fetch.DB):
    connection = sqlite3.connect(db)
    data = pd.read_sql_query((HERE / "queries.sql").read_text(), connection, parse_dates=["date"])
    connection.close()
    return data


def pick(data, indicator, years):
    rows = data[data.indicator == indicator]
    return rows[rows.date.dt.year.between(*years)]


def figure(data, key, years):
    _, _, lines, suffix, decimals, reference = CHARTS[key]
    chart = go.Figure()
    for (indicator, label), colour in zip(lines, (BLUE, ORANGE)):
        rows = pick(data, indicator, years)
        chart.add_scatter(
            x=rows.date, y=rows.value, name=label, mode="lines",
            line={"color": colour, "width": 2},
            hovertemplate=f"%{{y:.{decimals}f}}{suffix}",
        )
    if reference and years[1] >= reference[1]:
        start = max(reference[1], years[0])
        chart.add_shape(type="line", x0=f"{start}-01-01", x1=f"{years[1]}-12-31", y0=reference[0], y1=reference[0],
                        line={"color": MUTED, "width": 1.5, "dash": "dot"})
    chart.update_layout(
        height=260, margin={"l": 8, "r": 12, "t": 28 if len(lines) > 1 else 8, "b": 8},
        paper_bgcolor="white", plot_bgcolor="white", hovermode="x unified",
        font={"family": "system-ui, sans-serif", "size": 12, "color": MUTED},
        showlegend=len(lines) > 1, legend={"orientation": "h", "y": 1.14, "x": 0},
    )
    chart.update_xaxes(showgrid=False, linecolor=AXIS, hoverformat="%b %Y")
    chart.update_yaxes(gridcolor=GRID, zerolinecolor=AXIS, ticksuffix=suffix, automargin=True)
    return chart


def tiles(data):
    cards = []
    for key in CHARTS:
        _, _, lines, suffix, decimals, _ = CHARTS[key]
        indicator, label = lines[0]
        last = data[data.indicator == indicator].iloc[-1]
        cards.append(html.Div(className="tile", children=[
            html.Div(label, className="label"),
            html.Div(f"{last.value:.{decimals}f}{suffix}", className="number"),
            html.Div(period(indicator, last.date), className="label"),
        ]))
    return cards


def period(indicator, date):
    if indicator in ("gdp_growth", "household_debt"):
        return f"Q{date.quarter} {date.year}"
    return f"{date:%b %Y}"


def yearly_table(data, years):
    names = {i: label for chart in CHARTS.values() for i, label in chart[2]}
    rows = data[data.indicator.isin(names) & data.date.dt.year.between(*years)]
    table = rows.pivot_table(index=rows.date.dt.year, columns="indicator", values="value")
    table = table.reindex(columns=list(names)).sort_index(ascending=False)
    return html.Table([
        html.Thead(html.Tr([html.Th("Year")] + [html.Th(names[c]) for c in table.columns])),
        html.Tbody([
            html.Tr([html.Th(year)] + [html.Td("" if pd.isna(v) else f"{v:.1f}") for v in row])
            for year, row in zip(table.index, table.values)
        ]),
    ])


def create_app(data):
    last_year = int(data.date.dt.year.max())
    app = Dash(__name__, title="Canadian Economic Dashboard")
    app.layout = html.Main([
        html.H1("Canadian Economic Dashboard"),
        html.P("Growth, prices, jobs, housing, interest rates and debt, from official Statistics Canada and Bank of Canada data."),
        html.Section(tiles(data), className="tiles"),
        html.Label("Years shown", htmlFor="years"),
        dcc.RangeSlider(FIRST_YEAR, last_year, 1, value=[FIRST_YEAR, last_year], id="years",
                        marks={y: str(y) for y in range(1980, last_year + 1, 20)}),
        html.Section(className="charts", children=[
            html.Article([html.H2(chart[0]), html.P(chart[1]),
                          dcc.Graph(id=key, config={"displayModeBar": False})])
            for key, chart in CHARTS.items()
        ]),
        html.Details([html.Summary("Yearly averages as a table"), html.Div(id="table", className="scroll")]),
        html.Footer("Sources: Statistics Canada (Statistics Canada Open Licence) and Bank of Canada. "
                    "This does not constitute an endorsement by either of this product."),
    ])

    @app.callback([Output(key, "figure") for key in CHARTS] + [Output("table", "children")], Input("years", "value"))
    def update(years):
        return [figure(data, key, years) for key in CHARTS] + [yearly_table(data, years)]

    return app


if __name__ == "__main__":
    if not fetch.DB.exists():
        print("Downloading data for the first time...")
        fetch.save(fetch.download())
    create_app(load()).run(debug=False)
