"""Auditor A5 and S7: a ledger with several rows a day, and two files that disagree. The order in which they are read never settles the number."""
import json
from random import Random

import pytest

from ingest.anything import read_any
from secant_court.court import investigate

DAYS = [f"2026-12-{d:02d}" for d in range(8, 22)]
TODAY = DAYS[-1]
RIGHT = {d: round(4000 + 300 * Random(d).random(), 2) for d in DAYS}


def export(path, files, factor=1.0, alert=None):
    path.mkdir()
    shown = {d: round(RIGHT[d] * (factor if d == TODAY else 1), 2) for d in DAYS}
    rows = [f"{d},{d}-{i},{round(RIGHT[d] / 40, 4)}" for d in DAYS for i in range(40)]
    (path / "orders.csv").write_text("order_date,order_id,amount\n" + "\n".join(rows))
    (path / "daily_revenue.csv").write_text("day,revenue\n" + "\n".join(f"{d},{v}" for d, v in shown.items()))
    (path / "daily_revenue.sql").write_text("SELECT order_date AS day, ROUND(SUM(amount), 2) AS revenue FROM orders GROUP BY 1")
    (path / "runs.csv").write_text("job,day,status,start\n" + "\n".join(f"{j},{d},success,{d}T0{h}:00:00" for d in DAYS for j, h in (("orders", 1), ("daily_revenue", 3))))
    (path / "alert.json").write_text(json.dumps(dict(id="A1", day=TODAY, table="daily_revenue", fired_at=f"{TODAY}T06:00:00", title="daily_revenue looks unusual", observed=shown[TODAY]) | (alert or {})))
    for name, lines in files.items():
        (path / name).write_text("\n".join(lines))
    out = path.parent / "out"
    read_any(path, out)
    source = json.loads((out / "source.json").read_text())
    return json.loads((out / "ledger.json").read_text()), " ".join(source["assumed"] + source["not_available"]), out


def plain(change=None):
    return ["day,amount", *(f"{d},{(change or {}).get(d, RIGHT[d])}" for d in DAYS)]


def test_rows_by_region_add_up_to_the_day(tmp_path):
    ledger, said, out = export(tmp_path / "in", {"ledger.csv": ["day,region,amount", *(f"{d},{r},{round(RIGHT[d] * s, 4)}" for d in DAYS for r, s in (("EU", .5), ("US", .3), ("APAC", .2)))]})
    assert all(abs(ledger[d] - RIGHT[d]) < 0.01 for d in DAYS) and "by region" in said
    assert investigate(out)["root"] is None


def test_a_row_for_the_whole_is_not_added_to_its_parts(tmp_path):
    ledger, *_ = export(tmp_path / "in", {"ledger.csv": ["day,region,amount", *(f"{d},{r},{round(RIGHT[d] * s, 2)}" for d in DAYS for r, s in (("EU", .5), ("total", 1), ("US", .5)))]})
    assert ledger == RIGHT


def test_a_final_number_replaces_a_provisional_one(tmp_path):
    ledger, *_ = export(tmp_path / "in", {"ledger.csv": ["day,amount,status", *(x for d in DAYS for x in (f"{d},{RIGHT[d]},final", f"{d},{RIGHT[d] * .9},provisional"))]})
    assert ledger == RIGHT


def test_several_currencies_are_not_added_up(tmp_path):
    ledger, said, _ = export(tmp_path / "in", {"ledger.csv": ["day,currency,amount", *(f"{d},{c},{RIGHT[d] / 2}" for d in DAYS for c in ("EUR", "INR"))]})
    assert ledger == {} and "several currencies" in said


@pytest.mark.parametrize("names", [("ledger.csv", "ledger_old.csv"), ("z_ledger.csv", "ledger.csv")])
@pytest.mark.parametrize("factor", [1.0, 0.8])
def test_two_ledgers_that_disagree_today_settle_nothing(tmp_path, names, factor):
    ledger, said, out = export(tmp_path / "in", {names[0]: plain(), names[1]: plain({TODAY: round(RIGHT[TODAY] * .8, 2)})}, factor)
    assert TODAY not in ledger and len(ledger) == len(DAYS) - 1 and "They disagree" in said and "ask finance" in said
    found = investigate(out)
    assert found["verdict"] not in ("FALSE_ALARM", "NO_INCIDENT") and found["band"] == "LOW"


def test_the_one_that_the_alert_states_is_taken(tmp_path):
    ledger, said, _ = export(tmp_path / "in", {"ledger.csv": plain(), "ledger_old.csv": plain({TODAY: 1000.0})}, 0.8, dict(expected=RIGHT[TODAY]))
    assert ledger[TODAY] == RIGHT[TODAY] and "the alert states" in said


def test_a_ledger_about_something_else_is_left_out(tmp_path):
    ledger, said, _ = export(tmp_path / "in", {"ledger.csv": plain(), "tax_ledger.csv": plain({d: round(v * .18, 2) for d, v in RIGHT.items()})}, 0.8)
    assert ledger == RIGHT and "is not used as the reference" in said
