"""Numbers over Noise: every prime minister since 1968, and what the economy did next.

Run: uv run app.py, then open http://127.0.0.1:8050
"""

import sqlite3
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html

import fetch
from history import C, ELECTIONS, EVENTS, L, TERMS, WIKI

HERE = Path(__file__).parent
START = pd.Timestamp(TERMS[0].start)
INK, GRID = "#17120f", "#eeeeee"
COLOUR = {L: "#d0342c", C: "#1f5fa8"}
SHORT_STAY = 365  # days

# "average" metrics are compared by their average while in office.
# "change" metrics build up over decades, so they are compared by how much they moved.
METRICS = {
    "inflation": {
        "tab": "Inflation", "kind": "average", "unit": "%", "decimals": 1, "name": "Inflation",
        "why": "Inflation is how fast prices rise. When it is high, your pay buys less each month.",
    },
    "unemployment": {
        "tab": "Unemployment", "kind": "average", "unit": "%", "decimals": 1, "name": "Unemployment",
        "why": "This is the share of people who want a job and can't find one. It leaves out people who have stopped looking.",
    },
    "gdp_growth": {
        "tab": "Growth", "kind": "average", "unit": "%", "decimals": 1, "name": "Economic growth",
        "why": "Growth is how much more the country produces than a year earlier. More growth usually means more jobs and income.",
    },
    "bank_rate": {
        "tab": "Interest rates", "spoken": "the Bank Rate was", "kind": "average", "unit": "%", "decimals": 1, "name": "The Bank Rate",
        "why": "Higher rates make mortgages and loans cost more. The Bank of Canada sets this rate, not the government.",
    },
    "new_home_price_growth": {
        "tab": "Home prices", "spoken": "yearly growth in new home prices was", "kind": "average", "unit": "%", "decimals": 1, "name": "Yearly growth in new home prices",
        "why": "A home is the biggest purchase most families make. This tracks builders' prices for new homes, not resales.",
    },
    "federal_debt": {
        "tab": "Federal debt", "kind": "change", "unit": "%", "decimals": 1, "name": "Federal debt",
        "measure": "of the size of the economy",
        "why": "This is what the federal government owes, compared with the size of the economy. More debt means more tax money spent on interest.",
    },
    "household_debt": {
        "tab": "Household debt", "kind": "change", "unit": "%", "decimals": 1, "name": "Household debt",
        "measure": "of yearly income after tax",
        "why": "This is what families owe, compared with what they have to spend in a year. The more they owe, the more a rate increase hurts.",
    },
    "inequality": {
        "tab": "Inequality", "kind": "change", "unit": "", "decimals": 1, "rate_decimals": 2, "name": "Inequality",
        "measure": "on the Gini scale",
        "why": "The Gini scale runs from 0, where everyone has the same income, to 100, where one person has it all. This is income after tax.",
    },
    "real_wage": {
        "tab": "Real wages", "spoken": "the average hourly wage was", "kind": "change", "unit": "$", "decimals": 2, "name": "The average hourly wage",
        "measure": "in {year} dollars",
        "why": "This is average hourly pay after removing inflation, so you can see whether pay really bought more.",
    },
}


def load(db=fetch.DB):
    connection = sqlite3.connect(db)
    data = pd.read_sql_query((HERE / "queries.sql").read_text(), connection, parse_dates=["date"])
    connection.close()
    return data


def series(data, metric):
    return data[data.indicator == metric].set_index("date").value


def show(value, metric, signed=False, decimals=None):
    m = METRICS[metric]
    sign = "-" if value < 0 else "+" if signed else ""
    number = f"{abs(value):.{m['decimals'] if decimals is None else decimals}f}"
    if float(number) == 0:
        sign = ""
    return f"{sign}${number}" if m["unit"] == "$" else f"{sign}{number}{m['unit']}"


def show_change(value, metric, decimals=None):
    """A change in a percentage is in points, not per cent."""
    text = show(value, metric, signed=True, decimals=decimals).replace("%", "")
    return text if METRICS[metric]["unit"] == "$" else f"{text} points"


def term_dates():
    """(start, end) for every term. The current term has no end yet."""
    starts = [pd.Timestamp(term.start) for term in TERMS]
    return list(zip(starts, starts[1:] + [None]))


