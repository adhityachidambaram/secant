"""A made-up company warehouse with recorded query edits, some guilty, some agreed with finance, some without effect. The truth is known because the
ledger is worked out from the queries without the guilty edits. Written as an evidence folder, the form that Secant's engine reads."""
import json, random, shutil
from datetime import date, timedelta
from pathlib import Path
import duckdb

DAY = date(2026, 12, 21)
STEPS = ["stg_orders", "enriched", "charges", "daily_net"]
JOB = {"stg_orders": "stage_orders", "enriched": "enrich_orders", "charges": "charge_orders", "daily_net": "sum_daily"}
SQL = {
"stg_orders": """SELECT
  o.order_id,
  o.day,
  o.region,
  o.channel,
  o.product,
  LEAST(o.qty, 50) AS qty,
  o.price,
  COALESCE(o.discount, 0) AS discount,
  COALESCE(o.tax, 0) AS tax
FROM raw_orders o
WHERE o.status <> 'cancelled'
  AND o.status <> 'test'
  AND o.price > 0""",
"enriched": """SELECT
  s.order_id,
  s.day,
  s.region,
  s.channel,
  s.qty * s.price AS gross,
  s.discount AS discount,
  s.tax AS tax,
  s.qty * p.weight * 0.40 AS freight,
  s.qty * s.price * f.fee_pct / 100.0 AS commission
FROM stg_orders s
JOIN ref_product p ON p.product = s.product
JOIN ref_fee f ON f.channel = s.channel""",
"charges": """SELECT
  e.order_id,
  e.day,
  e.region,
  e.channel,
  (e.gross
    - e.discount
    - e.tax
    + e.freight
    - e.commission
  ) * x.rate AS net
FROM enriched e
JOIN ref_fx x ON x.region = e.region
WHERE e.channel <> 'internal'""",
"daily_net": """SELECT
  c.day,
  ROUND(SUM(c.net), 2) AS net_revenue
FROM charges c
GROUP BY c.day""",
}
# name: (step, old, new, what the commit message says)
FAULTS = {
"discount_null": ("stg_orders", "COALESCE(o.discount, 0) AS discount", "o.discount AS discount", "Tidy the discount column"),
"cancelled": ("stg_orders", "WHERE o.status <> 'cancelled'", "WHERE o.status <> 'canceled'", "Use the new spelling of the order state"),
"test": ("stg_orders", "  AND o.status <> 'test'", "  AND o.status <> 'testing'", "Follow the new name of trial orders"),
"cap": ("stg_orders", "LEAST(o.qty, 50) AS qty", "LEAST(o.qty, 9) AS qty", "Tighten the quantity guard"),
"cheap": ("stg_orders", "  AND o.price > 0", "  AND o.price > 12", "Leave out odd prices"),
"tax_null": ("stg_orders", "COALESCE(o.tax, 0) AS tax", "COALESCE(o.tax, 9) AS tax", "Give the tax column a default"),
"freight": ("enriched", "s.qty * p.weight * 0.40 AS freight", "s.qty * p.weight * 0.04 AS freight", "Move the freight factor"),
"commission": ("enriched", "s.qty * s.price * f.fee_pct / 100.0 AS commission", "s.qty * s.price * f.fee_pct / 1000.0 AS commission", "Read the fee in the new unit"),
"twice": ("charges", "    - e.discount", "    - 2 * e.discount", "Count the partner share of the discount"),
"tax_sign": ("charges", "    - e.tax", "    - 0 * e.tax", "Show the amount as the shop sees it"),
"internal": ("charges", "WHERE e.channel <> 'internal'", "WHERE e.channel <> 'intern'", "Rename the internal channel"),
"fx": ("charges", "  ) * x.rate AS net", "  ) * ROUND(x.rate, 0) AS net", "Round the rate for the page"),
}
AGREED = {
"uplift": ("enriched", "s.qty * s.price AS gross", "s.qty * s.price * 1.035 AS gross", "New price list"),
"freight_up": ("enriched", "s.qty * p.weight * 0.40 AS freight", "s.qty * p.weight * 0.62 AS freight", "New freight contract"),
"fee_up": ("enriched", "s.qty * s.price * f.fee_pct / 100.0 AS commission", "s.qty * s.price * f.fee_pct / 100.0 * 1.4 AS commission", "New commission table"),
"service": ("charges", "    + e.freight", "    + e.freight + 2.0", "Service charge per order"),
"margin": ("daily_net", "  ROUND(SUM(c.net), 2) AS net_revenue", "  ROUND(SUM(c.net) * 0.975, 2) AS net_revenue", "Hold back the reserve"),
}
QUIET = {
"note": ("daily_net", "SELECT\n  c.day,", "-- One row per day\nSELECT\n  c.day,", "Explain the daily table"),
"order": ("charges", "  e.order_id,\n  e.day,", "  e.order_id, e.day,", "Format the charges query"),
}
ALL = {**FAULTS, **AGREED, **QUIET}


