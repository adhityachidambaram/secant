"""Overdrive gap 4: a report with several numbers, and an alert that gives one without saying which."""
import json

import duckdb
import pytest
from test_step_without_a_query import DAYS, TODAY, folder

from secant_court.court import investigate


def several(path, columns, observed=None):
    """The same report, with other numbers before the one that the alert means."""
    folder(path)
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    query = f"SELECT day, {columns}, SUM(amount) AS total FROM priced GROUP BY day"
    con.execute(f"CREATE OR REPLACE TABLE income AS {query}")
    con.close()
    sql, alert = json.loads((path / "sql.json").read_text()), json.loads((path / "alert.json").read_text())
    (path / "sql.json").write_text(json.dumps(sql | dict(sum_up=query)))
    (path / "alert.json").write_text(json.dumps(alert | ({} if observed is None else dict(observed=observed))))
    return path


@pytest.mark.parametrize("columns", ["COUNT(*) AS orders", "SUM(amount) / 1.1 AS net, COUNT(*) AS orders"])
def test_the_number_that_says_what_the_alert_says_is_meant(tmp_path, columns):
    found = investigate(several(tmp_path / "in", columns))
    assert found["root"] == "change:c1" and found["band"] == "HIGH" and any("total is taken" in f for f in found["injection_flags"])


def test_two_columns_with_the_same_number_are_not_chosen_between(tmp_path):
    found = investigate(several(tmp_path / "in", "COUNT(*) AS orders, SUM(amount) AS again"))
    assert not any("is taken, because it alone" in f for f in found["injection_flags"])


def test_a_number_that_no_column_shows_is_found_by_the_healthy_days(tmp_path):
    found = investigate(several(tmp_path / "in", "COUNT(*) AS orders", observed=1.0))
    assert len(DAYS) > 7 and TODAY and any("agreed with the ledger" in f for f in found["injection_flags"])
