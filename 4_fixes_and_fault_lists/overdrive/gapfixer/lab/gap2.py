"""Gap 2: edits that only do harm together (and), that hide each other (or), that hide each other but for a few rows (leak), beside harmless and agreed edits."""
import sys, json, random, tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import score, world
S = dict(world.SQL)
S["stg_orders"] = S["stg_orders"].replace("LEAST(o.qty, 50) AS qty", "o.qty")
S["stg_orders"] += "\n  AND o.qty <= 50"
S["enriched"] += "\nWHERE s.qty <= 50"
T = {**world.ALL,
"guard_a": ("stg_orders", "\n  AND o.qty <= 50", "", "Drop a guard that the next step has as well"),
"guard_b": ("enriched", "\nWHERE s.qty <= 50", "", "Drop a guard that the step before has as well"),
"hide_a": ("stg_orders", "  AND o.price > 0", "  AND o.price > 0 AND o.channel <> 'partner'", "Clean up staging filters"),
"hide_b": ("charges", "WHERE e.channel <> 'internal'", "WHERE e.channel NOT IN ('internal', 'partner')", "One list of channels"),
"hide_c": ("enriched", "ON p.product = s.product", "ON p.product = s.product AND s.channel <> 'partner'", "Join only what is billed"),
"leak_a": ("stg_orders", "  AND o.price > 0", "  AND o.price > 0 AND NOT (o.region = 'west' OR (o.region = 'east' AND o.price > 95))", "Clean up staging filters"),
"leak_b": ("charges", "WHERE e.channel <> 'internal'", "WHERE e.channel <> 'internal' AND NOT (e.region = 'west' OR (e.region = 'south' AND e.gross > 480))", "One list of regions"),
"fee_up2": ("enriched", "f.fee_pct / 100.0 AS commission", "f.fee_pct / 100.0 * 1.4 AS commission", "New commission table"),
}
KINDS = {"and": ["guard_a", "guard_b"], "or": ["hide_a", "hide_b"], "or3": ["hide_a", "hide_b", "hide_c"], "leak": ["leak_a", "leak_b"], "and+1": ["guard_a", "guard_b", "twice"], "or+1": ["hide_a", "hide_b", "tax_sign"],
         "leak+1": ["leak_a", "leak_b", "tax_sign"], "leak+2": ["leak_a", "leak_b", "tax_sign", "commission"], "control: 1 guard gone + 1 fault": ["tax_sign"]}
def big(rng_seed):
    def f(con): pass
    return f
def check(folder, key):
    """What the truth really is, from replays of our own: the gap left when each guilty change, or all, is taken out."""
    from secant_court.bundle import Bundle
    from secant_court.replay import run_sql, without
    from secant_court.undo import sql_edits
    from secant_court.edits import chain_to
    b = Bundle(folder); und = {}
    for job, ed in sql_edits(b).items():
        for i, c in enumerate(chain_to(b.sql[job], ed)): und[c["id"]] = dict(kind="sql", job=job, current=b.sql[job], before=c["before"], after=c["after"], at=c["at"], order=i)
    day = b.alert["day"]; L = key["ledger"]; f = lambda ids: without(b, [und[i] for i in ids], day)[0]
    g = key["guilty"]
    out = dict(now=round((f([]) - L) / L, 4), all=round((f(g) - L) / L, 5), **{key["names"][i]: round((f([i]) - L) / L, 4) for i in g}); b.close()
    return out
def one(a):
    code, kind, legit, seed = a
    if score.CODE is None: score.use(code)
    names = KINDS[kind]; rng = random.Random(seed)
    taken = [T[n][:2] for n in names]
    ok = [n for n in ("uplift", "freight_up", "fee_up2", "service", "margin") if T[n][:2] not in taken]
    if "commission" in names: ok.remove("fee_up2")
    agreed = rng.sample(ok, min(legit, len(ok)))
    if kind.startswith("control"): agreed = [*agreed, "guard_a"]
    old = world.raw
    def raw(con, r, days, a_day, drift=0.0):
        old(con, r, days, a_day); con.execute("UPDATE raw_orders SET qty = 60 + CAST(SUBSTR(order_id, 2) AS INTEGER) % 40 WHERE CAST(SUBSTR(order_id, 2) AS INTEGER) % 23 = 0")
    world.raw = raw
    try:
        with tempfile.TemporaryDirectory() as d:
            key = world.make(d + "/c", seed, names, agreed, table=T, sqls0=S)
            r = score.judge(d + "/c", key)
            r["alone"] = check(d + "/c", key)
    finally: world.raw = old
    return dict(kind=kind, legit=legit, seed=seed, gap=round((key["ledger"] - key["observed"]) / key["ledger"], 3), names=key["names"], **r)
if __name__ == "__main__":
    code, first, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    legs = [int(x) for x in (sys.argv[5] if len(sys.argv) > 5 else "0,2,5").split(",")]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(one, [(code, k, l, first + i) for k in KINDS for l in legs for i in range(n)]))
    json.dump(res, open(out, "w"), indent=0)
    g = defaultdict(list)
    for r in res: g[r["kind"], r["legit"]].append(r)
    print("kind, agreed edits | cases exact partial anywrong none | sure&wrong sure&incomplete, 'restored' but incomplete | bands")
    sure = lambda r: r["band"] in ("MEDIUM", "HIGH")
    for k, rs in g.items():
        e = [r for r in rs if "error" in r]; rs2 = [r for r in rs if "error" not in r]
        print(*k, "|", len(rs), sum(r["exact"] for r in rs2), sum(bool(r["named"]) and not r["wrong"] and not r["exact"] for r in rs2), sum(bool(r["wrong"]) for r in rs2), sum(not r["named"] for r in rs2), "|", sum(sure(r) and bool(r["wrong"]) for r in rs2),
              sum(sure(r) and not r["wrong"] and not r["exact"] for r in rs2), sum(r["status"] == "restored" and not r["exact"] for r in rs2), "|", {b: sum(r["band"] == b for r in rs2) for b in ("HIGH", "MEDIUM", "LOW")}, round(sum(r["seconds"] for r in rs2) / max(1, len(rs2)), 2), e[0]["error"] if e else "")
