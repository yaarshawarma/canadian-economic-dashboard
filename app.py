"""Numbers over Noise: a Canadian economic dashboard.

Run: uv run app.py, then open http://127.0.0.1:8050
"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, dcc, html

import fetch
from history import EVENTS, PRIME_MINISTERS

HERE = Path(__file__).parent
FIRST_DATE = pd.Timestamp("1962-01-01")
INK, GRID = "#17120f", "#eeeeee"
SEA, TERRACOTTA = "#3b6d88", "#c26a50"

# One entry per topic. "sentence" turns the latest value into plain English.
TOPICS = {
    "prices": {
        "tab": "Prices", "lines": [("inflation", "Inflation")], "unit": "%", "decimals": 1,
        "sentence": lambda v: f"Everyday prices are {abs(v):.1f}% {'higher' if v >= 0 else 'lower'} than a year ago.",
        "why": "Inflation is how fast your money loses buying power. The Bank of Canada aims for about 2% a year.",
    },
    "growth": {
        "tab": "Growth", "lines": [("gdp_growth", "GDP growth")], "unit": "%", "decimals": 1,
        "sentence": lambda v: f"The economy is {abs(v):.1f}% {'bigger' if v >= 0 else 'smaller'} than a year ago.",
        "why": "GDP is the value of everything the country produces. When it grows, there is usually more work and more income to go around.",
    },
    "jobs": {
        "tab": "Jobs", "lines": [("unemployment", "Unemployment rate")], "unit": "%", "decimals": 1,
        "sentence": lambda v: f"About {round(v)} in every 100 people in the labour force are out of work and looking.",
        "why": "Unemployment shows how hard it is to find a job. It leaves out people who have stopped looking.",
    },
    "rates": {
        "tab": "Interest rates", "unit": "%", "decimals": 2,
        "lines": [("bank_rate", "Bank Rate"), ("long_bond_yield", "Long-term government bonds")],
        "sentence": lambda v: f"Banks pay {v:.2f}% to borrow overnight from the Bank of Canada.",
        "why": "Higher rates make mortgages and loans cost more. That slows spending, which helps bring inflation down.",
    },
    "homes": {
        "tab": "Home prices", "lines": [("new_home_price_growth", "New home prices")], "unit": "%", "decimals": 1,
        "sentence": lambda v: f"New homes cost {abs(v):.1f}% {'more' if v >= 0 else 'less'} than a year ago.",
        "why": "A home is the biggest purchase most families make. This tracks builders' prices for new homes, not resales.",
    },
    "building": {
        "tab": "Home building", "lines": [("housing_starts", "Housing starts")], "unit": "K", "decimals": 0,
        "sentence": lambda v: f"Builders are starting homes at a pace of about {round(v)},000 a year.",
        "why": "New supply is one of the few things that can ease housing costs over time. It swings a lot from month to month.",
    },
    "debt": {
        "tab": "Debt", "lines": [("household_debt", "Household debt")], "unit": "%", "decimals": 0,
        "sentence": lambda v: f"Households owe about ${v / 100:.2f} for every $1 they have to spend in a year.",
        "why": "The more people owe, the harder a rate increase or a lost job hits them.",
    },
}
RANGES = {"All years": None, "30 years": 30, "10 years": 10}
QUARTERLY = {"gdp_growth", "household_debt"}


def load(db=fetch.DB):
    connection = sqlite3.connect(db)
    data = pd.read_sql_query((HERE / "queries.sql").read_text(), connection, parse_dates=["date"])
    connection.close()
    return data[data.date >= FIRST_DATE]


def series(data, indicator):
    return data[data.indicator == indicator].set_index("date").value


def show(value, topic):
    return f"{value:.{topic['decimals']}f}{topic['unit']}"


def period(indicator, date):
    return f"Q{date.quarter} {date.year}" if indicator in QUARTERLY else f"{date:%B %Y}"


def comparison(values, topic):
    """Compare the latest value with the average of the ten years up to it."""
    last = values.index[-1]
    average = values[values.index > last - pd.DateOffset(years=10)].mean()
    now, usual = show(values.iloc[-1], topic), show(average, topic)
    if now == usual:
        return f"That matches the 10-year average of {usual}."
    return f"That is {'above' if values.iloc[-1] > average else 'below'} the 10-year average of {usual}."


def terms(start, end):
    """Prime Ministers in office between two dates, with each term cut to fit."""
    starts = [pd.Timestamp(first) for _, first in PRIME_MINISTERS] + [pd.Timestamp.max]
    for (name, _), first, last in zip(PRIME_MINISTERS, starts, starts[1:]):
        if first < end and last > start:
            yield name, max(first, start), min(last, end)


def figure(data, key, years, narrow=False):
    topic = TOPICS[key]
    columns = [(series(data, i), label) for i, label in topic["lines"]]
    end = columns[0][0].index[-1]
    start = max(columns[0][0].index[0], end - pd.DateOffset(years=years)) if years else columns[0][0].index[0]
    span = end - start
    chart = go.Figure()

    # On a phone the names only fit when a shorter period is shown.
    names = [] if narrow and not years else terms(start, end)
    for name, first, last in names:
        chart.add_shape(type="line", xref="x", yref="paper", x0=first, x1=first, y0=-0.09, y1=-0.02,
                        line={"color": "#cfcfcf", "width": 1})
        if (last - first) / span > 0.085:
            chart.add_annotation(x=first + (last - first) / 2, y=-0.025, yref="paper", yanchor="top",
                                 text=name, showarrow=False, font={"size": 11, "color": INK})

    for date, label in EVENTS:
        date = pd.Timestamp(date)
        if start < date < end:
            chart.add_shape(type="line", xref="x", yref="paper", x0=date, x1=date, y0=0, y1=1,
                            line={"color": "#cfcfcf", "width": 1}, layer="below")
            chart.add_annotation(x=date, y=1, yref="paper", yanchor="bottom", text=label,
                                 showarrow=False, font={"size": 11, "color": INK})

    for (values, label), colour in zip(columns, (SEA, TERRACOTTA)):
        values = values[values.index >= start]
        chart.add_scatter(x=values.index, y=values, name=label, mode="lines",
                          line={"color": colour, "width": 2.5},
                          hovertemplate=f"%{{y:.{topic['decimals']}f}}{topic['unit']}")

        chart.add_scatter(x=values.index[-1:], y=values[-1:], mode="markers", hoverinfo="skip", showlegend=False, cliponaxis=False,
                          marker={"color": colour, "size": 9, "line": {"color": "white", "width": 2}})

    many = len(columns) > 1
    chart.update_layout(
        height=400, margin={"l": 4, "r": 20, "t": 62 if many else 30, "b": 8},
        paper_bgcolor="white", plot_bgcolor="white", hovermode="x unified",
        font={"family": "system-ui, sans-serif", "size": 12, "color": INK},
        showlegend=many, legend={"orientation": "h", "y": 1.17, "x": 0},
    )
    chart.update_xaxes(range=[start, end], showgrid=False, nticks=7, hoverformat="%b %Y", ticklabelstandoff=30)
    chart.update_yaxes(gridcolor=GRID, zerolinecolor="#bdbdbd", ticksuffix=topic["unit"], automargin=True, nticks=6)
    return chart


def yearly_table(data, key):
    topic = TOPICS[key]
    columns = [(label, series(data, i)) for i, label in topic["lines"]]
    table = pd.DataFrame({label: values.groupby(values.index.year).mean() for label, values in columns})
    return html.Table([
        html.Thead(html.Tr([html.Th("Year")] + [html.Th(label) for label in table])),
        html.Tbody([html.Tr([html.Th(year)] + [html.Td("" if pd.isna(v) else show(v, topic)) for v in row])
                    for year, row in zip(table.index[::-1], table.values[::-1])]),
    ])


def create_app(data):
    app = Dash(__name__, title="Numbers over Noise")
    app.layout = html.Main([
        html.Header(html.H1("Numbers over Noise")),
        dcc.RadioItems({key: topic["tab"] for key, topic in TOPICS.items()}, "prices", id="topic", className="tabs topics"),
        html.Section(className="main", children=[
            html.Div(className="headline", children=[
                html.Div([html.Div(id="number"), html.Div(id="when")]),
                html.H2([html.Span(id="sentence"), " ", html.Span(id="compare")]),
            ]),
            dcc.RadioItems(list(RANGES), "All years", id="range", className="tabs ranges"),
            dcc.Graph(id="chart", config={"displayModeBar": False}),
            dcc.Store(id="narrow"),
        ]),
        html.Section(className="why", children=[html.H3("Why it matters"), html.P(id="why")]),
        html.Details([
            html.Summary("Data and sources"),
            html.P("Prime Ministers and events show timing, not proof of cause. Adapted from Statistics Canada data, "
                   "under its Open Licence, and Bank of Canada data. Neither endorses this product."),
            html.Div(id="table", className="scroll"),
        ]),
    ])

    @app.callback(
        Output("number", "children"), Output("when", "children"), Output("sentence", "children"),
        Output("compare", "children"), Output("why", "children"), Output("table", "children"),
        Input("topic", "value"),
    )
    def update_words(key):
        topic = TOPICS[key]
        indicator = topic["lines"][0][0]
        values = series(data, indicator)
        return (show(values.iloc[-1], topic), period(indicator, values.index[-1]), topic["sentence"](values.iloc[-1]),
                comparison(values, topic), topic["why"], yearly_table(data, key))

    app.clientside_callback("() => window.innerWidth < 640", Output("narrow", "data"), Input("narrow", "id"))

    @app.callback(
        Output("chart", "figure"),
        Input("topic", "value"), Input("range", "value"), Input("narrow", "data"),
    )
    def update_chart(key, label, narrow):
        return figure(data, key, RANGES[label], narrow)

    return app


if __name__ == "__main__":
    if not fetch.DB.exists():
        print("Downloading data for the first time...")
        fetch.save(fetch.download())
    create_app(load()).run(debug=False)
