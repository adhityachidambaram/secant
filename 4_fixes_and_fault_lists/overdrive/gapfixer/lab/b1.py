"""B1: guilty edits side by side, stacked on the same words, or beside an agreed or harmless one. python b1.py <code> <first seed> <n> """
import sys, json, random, tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import score, world
S = world.SQL
def rate(a, b): return ("enriched", f"s.qty * s.price{a} AS gross", f"s.qty * s.price{b} AS gross", f"Set the factor to {b[3:] or 'none'}")
def add(step, at, line, msg): return (step, at, at + "\n" + line, msg)
def rnd(r): return r.choice([.6, .7, .8, .85, 1.2, 1.3, 1.5])
def table(kind, r):
    F = "FROM raw_orders o\nWHERE o.status <> 'cancelled'"
    flt = [("region", "west"), ("channel", "partner"), ("region", "east"), ("product", "p03"), ("channel", "shop"), ("product", "p07"), ("region", "south")]; r.shuffle(flt)
    f = lambda i: add("stg_orders", F, f"  AND o.{flt[i][0]} <> '{flt[i][1]}'", f"Leave out {flt[i][1]}")
    x = [rnd(r) for _ in range(3)]
    if kind == "2 lines at one spot": return {"g0": f(0), "g1": f(1)}, ["g0", "g1"], []
    if kind == "3 lines at one spot": return {"g0": f(0), "g1": f(1), "g2": f(2)}, ["g0", "g1", "g2"], []
    if kind == "2 factors in one line": return {"g0": rate("", f" * {x[0]}"), "g1": rate(f" * {x[0]}", f" * {x[0]} * 0.9")}, ["g0", "g1"], []
    if kind == "1 value rewritten twice": return {"g0": rate("", f" * {x[0]}"), "g1": rate(f" * {x[0]}", f" * {round(x[0] * .7, 3)}")}, ["g0", "g1"], []
    if kind == "1 line + agreed line there": return {"g0": f(0), "a1": f(1)}, ["g0"], ["a1"]
    if kind == "agreed line, then guilty there": return {"a0": f(0), "g1": f(1)}, ["g1"], ["a0"]
    if kind == "1 line + harmless line there": return {"g0": f(0), "q1": add("stg_orders", F, "  AND o.order_id <> 'none'", "Skip the placeholder order")}, ["g0"], ["q1"]
    if kind == "2 rewritten + fault elsewhere": return {"g0": rate("", f" * {x[0]}"), "g1": rate(f" * {x[0]}", f" * {round(x[0] * .7, 3)}"), "tax_sign": world.FAULTS["tax_sign"]}, ["g0", "g1", "tax_sign"], []
KINDS = ["2 lines at one spot", "3 lines at one spot", "2 factors in one line", "1 value rewritten twice", "1 line + agreed line there", "agreed line, then guilty there", "1 line + harmless line there", "2 rewritten + fault elsewhere"]
class Keep(random.Random):
    def shuffle(self, x): pass
def one(a):
    code, kind, seed = a
    if score.CODE is None: score.use(code)
    t, guilty, ok = table(kind, random.Random(seed))
    # the ledger: guilty edits out. Worked out on a clean query with only the agreed ones, in their order
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, guilty, ok, quiet=(), table=t, ordered=list(t))
        r = score.judge(d + "/c", key)
        from secant_court.court import investigate
        from secant_court.remedy import recommend
        try: rec = recommend(d + "/c", investigate(d + "/c")); v = rec.get("validation"); r["fix_ok"] = bool(isinstance(v, dict) and v.get("passes"))
        except Exception as e: r["fix_ok"] = repr(e)
    return dict(kind=kind, seed=seed, names=key["names"], **r)
def show(res, by="kind"):
    g = defaultdict(list)
    for r in res: g[r[by]].append(r)
    sure = lambda r: r.get("band") in ("MEDIUM", "HIGH")
    print("kind | cases right part innocent-named | sure and not right | fix passes on the copy | bands")
    for k, rs in g.items():
        e = [r["error"] for r in rs if "error" in r]; q = [r for r in rs if "error" not in r]
        print(k, "|", len(rs), sum(r["exact"] for r in q), sum(bool(r["named"]) and not r["wrong"] and not r["exact"] for r in q), sum(bool(r["wrong"]) for r in q), "|", sum(sure(r) and not r["exact"] for r in q), "|", sum(r.get("fix_ok") is True for r in q), "|", {b: sum(r["band"] == b for r in q) for b in ("HIGH", "MEDIUM", "LOW")}, e[:1] or "")
if __name__ == "__main__":
    code, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(one, [(code, k, first + i) for k in KINDS for i in range(n)]))
    if len(sys.argv) > 4: json.dump(res, open(sys.argv[4], "w"), indent=0)
    show(res)
