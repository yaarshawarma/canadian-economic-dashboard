import pandas as pd
import pytest

import app
import fetch
from history import ELECTIONS, TERMS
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


def test_term_average_only_counts_days_in_office():
    values = pd.Series([1.0, 3.0, 5.0, 100.0], index=pd.to_datetime(["2000-01-01", "2001-01-01", "2002-01-01", "2003-01-01"]))
    result = app.summarise(values, pd.Timestamp("2001-01-01"), pd.Timestamp("2003-01-01"), "average")
    assert result["value"] == 4 and result["high"] == 5


def test_term_change_runs_from_start_to_end():
    values = pd.Series([10.0, 20.0, 50.0], index=pd.to_datetime(["2000-03-31", "2001-03-31", "2002-03-31"]))
    result = app.summarise(values, pd.Timestamp("2000-04-10"), pd.Timestamp("2002-02-01"), "change")
    assert result["value"] == 40


def test_term_before_the_data_starts_has_no_result():
    values = pd.Series([10.0, 20.0], index=pd.to_datetime(["1997-07-01", "1998-07-01"]))
    for kind in ("average", "change"):
        assert app.summarise(values, pd.Timestamp("1984-09-17"), pd.Timestamp("1993-06-25"), kind) is None


def test_election_uses_the_latest_earlier_figure():
    values = pd.Series([4.0, 6.0], index=pd.to_datetime(["2015-10-01", "2015-11-01"]))
    assert app.at_election(values, "2015-10-19") == 4
    assert app.at_election(values, "2010-01-01") is None
    assert app.at_election(values, "2020-01-01") is None


def test_changes_are_shown_in_points():
    assert app.show_change(1.26, "federal_debt") == "+1.3 points"
    assert app.show_change(-0.5, "real_wage") == "-$0.50"


def test_history_is_in_order_and_consistent():
    starts = [t.start for t in TERMS]
    assert starts == sorted(starts)
    assert all(t.party in ("Liberal", "Conservative") and t.policies for t in TERMS)
    previous = "Liberal"  # Pierre Trudeau governed before the 1968 vote
    for date, _, party, share, new_party in ELECTIONS:
        assert new_party == (party != previous), date
        assert 25 < share < 60
        previous = party


def test_election_winner_governs_next():
    for date, winner, party, *_ in ELECTIONS:
        after = (pd.Timestamp(date) + pd.Timedelta(days=25)).strftime("%Y-%m-%d")
        term = [t for t in TERMS if t.start <= after][-1]
        assert term.party == party and term.name.startswith(winner), date


def test_federal_debt_file_is_complete():
    rows = fetch.read_federal_debt()
    assert len(rows) == 60 and rows[0] == ("federal_debt", "1967-03-31", 26.5)
    assert ("federal_debt", "1996-03-31", 66.6) in rows and rows[-1] == ("federal_debt", "2026-03-31", 40.2)


def test_short_terms_are_marked_for_yearly_figures():
    values = pd.Series([62.5, 65.3], index=pd.to_datetime(["1993-03-31", "1994-03-31"]))
    short = app.summarise(values, pd.Timestamp("1993-06-25"), pd.Timestamp("1993-11-04"), "change")
    assert short["short"]
    current = app.summarise(values, pd.Timestamp("1993-06-25"), None, "change")
    assert not current["short"]
