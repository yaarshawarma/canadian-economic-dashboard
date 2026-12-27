import pytest

import app
import fetch
from series import STATCAN


@pytest.fixture
def data(tmp_path):
    rows = [
        ("cpi", "2023-01-01", 100.0), ("cpi", "2024-01-01", 103.0), ("cpi", "2025-02-01", 110.0),
        ("real_gdp", "2023-01-01", 200.0), ("real_gdp", "2024-01-01", 198.0),
        ("unemployment", "2024-01-01", 5.7),
    ]
    db = tmp_path / "test.db"
    fetch.save(rows, db)
    return app.load(db)


def value(data, indicator, date):
    return data[(data.indicator == indicator) & (data.date == date)].value.tolist()


def test_growth_compares_with_same_month_last_year(data):
    assert value(data, "inflation", "2024-01-01") == pytest.approx([3.0])
    assert value(data, "gdp_growth", "2024-01-01") == pytest.approx([-1.0])


def test_growth_is_missing_when_last_year_is_missing(data):
    assert value(data, "inflation", "2025-02-01") == []


def test_rates_pass_through_unchanged(data):
    assert value(data, "unemployment", "2024-01-01") == [5.7]


def test_saving_twice_does_not_duplicate(tmp_path):
    db = tmp_path / "test.db"
    for _ in range(2):
        fetch.save([("cpi", "2024-01-01", 100.0)], db)
    import sqlite3
    assert sqlite3.connect(db).execute("SELECT COUNT(*) FROM observations").fetchone() == (1,)


def test_failed_series_raises():
    with pytest.raises(ValueError):
        fetch.parse_statcan([{"status": "FAILED", "object": "bad vector"}])


def test_missing_series_raises():
    vector = STATCAN["cpi"][0]
    ok = [{"status": "SUCCESS", "object": {"vectorId": vector, "vectorDataPoint": []}}]
    with pytest.raises(ValueError, match="Missing"):
        fetch.parse_statcan(ok)


def test_boc_blank_values_are_skipped():
    payload = {"observations": [
        {"d": "2024-01-01", "V122530": {"v": "5.25"}},
        {"d": "2024-02-01", "V122530": {"v": ""}},
    ]}
    assert fetch.parse_boc(payload) == [("bank_rate", "2024-01-01", 5.25)]


def test_terms_are_cut_to_the_dates_shown():
    import pandas as pd
    start, end = pd.Timestamp("2015-01-01"), pd.Timestamp("2025-06-01")
    found = list(app.terms(start, end))
    assert [t[0] for t in found] == ["Harper", "J. Trudeau", "Carney"]
    assert found[0][1] == start and found[-1][2] == end


def test_comparison_uses_only_the_last_ten_years():
    import pandas as pd
    values = pd.Series([50.0, 2.0, 4.0], index=pd.to_datetime(["2000-01-01", "2020-01-01", "2024-01-01"]))
    assert app.comparison(values, app.TOPICS["prices"]) == "That is above the 10-year average of 3.0%."
