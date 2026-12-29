"""Overdrive gap 4: a ledger in cents says the same as the report. Healthy days show the unit; a report that jumps by a hundred itself stays a fault."""
import json

import duckdb
import pytest

from secant_court.court import investigate

DAYS = [f"2026-12-{d:02d}" for d in range(10, 22)]
TODAY = DAYS[-1]


def folder(path, report_today=1.0, unit=1.0, unit_today=None):
    path.mkdir()
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    con.execute("CREATE TABLE sales (day DATE, id INTEGER, amount DOUBLE)")
    con.execute("CREATE TABLE income (day DATE, total DOUBLE)")
    truth, before = {}, "SELECT day, SUM(amount) AS total FROM sales GROUP BY day"
    after = before.replace("SUM(amount)", f"SUM(amount) * {report_today}")
    for k, d in enumerate(DAYS):
        rows = [(d, i, 20 + (i * 13 + k * 5) % 40) for i in range(50)]
        con.executemany("INSERT INTO sales VALUES (?, ?, ?)", rows)
        truth[d] = float(sum(r[2] for r in rows))
        con.execute("INSERT INTO income VALUES (?, ?)", [d, truth[d] * (report_today if d == TODAY else 1)])
    con.close()
    ledger = {d: v * (unit_today if unit_today and d == TODAY else unit) for d, v in truth.items()}
    jobs = {"load": dict(inputs=[], outputs=["sales"]), "sum_up": dict(inputs=["sales"], outputs=["income"]), "page": dict(inputs=["income"], outputs=[])}
    faulty = report_today != 1
    files = dict(alert=dict(id="A", day=TODAY, node="page", fired_at=f"{TODAY}T06:00:00", kind="value_mismatch" if faulty else "unusual_level", observed=truth[TODAY] * report_today, expected=ledger[TODAY]),
                 jobs=jobs, ledger=ledger, sql={"sum_up": after if faulty else before}, past_incidents=[],
                 changes=[dict(id="c1", at="2026-12-20T15:00:00", kind="sql", target="sum_up", summary="Tidy the sum", before=before, after=after)] if faulty else [],
                 metrics={t: {d: dict(rows=n) for d in DAYS} for t, n in (("sales", 50), ("income", 1))},
                 runs=[dict(job=j, day=d, status="SUCCESS", start=f"{d}T0{h}:00:00") for d in DAYS for h, j in enumerate(jobs, 1)])
    for name, value in files.items():
        (path / f"{name}.json").write_text(json.dumps(value))
    (path / "logs.jsonl").write_text(json.dumps(dict(ts=f"{TODAY}T02:00:00", node="load", level="INFO", msg="done")))
    return truth[TODAY]


@pytest.mark.parametrize("unit, unit_today", [(100, None), (0.001, None), (1, 100)])
def test_another_unit_is_no_incident_and_hides_none(tmp_path, unit, unit_today):
    folder(tmp_path / "fine", unit=unit, unit_today=unit_today)
    assert investigate(tmp_path / "fine")["verdict"] == "FALSE_ALARM"
    true = folder(tmp_path / "faulty", 0.8, unit, unit_today)
    found = investigate(tmp_path / "faulty")
    assert found["root"] == "change:c1" and found["reference"]["value"] == pytest.approx(true)


def test_a_report_a_hundred_times_too_high_stays_a_fault(tmp_path):
    folder(tmp_path / "in", 100)
    assert investigate(tmp_path / "in")["root"] == "change:c1"