def nearest(values, date):
    return values.index[abs(values.index - date).argmin()]


def summarise(values, start, end, kind):
    """What happened to one metric during one term. None if there is no data for it."""
    inside = values[(values.index >= start) & (values.index < (end or pd.Timestamp.max))]
    if kind == "average":
        if inside.empty:
            return None
        return {"value": inside.mean(), "high": inside.max(), "high_date": inside.idxmax(),
                "low": inside.min(), "low_date": inside.idxmin(), "sum": inside.sum(), "count": len(inside)}
    if end is not None and end <= values.index[0]:
        return None
    first = nearest(values, start)
    last = nearest(values, end) if end is not None else values.index[-1]
    if first >= last:
        return None
    years = (last - first).days / 365.25
    return {"value": values[last] - values[first], "first": values[first], "last": values[last],
            "first_date": first, "last_date": last, "years": years,
            # Most of these figures are yearly, so they can't describe a stay of a few months.
            "short": end is not None and (end - start).days < SHORT_STAY}


def by_term(data, metric):
    values = series(data, metric)
    return [summarise(values, start, end, METRICS[metric]["kind"]) for start, end in term_dates()]


def by_party(data, metric):
    """Average for each party, or the average change per year it governed."""
    result = {}
    for party in (L, C):
        found = [r for term, r in zip(TERMS, by_term(data, metric)) if term.party == party and r]
        if METRICS[metric]["kind"] == "average":
            result[party] = sum(r["sum"] for r in found) / sum(r["count"] for r in found)
        else:
            result[party] = sum(r["value"] for r in found) / sum(r["years"] for r in found)
    return result


def at_election(values, date):
    """The latest figure for a period that began before the vote, if it is less than about a year old."""
    before = values[values.index <= pd.Timestamp(date)]
    if before.empty or (pd.Timestamp(date) - before.index[-1]).days > 400:
        return None
    return before.iloc[-1]


def measure(data, metric):
    return METRICS[metric].get("measure", "").format(year=series(data, metric).index[-1].year)


def figure(data, metric, selected=None, narrow=False):
    values = series(data, metric)
    values = values[values.index >= START]
    first, last = values.index[0], values.index[-1]
    m = METRICS[metric]
    chart = go.Figure()
    for i, (term, (start, end)) in enumerate(zip(TERMS, term_dates())):
        end = end or last
        inside = values[(values.index >= start) & (values.index <= end)]
        after = values[values.index > end]
        if not after.empty and not inside.empty:
            inside = pd.concat([inside, after.iloc[:1]])  # join up with the next term
        faded = selected is not None and selected != i
        if len(inside):
            text = [show(v, metric) for v in inside]
            chart.add_scatter(
                x=inside.index, y=inside, mode="lines", name=term.short, text=text, opacity=0.22 if faded else 1,
                line={"color": COLOUR[term.party], "width": 2.5}, showlegend=False,
                hovertemplate=f"<b>%{{text}}</b>  %{{x|%b %Y}}<br>{term.short}, {term.party}<extra></extra>",
            )
        shown_from, shown_to = max(start, first), min(end, last)
        share = (shown_to - shown_from) / (last - first) if shown_to > shown_from else 0
        if start > first:
            chart.add_shape(type="line", xref="x", yref="paper", x0=start, x1=start, y0=0, y1=1.1,
                            line={"color": "#dddddd", "width": 1}, layer="below")
        if share > (0.17 if narrow else 0.075):
            chart.add_annotation(x=shown_from + (shown_to - shown_from) / 2, y=1.03, yref="paper", yanchor="bottom",
                                 text=f"<b>{term.short}</b>", showarrow=False,
                                 font={"size": 13, "color": COLOUR[term.party]})
    for date, label in EVENTS:
        date = pd.Timestamp(date)
        if first < date < last and not narrow:
            y = values.iloc[abs(values.index - date).argmin()]
            reach = (last - first) * 0.045  # about half a label, so it clears the line on both sides
            top = values[(values.index >= date - reach) & (values.index <= date + reach)].max()
            chart.add_annotation(x=date, y=y, ax=date, axref="x", ay=top + 0.07 * (values.max() - values.min()), ayref="y",
                                 text=label, showarrow=True, arrowhead=0, arrowwidth=1, arrowcolor=INK,
                                 font={"size": 12, "color": INK}, borderpad=1)
    chart.update_layout(
        height=330 if narrow else 400, margin={"l": 4, "r": 12, "t": 44, "b": 8}, paper_bgcolor="white",
        plot_bgcolor="white", hovermode="closest", hoverdistance=60,
        hoverlabel={"bgcolor": "white", "font": {"size": 14, "color": INK}},
        font={"family": "Helvetica Neue, Arial, sans-serif", "size": 12, "color": INK},
    )
    chart.update_xaxes(range=[first, last], showgrid=False, nticks=5 if narrow else 8)
    chart.update_yaxes(gridcolor=GRID, zerolinecolor="#bdbdbd", automargin=True, nticks=6,
                       tickprefix="$" if m["unit"] == "$" else "", ticksuffix="%" if m["unit"] == "%" else "")
    return chart