def raw(con, rng, days, a_day, drift=0.0):
    con.execute("CREATE TABLE raw_orders (order_id VARCHAR, day DATE, region VARCHAR, channel VARCHAR, product VARCHAR, qty INTEGER, price DOUBLE, discount DOUBLE, tax DOUBLE, status VARCHAR)")
    con.execute("CREATE TABLE ref_product (product VARCHAR, weight DOUBLE)")
    con.execute("CREATE TABLE ref_fee (channel VARCHAR, fee_pct DOUBLE)")
    con.execute("CREATE TABLE ref_fx (region VARCHAR, rate DOUBLE)")
    products = [f"p{i:02d}" for i in range(12)]
    con.executemany("INSERT INTO ref_product VALUES (?, ?)", [(p, round(rng.uniform(1, 9), 2)) for p in products])
    con.executemany("INSERT INTO ref_fee VALUES (?, ?)", [("web", 6.5), ("shop", 9.0), ("partner", 14.0), ("internal", 0.0)])
    con.executemany("INSERT INTO ref_fx VALUES (?, ?)", [("north", 1.0), ("south", round(rng.uniform(.72, .9), 3)), ("east", round(rng.uniform(1.1, 1.35), 3)), ("west", round(rng.uniform(1.6, 1.9), 3))])
    rows, n = [], 0
    for d in days:
        for _ in range(int(a_day * rng.uniform(.93, 1.07))):
            n += 1
            price = round(rng.lognormvariate(3.3, .6), 2)
            qty = rng.choice([1, 1, 2, 2, 3, 4, 6, 8, 12, 20])
            rows.append((f"o{n:07d}", str(d), rng.choices(["north", "south", "east", "west"], [4, 3, 2, 1])[0], rng.choices(["web", "shop", "partner", "internal"], [6, 3, 2, .7])[0],
                         rng.choice(products), qty, price, None if rng.random() < .1 else round(price * qty * rng.choice([0, .05, .1, .2]), 2),
                         None if rng.random() < .12 else round(price * qty * .08, 2), rng.choices(["paid", "cancelled", "test"], [90, 7, 3])[0]))
    con.execute("BEGIN")
    con.execute("INSERT INTO raw_orders SELECT * FROM (VALUES " + ",".join("(" + ",".join("NULL" if v is None else repr(v) for v in r) + ")" for r in rows) + ")")
    con.execute("COMMIT")


def edit(sqls, name, table=ALL):
    step, old, new, _ = table[name]
    if old not in sqls[step]:
        raise ValueError(f"{name}: text not there")
    return {**sqls, step: sqls[step].replace(old, new, 1)}


NET = "SELECT net_revenue FROM daily_net WHERE day='{day}'"


def build(con, sqls, day, store=False, steps=STEPS, value=NET):
    for step in steps:
        con.execute(f"CREATE OR REPLACE TEMP TABLE {step} AS {sqls[step]}")
        if store:
            con.execute(f"CREATE TABLE IF NOT EXISTS keep_{step} AS SELECT * FROM {step} LIMIT 0")
            con.execute(f"INSERT INTO keep_{step} SELECT * FROM {step} WHERE day = '{day}'")
    r = con.execute(value.format(day=day)).fetchone()
    return float(r[0]) if r else None


