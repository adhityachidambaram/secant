"""Counterfactual fidelity: the copy no longer holds what the night's run read, and rows that nothing can bring back."""
import json

import duckdb
import pytest
from test_step_without_a_query import CLEAN, TODAY, folder

from secant_court.court import investigate


def moved(path, sql, edited="tidy"):
    folder(path)
    if edited == "price":  # the same loss, brought in one step later
        q, c = json.loads((path / "sql.json").read_text()), json.loads((path / "changes.json").read_text())
        before = q["price"]
        q |= dict(tidy=CLEAN, price=before + " WHERE shop <> 'b'")
        c[0] |= dict(target="price", before=before, after=q["price"])
        (path / "sql.json").write_text(json.dumps(q))
        (path / "changes.json").write_text(json.dumps(c))
        con = duckdb.connect(str(path / "snapshot.duckdb"))
        con.execute(f"DELETE FROM clean WHERE day = '{TODAY}'")
        con.execute(f"INSERT INTO clean SELECT * FROM ({CLEAN}) WHERE day = '{TODAY}'")
        con.close()
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    con.execute(sql)
    con.close()
    return investigate(path)


SINCE = [f"INSERT INTO sales SELECT day, id + 900, shop, amount FROM sales WHERE day = '{TODAY}' AND id % 4 = 0", f"UPDATE sales SET amount = amount * 1.3 WHERE day = '{TODAY}'", f"DELETE FROM sales WHERE day = '{TODAY}' AND id % 6 = 0"]


@pytest.mark.parametrize("sql", SINCE)
def test_a_later_edit_is_tried_on_the_table_that_still_stands(tmp_path, sql):
    found = moved(tmp_path / "in", sql, "price")
    assert found["root"] == "change:c1" and found["band"] == "HIGH" and found["repair"]["status"] == "restored" and abs(found["repair"]["residual"]) < 0.02
    assert any("the copy has changed since that night" in f for f in found["injection_flags"])


@pytest.mark.parametrize("sql", SINCE)
def test_an_edit_before_it_is_neither_proven_nor_cleared(tmp_path, sql):
    found = moved(tmp_path / "in", sql)
    assert found["suspects"]["change:c1"]["verdict"] != "CLEARED" and found["root"] in (None, "change:c1") and found["band"] == "LOW"
    assert any("the copy has changed since that night" in r or "no longer as it was that night" in r for r in found["closure"]["reasons"]) and not found["closure"]["passed"]


def test_a_stand_in_for_lost_rows_is_called_an_estimate(tmp_path):
    folder(tmp_path / "in")
    path = tmp_path / "in"
    q = json.loads((path / "sql.json").read_text()) | dict(tidy=CLEAN)
    (path / "sql.json").write_text(json.dumps(q))
    (path / "changes.json").write_text("[]")
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    con.execute(f"DELETE FROM sales WHERE day = '{TODAY}' AND id % 2 = 0")
    for table, query in (("clean", CLEAN), ("priced", q["price"]), ("income", q["sum_up"])):
        con.execute(f"DELETE FROM {table} WHERE day = '{TODAY}'")
        con.execute(f"INSERT INTO {table} SELECT * FROM ({query}) WHERE day = '{TODAY}'")
    shown = con.execute(f"SELECT total FROM income WHERE day = '{TODAY}'").fetchone()[0]
    con.close()
    (path / "alert.json").write_text(json.dumps(json.loads((path / "alert.json").read_text()) | dict(observed=shown)))
    m = json.loads((path / "metrics.json").read_text())
    for t in ("sales", "clean", "priced"):
        m[t][TODAY]["rows"] = 31
    (path / "metrics.json").write_text(json.dumps(m))
    found = investigate(path)
    said = [c for c in found["claims"] if c["claim_type"] == "repair"]
    assert found["repair"]["basis"] == "estimated" and said and all(c["status"] == "ESTIMATED" and "This is an estimate" in c["text"] for c in said) and found["outcome"] != "VERIFIED"
