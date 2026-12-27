# Canadian Economic Dashboard

An interactive dashboard of Canada's economy: growth, inflation, unemployment, interest rates, housing and household debt. It uses official data from the Statistics Canada and Bank of Canada APIs.

First made in 2025. This version was rebuilt from scratch in December 2026.

![The dashboard, showing headline numbers above charts of each indicator](docs/dashboard.png)

## Run it

You need [uv](https://docs.astral.sh/uv/). No API keys are required.

```bash
uv run fetch.py
uv run app.py
```

Then open http://127.0.0.1:8050. Run `fetch.py` again whenever you want newer data.

## How it works

1. `fetch.py` downloads eight series and stores them in a local SQLite database. If a series fails, it stops and keeps the old data.
2. `queries.sql` calculates growth from the same period a year earlier.
3. `app.py` draws the charts with Plotly Dash. A slider changes the years shown, and a table gives yearly averages.

## Data

| Indicator | Source | Series | Starts |
|---|---|---|---|
| Real GDP growth | Statistics Canada 36-10-0104-01 | v62305752 | 1962 |
| Inflation (CPI, all items) | Statistics Canada 18-10-0004-01 | v41690973 | 1915 |
| Unemployment rate | Statistics Canada 14-10-0287-01 | v2062815 | 1976 |
| New home price growth | Statistics Canada 18-10-0205-01 | v111955442 | 1982 |
| Housing starts | Statistics Canada 34-10-0158-01 | v52300157 | 1990 |
| Household debt to disposable income | Statistics Canada 38-10-0238-01 | v1038036698 | 1990 |
| Government bond yield, over 10 years | Statistics Canada 10-10-0122-01 | v122487 | 1936 |
| Bank Rate | Bank of Canada | V122530 | 1960 |

The charts begin in 1962, the first year with GDP growth.

## Limits

- Statistics Canada revises past data, so numbers can change after a new download.
- Growth rates are calculated here from published levels, so they can differ slightly from headline figures because of rounding.
- The Bank Rate is not the policy rate. It is normally a quarter point above the target for the overnight rate.

## Tests

```bash
uv run pytest
```

## Sources

Adapted from Statistics Canada data under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence), and from Bank of Canada data under its [terms of use](https://www.bankofcanada.ca/terms/). Neither organization endorses this product.
