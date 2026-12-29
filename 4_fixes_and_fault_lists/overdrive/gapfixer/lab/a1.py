"""A1: the report comes as a CSV beside its input. a1.py <code> <first seed> <n>"""
import sys, json, random, tempfile, datetime as dt
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
import duckdb, score
D0 = dt.date(2026, 12, 21)
KINDS = ["two columns", "a count beside it", "a count first", "alert without a number", "alert without a number, count first", "in duckdb", "in duckdb, alert without a number", "healthy", "healthy, alert without a number", "nested folder"]
def make(out, kind, seed):
    r = random.Random(seed); out = Path(out); out.mkdir()
    rep, src, val, amt, day = r.choice([("daily_sales", "tickets", "turnover", "price", "day"), ("shop_income", "receipts", "income", "paid", "business_date"), ("fares_by_day", "rides", "fares", "fare", "date"), ("daily_revenue", "orders", "revenue", "amount", "order_date")])
    f = 1.0 if kind.startswith("healthy") else r.choice([.35, .6, .8, .9, 1.15, 1.5, 2])
    ds = [str(D0 - dt.timedelta(days=i)) for i in range(r.choice([9, 14, 20]), -1, -1)]; rows = []; tot = {}; cnt = {}
    for d in ds:
        n = r.randint(80, 140); cnt[d] = n; tot[d] = 0
        for i in range(n): a = round(r.uniform(5, 90), 2); tot[d] += a; rows.append((d, f"{d}-{i}", r.choice(["a", "b", "c"]), a))
    shown = {d: round(tot[d] * (f if d == ds[-1] else 1), 2) for d in ds}
    sub = out / ("tables" if kind == "nested folder" else "."); sub.mkdir(exist_ok=True)
    (sub / f"{src}.csv").write_text(f"{day},id,shop,{amt}\n" + "\n".join(",".join(map(str, x)) for x in rows))
    cols = {"a count beside it": [val, "sold"], "a count first": ["sold", val], "alert without a number, count first": ["sold", val]}.get(kind, [val])
    (sub / f"{rep}.csv").write_text(f"{day},{','.join(cols)}\n" + "\n".join(",".join([d, *(str(shown[d]) if c == val else str(cnt[d]) for c in cols)]) for d in ds))
    if "duckdb" in kind:
        con = duckdb.connect(str(out / "wh.duckdb"))
        for t in (src, rep): con.execute(f"CREATE TABLE {t} AS SELECT * FROM read_csv_auto('{sub}/{t}.csv')"); (sub / f"{t}.csv").unlink()
        con.close()
    (out / "ledger.csv").write_text("day,amount\n" + "\n".join(f"{d},{round(tot[d], 2)}" for d in ds))
    (out / "queries").mkdir(); (out / f"queries/{rep}.sql").write_text(f"SELECT {day}, " + ", ".join(f"ROUND(SUM({amt}), 2) AS {c}" if c == val else f"COUNT(*) AS {c}" for c in cols) + f" FROM {src} GROUP BY 1")
    (out / "runs.csv").write_text("job,day,status,start\n" + "\n".join(f"{j},{d},success,{d}T0{h}:00:00" for d in ds for j, h in ((src, 1), (rep, 3))))
    a = dict(id="A1", day=ds[-1], table=rep, fired_at=f"{ds[-1]}T06:00:00", title=f"{rep} looks unusual", observed=shown[ds[-1]], severity="high")
    if "without a number" in kind: a.pop("observed")
    (out / "alert.json").write_text(json.dumps(a))
    return shown[ds[-1]], f
def one(a):
    code, kind, seed = a
    if score.CODE is None: score.use(code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as d:
        shown, f = make(d + "/in", kind, seed)
        try: read_any(d + "/in", d + "/ev"); p = investigate(d + "/ev")
        except Exception as e: return dict(kind=kind, seed=seed, error=repr(e)[:150])
        return dict(kind=kind, seed=seed, factor=f, verdict=p["verdict"], root=p["root"], band=p["band"], number=(p.get("incident") or {}).get("reported") == shown, why=p.get("why", "")[:120])
if __name__ == "__main__":
    code, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with ProcessPoolExecutor(3) as ex: res = list(ex.map(one, [(code, k, first + i) for k in KINDS for i in range(n)]))
    g = defaultdict(list)
    for r in res: g[r["kind"]].append(r)
    print("kind | cases, closed as fine, right number stated | answers")
    for k, rs in g.items(): print(k, "|", len(rs), sum(r.get("verdict") == "FALSE_ALARM" for r in rs), sum(bool(r.get("number")) for r in rs), "|", dict(Counter((r.get("verdict"), (r.get("root") or "")[:20], r.get("band")) for r in rs).most_common(3)), [r["error"] for r in rs if "error" in r][:1] or "")
