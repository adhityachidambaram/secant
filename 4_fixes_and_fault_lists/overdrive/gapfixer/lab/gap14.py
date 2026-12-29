"""Gap 1 (does the copy behave like the platform?) and gap 4 (which number is it, and may it be added up?)."""
import sys, json, random, tempfile
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import score, world
D = str(world.DAY)
def drop_sql(job):
    def f(folder, con, w): folder["sql"].pop(job)
    return f
def after_run(sql):
    def f(folder, con, w): con.execute(sql)
    return f
def no_edge(folder, con, w): folder["jobs"]["enrich_orders"]["inputs"].remove("stg_orders")
def swap(step, old, new): return {**world.SQL, step: world.SQL[step].replace(old, new)}
DEDUPE = swap("stg_orders", "  AND o.price > 0", "  AND o.price > 0\nQUALIFY ROW_NUMBER() OVER (PARTITION BY o.order_id ORDER BY o.day) = 1")
def twins(con, r, days, a_day, drift=0.0):
    world._raw(con, r, days, a_day); con.execute("INSERT INTO raw_orders SELECT order_id, day, region, channel, product, qty, price * 1.6, discount, tax, status FROM raw_orders WHERE CAST(SUBSTR(order_id, 2) AS INTEGER) % 9 = 0")
world._raw = world.raw
def today_cents(folder, con, w): folder["ledger"][D] = round(folder["ledger"][D] * 100, 2); folder["alert"]["expected"] = folder["ledger"][D]
world.ALL["times100"] = ("daily_net", "ROUND(SUM(c.net), 2) AS net_revenue", "ROUND(SUM(c.net) * 100, 2) AS net_revenue", "Show the smallest unit")
F = "SELECT\n  c.day,\n  ROUND(SUM(c.net), 2) AS net_revenue\nFROM charges c\nGROUP BY c.day"
def final(sel, group=", c.region"): return {**world.SQL, "daily_net": f"SELECT\n  c.day,\n  {sel}\nFROM charges c\nGROUP BY c.day{group}"}
over = lambda e: f"SELECT {e} FROM charges c WHERE c.day = '{{day}}'"
def nocol(folder, con, w): folder["alert"].pop("value_column", None)
EDITS1 = ["cap", "cancelled", "discount_null", "cheap"]; EDITSF = ["tax_sign", "twice", "internal", "freight", "cap"]
QUIET = ("order",)
KINDS = {
 "g1 plain": dict(pick=EDITS1),
 "g1 python step between edit and report": dict(pick=EDITS1, tweak=drop_sql("enrich_orders")),
 "g1 python step, harmless + agreed edits elsewhere": dict(pick=EDITS1, agreed=("margin",), quiet=("order",), tweak=drop_sql("enrich_orders")),
 "g1 rate table overwritten after the run": dict(pick=EDITS1, tweak=after_run("UPDATE o.ref_fx SET rate = rate * 1.12")),
 "g1 late rows arrived after the run": dict(pick=EDITS1, tweak=after_run(f"INSERT INTO o.raw_orders SELECT order_id || 'x', day, region, channel, product, qty, price, discount, tax, status FROM o.raw_orders WHERE day = '{D}' AND CAST(SUBSTR(order_id, 2) AS INTEGER) % 5 = 0")),
 "g1 map lacks an edge that the query shows": dict(pick=EDITS1, tweak=no_edge),
 "g1 ties decide which row is kept": dict(pick=["cancelled", "discount_null"], sqls0=DEDUPE, raw=twins),
 "g4 count stands first, column not named": dict(pick=EDITSF, sqls0=final("COUNT(*) AS orders,\n  ROUND(SUM(c.net), 2) AS net_revenue", "")),
 "g4 average by region": dict(pick=EDITSF, sqls0=final("c.region,\n  AVG(c.net) AS avg_order"), value=over("AVG(c.net)"), amount="avg_order"),
 "g4 average by region, plain name": dict(pick=EDITSF, sqls0=final("c.region,\n  AVG(c.net) AS basket"), value=over("AVG(c.net)"), amount="basket"),
 "g4 p95 by region": dict(pick=EDITSF, sqls0=final("c.region,\n  QUANTILE_CONT(c.net, 0.95) AS p95_net"), value=over("QUANTILE_CONT(c.net, 0.95)"), amount="p95_net"),
 "g4 largest by region": dict(pick=["freight", "twice", "cap"], sqls0=final("c.region,\n  MAX(c.net) AS top_order"), value=over("MAX(c.net)"), amount="top_order"),
 "g4 ratio by region, plain name": dict(pick=EDITSF, sqls0=final("c.region,\n  SUM(c.net) / COUNT(DISTINCT c.channel) AS yield_net"), value=over("SUM(c.net) / COUNT(DISTINCT c.channel)"), amount="yield_net"),
 "g4 ledger in cents every day": dict(pick=EDITSF, ledger_factor=100),
 "g4 ledger in cents, healthy day": dict(pick=[], ledger_factor=100, alert=dict(kind="unusual_level")),
 "g4 ledger in thousands every day": dict(pick=EDITSF, ledger_factor=.001),
 "g4 ledger in cents today only": dict(pick=EDITSF, tweak=today_cents),
 "g4 ledger in cents today only, healthy day": dict(pick=[], tweak=today_cents, alert=dict(kind="unusual_level")),
 "g4 report itself 100 times too high today": dict(pick=["times100"]),
 "g4 basket by region, healthy day": dict(pick=[], sqls0=final("c.region,\n  AVG(c.net) AS basket"), value=over("AVG(c.net)"), amount="basket", alert=dict(kind="unusual_level")),
}
def one(a):
    code, kind, seed = a
    if score.CODE is None: score.use(code)
    k = dict(KINDS[kind]); pick = k.pop("pick"); names = [pick[seed % len(pick)]] if pick else []
    world.raw = k.pop("raw", world._raw); agreed = k.pop("agreed", ()); quiet = k.pop("quiet", ("order",))
    with tempfile.TemporaryDirectory() as d:
        key = world.make(d + "/c", seed, names, agreed, quiet=quiet, **k)
        r = score.judge(d + "/c", key)
        from secant_court.court import investigate
    return dict(kind=kind, seed=seed, gap=round((key["ledger"] - key["observed"]) / key["ledger"], 3), names=key["names"], **r)
if __name__ == "__main__":
    code, first, n, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; only = sys.argv[5] if len(sys.argv) > 5 else ''
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(one, [(code, k, first + i) for k in KINDS if any(x in k for x in only.split('|')) for i in range(n)]))
    json.dump(res, open(out, "w"), indent=0)
    g = defaultdict(list)
    for r in res: g[r["kind"]].append(r)
    print("kind | cases right wrong-name none closed-as-fine | sure&wrong | bands | outcomes")
    sure = lambda r: r["band"] in ("MEDIUM", "HIGH")
    for k, rs in g.items():
        e = [r for r in rs if "error" in r]; rs2 = [r for r in rs if "error" not in r]
        from collections import Counter
        print(k, "|", len(rs), sum(r["exact"] for r in rs2), sum(bool(r["wrong"]) for r in rs2), sum(not r["named"] for r in rs2), sum(r["verdict"] == "FALSE_ALARM" for r in rs2), "|", sum(sure(r) and bool(r["wrong"]) for r in rs2), "|", dict(Counter(r["band"] for r in rs2)), dict(Counter(r["outcome"] for r in rs2 if r["outcome"])), Counter(e_["error"] for e_ in e) if e else "")
