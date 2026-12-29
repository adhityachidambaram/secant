"""Several faults of different kinds on one night: faulty edits, and damage in the tables that were loaded. Scored by F1 on names.
python mix.py <code> <first> <n> <out> [counts] [agreed] [noise]"""
import sys, json, random, tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import score, world
D = str(world.DAY)
h = lambda k, m: f"CAST(SUBSTR(order_id, 2) AS INTEGER) % {m} < {k}"
DATA = {  # what happened to a loaded table that night, and who answers for it
 "dup": ([f"INSERT INTO {{s}}raw_orders SELECT * FROM {{s}}raw_orders WHERE day = '{D}' AND {h(1, 4)}"], {"job:load_orders", "table:raw_orders"}),
 "lost": ([f"DELETE FROM {{s}}raw_orders WHERE day = '{D}' AND region = 'south'"], {"job:load_orders", "table:raw_orders"}),
 "cents": ([f"UPDATE {{s}}raw_orders SET price = price * 100 WHERE day = '{D}' AND region = 'west'"], {"job:load_orders", "table:raw_orders"}),
 "fees_gone": (["UPDATE {s}ref_fee SET fee_pct = 0"], {"job:load_refs", "table:ref_fee"}),
 "fx_wrong": (["UPDATE {s}ref_fx SET rate = 1.0"], {"job:load_refs", "table:ref_fx"}),
}
def damage(names):
    def f(folder, con, w):
        for n in names:
            for q in DATA[n][0]:
                for s in ("", "o."): con.execute(q.format(s=s))
        shown = world.build(con, w["now"], D) or 0.0
        for t in world.STEPS:
            con.execute(f"DELETE FROM o.{t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'"); con.execute(f"INSERT INTO o.{t} SELECT * FROM {t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'")
        for t in ("raw_orders", *world.STEPS):
            col = dict(raw_orders="price", stg_orders="price", enriched="gross", charges="net", daily_net="net_revenue")[t]
            c, m = con.execute(f"SELECT COUNT(*), AVG({col}) FROM o.{t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'").fetchone(); folder["metrics"][t][D] |= dict(rows=c, mean=round(m or 0, 4))
            if t == "raw_orders": folder["metrics"][t][D]["dup_share"] = round(1 - con.execute(f"SELECT COUNT(DISTINCT order_id) FROM o.{t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'").fetchone()[0] / max(c, 1), 4)
        for t, col in (("ref_fee", "fee_pct"), ("ref_fx", "rate")): folder["metrics"][t][D]["mean"] = round(con.execute(f"SELECT AVG({col}) FROM {t}").fetchone()[0], 4)
        folder["alert"]["observed"] = round(shown, 2)
    return f
def one(a):
    code, k, leg, noise, seed = a
    if score.CODE is None: score.use(code)
    rng = random.Random(seed * 919 + k * 7 + leg); nd = min(1 if k < 5 else 2, k - 1) if seed % 3 else 0; data = rng.sample(sorted(DATA), nd); edits = rng.sample(sorted(world.FAULTS), k - nd)
    taken = {world.FAULTS[n][:2] for n in edits}; ok = [n for n in sorted(world.AGREED) if world.AGREED[n][:2] not in taken]
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, edits, rng.sample(ok, min(leg, len(ok))), noise=noise, tweak=damage(data) if data else None)
        from secant_court.court import investigate
        try: p = investigate(d + "/c")
        except Exception as e: return dict(k=k, leg=leg, seed=seed, error=f"{type(e).__name__} {e}"[:160], f1=0, wrong=0, band=None, data=data)
    named = {s for s in (p["root"], *p["others_confirmed"], *(p.get("causes") or [])) if s}; want = [{f"change:{g}"} for g in key["guilty"]] + list({tuple(sorted(DATA[n][1])): DATA[n][1] for n in data}.values())
    found = sum(bool(w & named) for w in want); extra = len([n for n in named if not any(n in w for w in want)])
    return dict(k=k, leg=leg, noise=noise, seed=seed, data=data, edits=edits, found=found, want=len(want), wrong=extra, f1=round(2 * found / (found + extra + len(want)), 3) if found else 0.0, band=p["band"], status=(p["repair"] or {}).get("status"), seconds=p["seconds"], named=sorted(key["names"].get(n[7:], n) for n in named), truth=edits + data)
if __name__ == "__main__":
    code, first, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; ks, legs, ns = ([type_(x) for x in (sys.argv[i] if len(sys.argv) > i else dflt).split(",")] for i, dflt, type_ in ((5, "2,3,5,7,10", int), (6, "0,2", int), (7, "0", float)))
    with ProcessPoolExecutor(2) as ex: rows = list(ex.map(one, [(code, k, l, z, first + i) for z in ns for k in ks for l in legs for i in range(n)]))
    json.dump(rows, open(out, "w"), indent=0)
    for k in ks:
        for dd in (0, 1):
            g = [r for r in rows if r["k"] == k and bool(r["data"]) == bool(dd)]
            if g: print(f"{k} faults {'with table damage' if dd else 'edits only'} | {len(g)} F1 {sum(r['f1'] for r in g) / len(g):.2f} all and nothing else {sum(r['f1'] == 1 for r in g)} wrong names {sum(r['wrong'] for r in g)} sure&wrong {sum(r['wrong'] > 0 and r['band'] != 'LOW' for r in g)} {dict(Counter(r['band'] for r in g))} errors {[r['error'] for r in g if 'error' in r][:1]} slowest {max(r.get('seconds', 0) for r in g)}")