def make(out, seed, guilty=(), agreed=(), quiet=("note", "order"), noise=0.0, a_day=120, history=9, more=None, table=ALL, sqls0=None, tweak=None, value=NET, ledger_factor=1.0, amount='net_revenue', alert=None, ordered=None):
    """Write one case. noise: how far the ledger is off by chance, as a share. tweak(folder dict) may change the records before they are written."""
    rng, out = random.Random(seed), Path(out)
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    days = [DAY - timedelta(days=i) for i in range(history, -1, -1)]
    con = duckdb.connect()
    raw(con, rng, days, a_day)
    base = dict(sqls0 or SQL)
    order = [*guilty, *agreed, *quiet]; rng.shuffle(order); order = ordered or order
    now, changes = base, []
    for i, name in enumerate(order):
        after = edit(now, name, table)
        step = table[name][0]
        at = f"{DAY - timedelta(days=1)}T{9 + i // 4:02d}:{(i % 4) * 14 + 3:02d}:00"
        changes.append(dict(id=f"c{seed % 1000:03d}{i:02d}", at=at, kind="sql", target=JOB[step], summary=table[name][3], before=now[step], after=after[step], file=f"sql/{step}.sql", _name=name))
        now = after
    good = base
    for name in order:
        if name not in guilty:
            good = edit(good, name, table) if table[name][1] in good[table[name][0]] else good
    ledger = {}
    for d in days:
        today = d == DAY
        observed = build(con, now if today else base, d, store=True, value=value)
    for d in days:
        true = build(con, good if d == DAY else base, d, value=value) * ledger_factor
        ledger[str(d)] = round(true * (1 + (rng.gauss(0, noise) if noise else 0)), 2)
    f = out / "snapshot.duckdb"
    con.execute(f"ATTACH '{f}' AS o")
    for t in ("raw_orders", "ref_product", "ref_fee", "ref_fx"):
        con.execute(f"CREATE TABLE o.{t} AS SELECT * FROM {t}")
    metrics = {}
    for t in ("raw_orders", *STEPS):
        src = t if t == "raw_orders" else f"keep_{t}"
        if t != "raw_orders":
            con.execute(f"CREATE TABLE o.{t} AS SELECT * FROM {src}")
        col = dict(raw_orders="price", stg_orders="price", enriched="gross", charges="net", daily_net=amount)[t]
        cols = [r[0] for r in con.execute(f"DESCRIBE {src}").fetchall()]
        metrics[t] = {str(d): dict(rows=n, mean=round(m, 4), columns=cols, dup_share=0.0) for d, n, m in con.execute(f"SELECT day, COUNT(*), AVG({col}) FROM {src} GROUP BY 1 ORDER BY 1").fetchall()}
    for t, c in (("ref_product", "weight"), ("ref_fee", "fee_pct"), ("ref_fx", "rate")):
        n, m = con.execute(f"SELECT COUNT(*), AVG({c}) FROM {t}").fetchone()
        metrics[t] = {str(d): dict(rows=n, mean=round(m, 4)) for d in days}
    jobs = {"load_orders": dict(inputs=[], outputs=["raw_orders"]), "load_refs": dict(inputs=[], outputs=["ref_product", "ref_fee", "ref_fx"]),
            "stage_orders": dict(inputs=["raw_orders"], outputs=["stg_orders"]), "enrich_orders": dict(inputs=["stg_orders", "ref_product", "ref_fee"], outputs=["enriched"]),
            "charge_orders": dict(inputs=["enriched", "ref_fx"], outputs=["charges"]), "sum_daily": dict(inputs=["charges"], outputs=["daily_net"]),
            "report_net": dict(inputs=["daily_net"], outputs=["dashboard:net"])}
    runs = [dict(job=j, day=str(d), status="SUCCESS", start=f"{d}T02:{i * 7:02d}:00", error="") for d in days for i, j in enumerate(jobs)]
    folder = dict(alert=dict(id=f"ALR-{seed}", fired_at=f"{DAY}T05:10:00", node="report_net", metric="dashboard:net", day=str(DAY), observed=observed, expected=ledger[str(DAY)], kind="value_mismatch") | (alert or {}),
                  jobs=jobs, runs=runs, metrics=metrics, ledger=ledger, sql={JOB[s]: now[s] for s in STEPS}, changes=changes, past_incidents=[], logs=[dict(ts=f"{DAY}T02:{i * 7 + 5:02d}:00", level="INFO", node=j, msg=f"{j} done") for i, j in enumerate(jobs)])
    if tweak:
        tweak(folder, con, dict(now=now, base=base, good=good, days=days, rng=rng, table=table))
    key = dict(guilty=[c["id"] for c in folder["changes"] if c.get("_name") in guilty], names={c["id"]: c.get("_name") for c in folder["changes"]}, observed=observed, ledger=ledger[str(DAY)])
    for c in folder["changes"]:
        c.pop("_name", None)
    con.execute("DETACH o"); con.close()
    logs = folder.pop("logs")
    (out / "logs.jsonl").write_text("".join(json.dumps(x) + "\n" for x in logs))
    for name, value in folder.items():
        (out / f"{name}.json").write_text(json.dumps(value, indent=1, default=str))
    return key