def headline(data, metric):
    m, party = METRICS[metric], by_party(data, metric)
    if m["kind"] == "average":
        intro = f"{m['name']} averaged"
        cards = [(show(party[p], metric), f"in {p} years") for p in (L, C)]
    else:
        intro = f"{m['name']} moved by"
        cards = [(show_change(party[p], metric, m.get("rate_decimals")), f"a year under {p}s") for p in (L, C)]
    values = series(data, metric)
    note = "" if values.index[0] <= START else f"Data starts in {values.index[0].year}."
    return [
        html.H2(intro),
        html.Div(className="versus", children=[
            html.Div([html.Div(number, className="big", style={"color": COLOUR[p]}), html.Div(label)])
            for p, (number, label) in zip((L, C), cards)]),
        html.P(f"{m['why']} {note}".strip()),
        html.P("This is what happened in those years. It doesn't prove the party caused it.", className="why"),
    ]


def years_text(start, end):
    if end is not None and end.year == start.year:
        return str(start.year)
    return f"{start.year} to {end.year if end is not None else 'now'}"


def details(term, start, end, result, data, metric):
    m = METRICS[metric]
    if result is None:
        facts = f"There isn't enough {m['tab'].lower()} data to measure this time in office."
    elif m["kind"] == "average":
        facts = (f"Highest: {show(result['high'], metric)} in {result['high_date']:%B %Y}. "
                 f"Lowest: {show(result['low'], metric)} in {result['low_date']:%B %Y}.")
    else:
        facts = (f"From {show(result['first'], metric)} in {result['first_date'].year} to "
                 f"{show(result['last'], metric)} in {result['last_date'].year}, {measure(data, metric)}.")
    days = (end - start).days if end is not None else None
    if days and days < SHORT_STAY:
        facts += f" Only {days} days in office, so this says little about their choices."
    return html.Div(className="details", children=[
        html.P(facts),
        html.Ul([html.Li([f"{what}. ", html.A("Source", href=WIKI + page, target="_blank", rel="noopener",
                                              **{"aria-label": f"Source: {what}"})])
                 for what, page in term.policies]),
    ])


def leader_rows(data, metric, selected):
    results = by_term(data, metric)
    kind = METRICS[metric]["kind"]
    dates = series(data, metric).index
    biggest = max(abs(r["value"]) for r in results if r and not r.get("short"))
    rows = []
    for i, (term, (start, end), result) in enumerate(zip(TERMS, term_dates(), results)):
        if result and result.get("short"):
            result = None
        missing = "Too short" if end is not None and end > dates[0] and (end - start).days < SHORT_STAY else "No data"
        text = missing if result is None else (
            show(result["value"], metric) if kind == "average" else show_change(result["value"], metric))
        width = 0 if result is None else 100 * abs(result["value"]) / biggest
        negative = result is not None and result["value"] < 0
        bar = None if result is None else html.Span(className="bar", style={
            "width": f"{width:.1f}%", "background": "white" if negative else COLOUR[term.party],
            "borderColor": COLOUR[term.party]})
        rows.append(html.Button(
            id={"type": "leader", "index": i}, className="leader", **{"aria-expanded": str(selected == i).lower()},
            children=[
                html.Span([html.B(term.short), f" {years_text(start, end)}"], className="who"),
                html.Span(term.party, className="party", style={"color": COLOUR[term.party]}),
                html.Span(bar, className="track"), html.Span(text, className="value"),
                html.Span("−" if selected == i else "+", className="sign"),
            ]))
        if selected == i:
            rows.append(details(term, start, end, result, data, metric))
    return rows


