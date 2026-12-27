# Numbers over Noise

A Canadian economic dashboard that shows one number at a time. Pick a topic, read what it means in plain English, then see how it has changed since the 1960s.

![The dashboard on the Prices topic: the latest inflation rate, a one-line explanation and a chart with key events marked](docs/dashboard.png)

## Why

Economic data is easy to find and hard to read. This dashboard explains each number without jargon and shows what was happening at the time.

## What you see

- **Seven topics:** growth, prices, jobs, interest rates, home prices, home building and household debt.
- **One headline:** the latest number, a sentence saying what it means, and how it compares with the past 10 years.
- **Context on the chart:** who was Prime Minister, and events such as the 1973 oil shock and COVID-19. This shows timing, not proof of cause.
- **Why it matters:** a short explanation for each topic.

The first version was made in early 2025. This one was rebuilt from scratch in December 2026.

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
3. `history.py` lists the Prime Ministers and events shown on the charts.
4. `app.py` builds the page with Plotly Dash.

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

The page begins in 1962, the first year with GDP growth.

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
