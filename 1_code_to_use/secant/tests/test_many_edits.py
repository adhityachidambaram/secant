"""Auditor B4: dozens of edits that each move the total, and one of them is the fault. The search stays small and the right one comes first."""
import json

import duckdb
from test_many_faults import DAYS, TODAY

from secant_court.court import investigate

N = 40


def crowd(path, guilty):
    path.mkdir()
    con = duckdb.connect(str(path / "snapshot.duckdb"))
    con.execute("CREATE TABLE sales AS SELECT DATE '2026-12-10' + CAST(d AS INTEGER) AS day, i AS id, i % 200 AS shop, ROUND(10 + (hash(i * 31 + d) % 8000) / 100.0, 2) AS amount FROM range(12) x(d), range(600) y(i)")
    lines, changes = ["SELECT day, ROUND(SUM(amount), 2) AS total", "FROM sales", "WHERE amount > 0", "GROUP BY day"], []
    healthy = "\n".join(lines)
    for t in range(N):
        before = "\n".join(lines)
        lines.insert(-1, f"  AND shop <> {t}")
        changes.append(dict(id=f"c{t}", at=f"2026-12-20T10:{t:02d}:00", kind="sql", target="sum", summary=f"Leave shop {t} out", before=before, after="\n".join(lines)))
    now, right = "\n".join(lines), "\n".join(x for x in lines if x not in [f"  AND shop <> {g}" for g in guilty])
    total = lambda q, d: con.execute(f"SELECT total FROM ({q}) WHERE day = '{d}'").fetchone()[0]
    ledger, shown = {d: total(right if d == TODAY else healthy, d) for d in DAYS}, total(now, TODAY)
    con.execute("CREATE TABLE income (day DATE, total DOUBLE)")
    con.executemany("INSERT INTO income VALUES (?, ?)", [(d, shown if d == TODAY else ledger[d]) for d in DAYS])
    con.close()
    jobs = {"load": dict(inputs=[], outputs=["sales"]), "sum": dict(inputs=["sales"], outputs=["income"]), "page": dict(inputs=["income"], outputs=[])}
    files = dict(alert=dict(id="A", day=TODAY, node="page", fired_at=f"{TODAY}T06:00:00", kind="value_mismatch", observed=shown, expected=ledger[TODAY]), jobs=jobs, ledger=ledger, sql=dict(sum=now), past_incidents=[],
                 changes=changes, metrics={t: {d: dict(rows=n) for d in DAYS} for t, n in (("sales", 600), ("income", 1))}, runs=[dict(job=j, day=d, status="SUCCESS", start=f"{d}T0{h}:00:00") for d in DAYS for h, j in enumerate(jobs, 1)])
    for name, value in files.items():
        (path / f"{name}.json").write_text(json.dumps(value))
    (path / "logs.jsonl").write_text("")
    return path


def test_one_faulty_edit_among_forty_comes_first(tmp_path):
    found = investigate(crowd(tmp_path / "in", [23]))
    assert found["root"] == "change:c23" and found["repair"]["members"] == ["change:c23"] and found["repair"]["worlds_compared"] < 3_000


def test_with_two_among_forty_nothing_innocent_is_sure(tmp_path):
    found = investigate(crowd(tmp_path / "in", [7, 31]))
    assert found["root"] in ("change:c7", "change:c31") or found["band"] == "LOW"
