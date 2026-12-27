# Numbers over Noise

Every Canadian prime minister since 1968, and what the economy did next.

![The dashboard on the Inflation topic: Liberal and Conservative averages, and a line coloured by the party in power](docs/dashboard.png)

## Why

People vote on the economy, but it is hard to see what happened under each leader and party. This dashboard links every prime minister to their party and shows the official numbers for their years in office.

## What you see

- **Nine measures:** inflation, unemployment, growth, interest rates, home prices, federal debt, household debt, inequality and real wages.
- **The two parties side by side:** the average while each party governed, or how fast debt, inequality and wages moved.
- **One line, coloured by party:** red for Liberal, blue for Conservative.
- **Each prime minister:** choose a name for their high, low and key policies, with a source for each policy.
- **Every election since 1968:** who won, and what voters were living with that day.

These numbers show what happened while each party governed. They don't prove the party caused it.

The first version was made in early 2025. This one was rebuilt from scratch in December 2026.

## Run it

You need [uv](https://docs.astral.sh/uv/). No API keys are required.

```bash
uv run fetch.py
uv run app.py
```

Then open http://127.0.0.1:8050. Run `fetch.py` again whenever you want newer data.

## How it works

1. `fetch.py` downloads eight series, adds the federal debt file, and stores them in a local SQLite database. If a series fails, it stops and keeps the old data.
2. `queries.sql` calculates growth from the same period a year earlier, and removes inflation from wages.
3. `history.py` lists the prime ministers, their policies and every election.
4. `app.py` works out the results for each term and party, and builds the page with Plotly Dash.

## Data

| Measure | Source | Series | Starts |
|---|---|---|---|
| Real GDP growth | Statistics Canada 36-10-0104-01 | v62305752 | 1962 |
| Inflation (CPI, all items) | Statistics Canada 18-10-0004-01 | v41690973 | 1915 |
| Unemployment rate | Statistics Canada 14-10-0287-01 | v2062815 | 1976 |
| New home price growth | Statistics Canada 18-10-0205-01 | v111955442 | 1982 |
| Household debt to disposable income | Statistics Canada 38-10-0238-01 | v1038036698 | 1990 |
| Inequality (Gini, income after tax) | Statistics Canada 11-10-0134-01 | v96439638 | 1976 |
| Average hourly wage | Statistics Canada 14-10-0064-01 | v2196615 | 1997 |
| Bank Rate | Bank of Canada | V122530 | 1960 |
| Federal debt (accumulated deficit, % of GDP) | Department of Finance, [Fiscal Reference Tables 2026](https://www.canada.ca/en/department-finance/services/publications/fiscal-reference-tables/2026/part-1.html), Table 2 | `data/federal_debt.csv` | 1967 |

Election results, dates in office and policies come from Wikipedia. Each policy links to its page.

## How terms are measured

- **Averages** use every figure dated within a term. A party's average covers all its years together, so longer terms count for more.
- **Changes** compare the figures closest to the start and end of a term. A party's result is its total change divided by the years covered.
- **Election day** uses the latest figure for a period that started before the vote. Voters may not have seen it yet.
- **Conservative** includes the Progressive Conservatives, who last governed in 1993.

## Limits

- Some measures start after 1968, so they cover fewer prime ministers. Those terms say "No data".
- Federal debt has a break in 1983-84, when the government changed its accounting. Earlier years are not directly comparable.
- Debt, inequality and wages are mostly yearly figures, so terms under a year say "Too short".
- Statistics Canada revises past data, so numbers can change after a new download.
- The Bank Rate is not the policy rate. It is normally a quarter point above the target for the overnight rate.

## Tests

```bash
uv run pytest
```

## Sources

Adapted from Statistics Canada data under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence), from Bank of Canada data under its [terms of use](https://www.bankofcanada.ca/terms/), and from Department of Finance Canada tables. None of them endorses this product.