def elections(data, metric):
    values, m = series(data, metric), METRICS[metric]
    rows, kept, changed = [], [], []
    for date, winner, party, share, new_party in ELECTIONS:
        value = at_election(values, date)
        if value is not None:
            (changed if new_party else kept).append(value)
        rows.append(html.Tr(className="changed" if new_party else "", children=[
            html.Th(f"{pd.Timestamp(date):%b %Y}"), html.Td([html.B(winner), " ", html.Span(f"{share:.0f}% of votes"),
                     html.Span(party, className="phone", style={"color": COLOUR[party]})]),
            html.Td(party, style={"color": COLOUR[party]}), html.Td("New party" if new_party else "Same party"),
            html.Td("No data" if value is None else show(value, metric)),
        ]))
    def average(found):
        return show(sum(found) / len(found), metric)

    sentence = (f"When voters switched parties, {m.get('spoken', m['tab'].lower() + ' was')} {average(changed)} on average. "
                f"When they kept the same party, it was {average(kept)}.")
    return [
        html.P(sentence, className="finding"),
        html.P(f"That compares {len(changed)} switches with {len(kept)} elections where the party stayed. "
               "It shows what voters were living with, not why each person voted."),
        html.Div(className="scroll", children=html.Table([
            html.Thead(html.Tr([html.Th(t) for t in ("Election", "Winner", "Party", "Result", m["tab"])])),
            html.Tbody(rows[::-1]),
        ])),
    ]


def create_app(data):
    app = Dash(__name__, title="Numbers over Noise")
    app.layout = html.Main([
        html.Header([html.Div("Numbers over Noise", className="name"),
                     html.H1("Every prime minister since 1968, and what the economy did next.")]),
        dcc.RadioItems({k: m["tab"] for k, m in METRICS.items()}, "inflation", id="metric", className="tabs"),
        html.Section(id="headline"),
        dcc.Graph(id="chart", config={"displayModeBar": False}),
        html.Section([html.H2("By prime minister"), html.P(id="how"), html.Div(id="leaders")]),
        html.Section([html.H2("What voters were living with on election day"), html.Div(id="elections")]),
        html.Section([
            html.H2("Read this fairly"),
            html.P("Recessions, COVID, the Bank of Canada and earlier governments all played a part. "
                   "Conservative includes the Progressive Conservatives, who last governed in 1993."),
            html.P(["Adapted from Statistics Canada data, under its Open Licence, with data from the Bank of Canada and the "
                    "Department of Finance. None of them endorses this product. Election results and policy facts link to "
                    "Wikipedia. ", html.A("See every source", target="_blank", rel="noopener",
                    href="https://github.com/yaarshawarma/canadian-economic-dashboard#data")]),
        ]),
        dcc.Store(id="selected"), dcc.Store(id="narrow"),
    ])
    app.clientside_callback("() => window.matchMedia('(max-width: 640px)').matches", Output("narrow", "data"), Input("narrow", "id"))

    @app.callback(Output("headline", "children"), Output("elections", "children"), Output("how", "children"),
                  Input("metric", "value"))
    def update_words(metric):
        how = ("Average while in office." if METRICS[metric]["kind"] == "average" else
               "Total change from the start to the end of their time in office. An outlined bar means it went down.")
        return headline(data, metric), elections(data, metric), f"{how} Choose a name to see more."

    @app.callback(Output("selected", "data"), Input({"type": "leader", "index": ALL}, "n_clicks"),
                  State("selected", "data"), prevent_initial_call=True)
    def choose(clicks, selected):
        if not any(clicks):  # the list was redrawn, nobody clicked
            return selected
        index = ctx.triggered_id["index"]
        return None if index == selected else index

    @app.callback(Output("leaders", "children"), Output("chart", "figure"), Input("metric", "value"),
                  Input("selected", "data"), Input("narrow", "data"))
    def update_view(metric, selected, narrow):
        return leader_rows(data, metric, selected), figure(data, metric, selected, narrow)

    return app


if __name__ == "__main__":
    if not fetch.DB.exists():
        print("Downloading data for the first time...")
        fetch.save(fetch.download())
    create_app(load()).run(debug=False)
