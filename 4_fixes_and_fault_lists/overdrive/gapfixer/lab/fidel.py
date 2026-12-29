"""Counterfactual fidelity. Lost rows (nothing on the copy can bring them back) and copies that no longer hold what the night's run read.
python fidel.py <code> <first seed> <n> <out> [filter]"""
import sys, json, random, tempfile
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import score, world
D = str(world.DAY); EDITS = ["cap", "cancelled", "discount_null", "cheap", "tax_sign", "freight"]
def lose(where, status="SUCCESS", told=False):
    """The load lost rows of the night; every later step ran on what was left."""
    def f(folder, con, w):
        con.execute(f"DELETE FROM raw_orders WHERE day = '{D}' AND {where}"); con.execute(f"DELETE FROM o.raw_orders WHERE day = '{D}' AND {where}")
        shown = world.build(con, w["now"], D) or 0.0
        for t in world.STEPS:
            con.execute(f"DELETE FROM o.{t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'"); con.execute(f"INSERT INTO o.{t} SELECT * FROM {t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'")
        for t in ("raw_orders", *world.STEPS):
            col = dict(raw_orders="price", stg_orders="price", enriched="gross", charges="net", daily_net="net_revenue")[t]
            n, m = con.execute(f"SELECT COUNT(*), AVG({col}) FROM o.{t} WHERE CAST(day AS VARCHAR)[:10] = '{D}'").fetchone(); folder["metrics"][t][D] |= dict(rows=n, mean=round(m or 0, 4))
        folder["alert"]["observed"] = round(shown, 2)
        for x in folder["runs"]:
            if x["job"] == "load_orders" and x["day"] == D: x["status"] = status
        if told: folder["logs"].append(dict(ts=f"{D}T02:00:30", level="WARN", node="load_orders", msg="connection reset by peer, wrote what had arrived"))
    return f
def after(sql):
    return lambda folder, con, w: [con.execute(s) for s in (sql if isinstance(sql, list) else [sql])]
hashed = lambda k, m: f"CAST(SUBSTR(order_id, 2) AS INTEGER) % {m} < {k}"
INS = f"INSERT INTO o.raw_orders SELECT order_id || 'x', day, region, channel, product, qty, price, discount, tax, status FROM o.raw_orders WHERE day = '{D}' AND " + hashed(1, 5)
KINDS = {
 "lost: a third of the rows": dict(pick=None, tweak=lose(hashed(1, 3))), "lost: a third, load PARTIAL": dict(pick=None, tweak=lose(hashed(1, 3), "PARTIAL", True)), "lost: one region": dict(pick=None, tweak=lose("region = 'south'")),
 "lost: nearly all, load FAILED": dict(pick=None, tweak=lose(hashed(9, 10), "FAILED", True)),
 "lost rows and a faulty edit": dict(pick=EDITS, tweak=lose(hashed(1, 3), "PARTIAL", True), also="load_orders"),
 "moved: rates overwritten": dict(pick=EDITS, tweak=after("UPDATE o.ref_fx SET rate = rate * 1.12")),
 "moved: late rows": dict(pick=EDITS, tweak=after(INS)),
 "moved: rows deleted since": dict(pick=EDITS, tweak=after(f"DELETE FROM o.raw_orders WHERE day = '{D}' AND " + hashed(1, 6))),
 "moved: prices corrected since": dict(pick=EDITS, tweak=after(f"UPDATE o.raw_orders SET price = ROUND(price * 1.25, 2) WHERE day = '{D}' AND " + hashed(1, 4))),
 "moved: middle table rebuilt since": dict(pick=EDITS, tweak=after([f"DELETE FROM o.stg_orders WHERE {hashed(1, 5)} AND CAST(day AS VARCHAR)[:10] = '{D}'", f"UPDATE o.enriched SET gross = gross * 0.9 WHERE CAST(day AS VARCHAR)[:10] = '{D}'"])),
 "moved: table emptied since": dict(pick=EDITS, tweak=after("DELETE FROM o.ref_fee")),
 "moved: rates, two edits": dict(pick=EDITS, k=2, tweak=after("UPDATE o.ref_fx SET rate = rate * 1.12")),
 "moved: rates, beside an agreed edit": dict(pick=EDITS, agreed=("margin",), tweak=after("UPDATE o.ref_fx SET rate = rate * 1.12")),
}
def one(a):
    code, kind, seed = a
    if score.CODE is None: score.use(code)
    k = dict(KINDS[kind]); rng = random.Random(seed * 77 + len(kind)); names = rng.sample(k["pick"], k.get("k", 1)) if k["pick"] else []
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, names, k.get("agreed", ()), quiet=("order", "note"), tweak=k["tweak"])
        from secant_court.court import investigate
        try: p = investigate(d + "/c")
        except Exception as e: return dict(kind=kind, seed=seed, error=f"{type(e).__name__} {e}"[:150])
    r = p.get("repair") or {}; root = p.get("root") or ""; named = {s for s in (root, *p["others_confirmed"]) if s}; want = {f"change:{g}" for g in key["guilty"]}
    lost = kind.startswith("lost"); ok = root in ("job:load_orders", "table:raw_orders") if lost and not want else (named >= want or root in want or root == "job:load_orders") if lost else named == want
    wrong = [n for n in named if n not in want and not (lost and n in ("job:load_orders", "table:raw_orders"))]
    return dict(kind=kind, seed=seed, ok=ok, wrong=wrong, band=p["band"], outcome=p.get("outcome"), status=r.get("status"), basis=r.get("basis"), exact=r.get("exact"), root=root, value=r.get("value"), closed=p["closure"]["passed"], verdict=p["verdict"],
                verification=[v["what"] for v in p.get("verification", [])][:2], cleared=[w for w in want if p["suspects"].get(w, {}).get("verdict") == "CLEARED"])
if __name__ == "__main__":
    code, first, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; only = sys.argv[5] if len(sys.argv) > 5 else ""
    with ProcessPoolExecutor(2) as ex: rows = list(ex.map(one, [(code, k, first + i) for k in KINDS if only in k for i in range(n)]))
    json.dump(rows, open(out, "w"), indent=0)
    for k in KINDS:
        g = [r for r in rows if r["kind"] == k]
        if g: print(k, "|", len(g), "right", sum(r.get("ok", False) for r in g), "wrong named", sum(bool(r.get("wrong")) for r in g), "sure&wrong", sum(bool(r.get("wrong")) and r["band"] != "LOW" for r in g), "guilty cleared", sum(bool(r.get("cleared")) for r in g), "|", dict(Counter(str(r.get("band")) for r in g)), dict(Counter(f"{r.get('outcome')}/{r.get('status')}/{r.get('basis')}" for r in g)), [r["error"] for r in g if "error" in r][:1])
