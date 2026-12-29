"""Auditor A1 and A2: a report given as a CSV is the report, and a text full of comment lines doesn't stop the reading."""
import json
import time

from ingest.anything import read_any
from ingest.anything.recognise import is_query
from secant_court.court import investigate

DAYS = [f"2026-12-{d:02d}" for d in range(8, 22)]


def folder(path, factor, observed=True):
    path.mkdir()
    rows = [(d, i, 10 + (i * 7 + int(d[-2:]) * 3) % 50) for d in DAYS for i in range(60)]
    total = {d: sum(a for x, _, a in rows if x == d) for d in DAYS}
    shown = {d: round(total[d] * (factor if d == DAYS[-1] else 1), 2) for d in DAYS}
    (path / "rides.csv").write_text("ride_day,ride,price\n" + "\n".join(f"{a},{a}-{b},{c}" for a, b, c in rows))
    (path / "fares_by_day.csv").write_text("ride_day,rides,fares\n" + "\n".join(f"{d},60,{shown[d]}" for d in DAYS))
    (path / "ledger.csv").write_text("day,amount\n" + "\n".join(f"{d},{total[d]}" for d in DAYS))
    (path / "runs.csv").write_text("job,day,status,start\n" + "\n".join(f"{j},{d},success,{d}T0{h}:00:00" for d in DAYS for j, h in (("rides", 1), ("fares_by_day", 3))))
    (path / "queries").mkdir()
    (path / "queries" / "fares_by_day.sql").write_text("SELECT ride_day, COUNT(*) AS rides, SUM(price) AS fares FROM rides GROUP BY 1")
    alert = dict(id="A", day=DAYS[-1], table="fares_by_day", fired_at=f"{DAYS[-1]}T06:00:00", title="fares_by_day looks unusual", severity="high")
    (path / "alert.json").write_text(json.dumps(alert | (dict(observed=shown[DAYS[-1]]) if observed else {})))
    return shown[DAYS[-1]]


def test_a_wrong_report_in_a_csv_is_never_closed_as_fine(tmp_path):
    for name, observed in (("said", True), ("unsaid", False)):
        shown = folder(tmp_path / name, 0.8, observed)
        found = investigate(read_any(tmp_path / name, tmp_path / f"{name}_out"))
        assert found["verdict"] != "FALSE_ALARM" and found["incident"]["reported"] == shown


def test_a_right_report_in_a_csv_is_still_closed(tmp_path):
    folder(tmp_path / "in", 1.0)
    assert investigate(read_any(tmp_path / "in", tmp_path / "out"))["verdict"] == "FALSE_ALARM"


def test_many_comment_lines_are_read_at_once():
    started = time.perf_counter()
    assert not is_query("-- see the runbook\n" * 5000 + "ALTER TABLE t ADD COLUMN n text")
    assert not is_query("/* a */ " * 5000 + "ALTER TABLE t")
    assert is_query("-- a\n  -- b\n/* c ** d */\nSELECT 1")
    assert time.perf_counter() - started < 2
