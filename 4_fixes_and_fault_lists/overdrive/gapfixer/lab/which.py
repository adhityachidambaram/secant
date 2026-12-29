"""A report with other numbers before the one the alert gives. Kinds: lines (a count first), gross (a money sum first), lines, and no fault."""
import sys, json, random, tempfile, duckdb
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import score, world
def one(a):
    code, kind, seed = a
    if score.CODE is None: score.use(code)
    rng = random.Random(seed * 17); extra = "COUNT(*) AS lines" if "lines" in kind else "ROUND(SUM(c.net) * 1.18, 2) AS with_tax"
    names = rng.sample(sorted(n for n in world.FAULTS), 2 if "two" in kind else 1) if "healthy" not in kind else []
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, names, ["margin"] if seed % 2 else [])
        f = Path(d) / "c"; put = lambda q: q.replace("SELECT\n  c.day,", f"SELECT\n  c.day,\n  {extra},", 1)
        s = json.loads((f / "sql.json").read_text()); job = next(j for j, q in s.items() if "net_revenue" in q); assert put(s[job]) != s[job]
        s[job] = put(s[job]); (f / "sql.json").write_text(json.dumps(s))
        c = json.loads((f / "changes.json").read_text())
        for x in c:
            for k in ("before", "after"):
                if x.get(k) and "net_revenue" in x[k]: x[k] = put(x[k])
        (f / "changes.json").write_text(json.dumps(c))
        con = duckdb.connect(str(f / "snapshot.duckdb")); cols = [r[1] for r in con.execute("PRAGMA table_info('daily_net')").fetchall()]
        con.execute(f"CREATE TABLE t AS SELECT d.{cols[0]}, x.v AS {extra.split()[-1]}, d.* EXCLUDE ({cols[0]}) FROM daily_net d JOIN (SELECT c.day, {extra.rsplit(' AS ', 1)[0]} AS v FROM charges c GROUP BY 1) x ON x.day = d.{cols[0]}")
        con.execute("DROP TABLE daily_net"); con.execute("ALTER TABLE t RENAME TO daily_net"); con.close()
        r = score.judge(d + "/c", key)
    return dict(kind=kind, seed=seed, **r)
if __name__ == "__main__":
    code, first, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; K = ["lines, one fault", "gross first, one fault", "lines, two faults", "lines, healthy"]
    with ProcessPoolExecutor(2) as ex: rows = list(ex.map(one, [(code, k, first + i) for k in K for i in range(n)]))
    json.dump(rows, open(out, "w"))
    for k in K:
        g = [r for r in rows if r["kind"] == k]; print(k, "|", len(g), "right", sum(bool(r.get("exact")) for r in g), "sure and wrong", sum(r.get("band") in ("HIGH", "MEDIUM") and not r.get("exact") for r in g), {b: sum(r.get("band") == b for r in g) for b in ("HIGH", "MEDIUM", "LOW")}, "closed as fine", sum(r.get("verdict") in ("FALSE_ALARM", "NO_INCIDENT") for r in g), [r["error"] for r in g if "error" in r][:1])
