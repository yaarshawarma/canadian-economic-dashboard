"""Download every series and store it in a local SQLite database.

Run: uv run fetch.py
"""

import csv
import sqlite3
from pathlib import Path

import requests

from series import BANK_OF_CANADA, FEDERAL_DEBT_CSV, STATCAN

DB = Path(__file__).with_name("economy.db")
STATCAN_URL = "https://www150.statcan.gc.ca/t1/wds/rest/getDataFromVectorsAndLatestNPeriods"
BOC_URL = "https://www.bankofcanada.ca/valet/observations/{}/json"


def parse_statcan(payload):
    """Return (series, date, value) rows. Raises if any series failed."""
    names = {vector: name for name, (vector, _, _) in STATCAN.items()}
    rows, seen = [], set()
    for item in payload:
        if item["status"] != "SUCCESS":
            raise ValueError(f"Statistics Canada returned an error: {item}")
        name = names[item["object"]["vectorId"]]
        seen.add(name)
        for point in item["object"]["vectorDataPoint"]:
            if point["value"] is not None:
                rows.append((name, point["refPer"], float(point["value"])))
    if missing := set(STATCAN) - seen:
        raise ValueError(f"Missing from Statistics Canada: {sorted(missing)}")
    return rows


def parse_boc(payload):
    rows = []
    for observation in payload["observations"]:
        for name, (series, _) in BANK_OF_CANADA.items():
            value = observation.get(series, {}).get("v")
            if value not in (None, ""):
                rows.append((name, observation["d"], float(value)))
    return rows


def read_federal_debt():
    with open(Path(__file__).parent / FEDERAL_DEBT_CSV, newline="") as file:
        return [("federal_debt", row["date"], float(row["percent_of_gdp"])) for row in csv.DictReader(file)]


def download():
    body = [{"vectorId": vector, "latestN": 2000} for vector, _, _ in STATCAN.values()]
    statcan = requests.post(STATCAN_URL, json=body, timeout=60)
    statcan.raise_for_status()
    codes = ",".join(series for series, _ in BANK_OF_CANADA.values())
    boc = requests.get(BOC_URL.format(codes), params={"start_date": "1960-01-01"}, timeout=60)
    boc.raise_for_status()
    return parse_statcan(statcan.json()) + parse_boc(boc.json()) + read_federal_debt()


def save(rows, db=DB):
    """Replace the stored data in one transaction, so a failed run keeps the old data."""
    connection = sqlite3.connect(db)
    with connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS observations (
                   series TEXT NOT NULL,
                   date   TEXT NOT NULL,
                   value  REAL NOT NULL,
                   PRIMARY KEY (series, date)
               )"""
        )
        connection.execute("DELETE FROM observations")
        connection.executemany("INSERT INTO observations VALUES (?, ?, ?)", rows)
    connection.close()


if __name__ == "__main__":
    data = download()
    save(data)
    print(f"Saved {len(data):,} observations to {DB.name}")
