"""B4: many edits that each move the total, one to three of them faults. python loud.py <code> <edits> <faults> <seed> [multiplying]"""
import sys, json, random, time, resource, tempfile, datetime as dt
from pathlib import Path
import duckdb
code, n, k, seed = sys.argv[1], *map(int, sys.argv[2:5]); mult = len(sys.argv) > 5; sys.path.insert(0, code)
from secant_court import court
r = random.Random(seed); out = Path(tempfile.mkdtemp()); ds = [str(dt.date(2026, 12, 21) - dt.timedelta(days=i)) for i in range(8, -1, -1)]; d = ds[-1]
data = [(x, i, f"R{i % 400:03d}", f"P{i * 7 % 311:03d}", round(r.uniform(10, 90), 2)) for x in ds for i in range(800)]
con = duckdb.connect(str(out / "snapshot.duckdb")); con.execute("create table orders(day date, order_no integer, region varchar, product varchar, amount double)"); con.executemany("insert into orders values (?,?,?,?,?)", data)
sel = ["SELECT day, ROUND(SUM(amount), 2) AS revenue", "FROM orders", "WHERE amount > 0", "GROUP BY 1"]; healthy = "\n".join(sel); ch, line = [], []
for t in range(n):
    b = "\n".join(sel); l = f"  AND {'product' if mult and t % 2 else 'region'} <> '{'P' if mult and t % 2 else 'R'}{r.randrange(300):03d}'"
    while l in line: l = f"  AND region <> 'R{r.randrange(400):03d}'"
    line.append(l); sel.insert(-1, l); ch.append(dict(id=f"c{t}", at=f"{ds[-2]}T{10 + t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}", kind="sql", target="build", summary=f"Leave one out {t}", before=b, after="\n".join(sel)))
bad = sorted(r.sample(range(n), k)); q = lambda s, x: con.execute(f"select revenue from ({s}) where day = '{x}'").fetchone()[0]
right = "\n".join(s for s in sel if s not in [line[i] for i in bad]); truth = {x: q(healthy if x != d else right, x) for x in ds}; obs = q("\n".join(sel), d)
con.execute("create table revenue(day date, revenue double)")
for x in ds: con.execute("insert into revenue values (?,?)", [x, obs if x == d else truth[x]])
m = {t: {x: dict(rows=c) for x in ds} for t, c in (("orders", 800), ("revenue", 1))}; con.close(); w = lambda f, v: (out / f).write_text(json.dumps(v))
w("alert.json", dict(id="A", day=d, node="report", fired_at=f"{d}T06:00:00", kind="value_mismatch", observed=obs, expected=truth[d])); w("changes.json", ch); w("sql.json", {"build": "\n".join(sel)}); w("metrics.json", m); w("ledger.json", truth)
w("jobs.json", {"load": dict(inputs=[], outputs=["orders"]), "build": dict(inputs=["orders"], outputs=["revenue"]), "report": dict(inputs=["revenue"], outputs=[])})
w("runs.json", [dict(job=j, day=x, status="SUCCESS", start=f"{x}T0{h}:00:00") for x in ds for j, h in (("load", 1), ("build", 2), ("report", 3))]); (out / "logs.jsonl").write_text("")
t = time.time(); x = court.investigate(str(out)); (__import__("os").environ.get("SHOW") and [print(e["belief"], e["total"], e["undone"]) for e in x["repair"]["explanations"][:6]] + [print(sorted(x["repair"]["support"].items(), key=lambda a: -a[1])[:5], truth[d], obs, [len(c) for c in [ch]])]); got = sorted(s for s in (x["root"], *x["others_confirmed"]) if s); want = sorted(f"change:c{i}" for i in bad)
print(f"{n} edits {k} faults seed {seed}{' two ways' if mult else ''}: {time.time() - t:.1f}s {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024}MB {'RIGHT' if got == want else 'not right'} {x['band']} named {got[:4]} want {want} worlds {x['repair'] and x['repair']['worlds_compared']} replays {x['usage']['replays']} {x['repair'] and x['repair']['status']}", flush=True)
