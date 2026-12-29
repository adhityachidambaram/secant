"""Ledgers as people keep them. Held-back maker for A5 and S7: other names, days, totals and splits than in the tests."""
import sys, json, random, tempfile, datetime as dt
from pathlib import Path
KINDS = ["by region", "by shop and channel", "with a total row", "two agree", "two disagree today", "two disagree, alert states one", "another ledger beside it", "currencies", "provisional and final"]
def make(o, kind, seed, bad):
    r = random.Random(seed * 101 + KINDS.index(kind)); o.mkdir(); D = dt.date(2026, 11, 3) + dt.timedelta(days=seed % 9); days = [str(D - dt.timedelta(days=i)) for i in range(r.randint(8, 16), -1, -1)]; T = days[-1]
    rows, right = [], {}
    for d in days:
        a = [round(r.uniform(5, 300), 2) for _ in range(r.randint(50, 70))]; right[d] = round(sum(a), 2); rows += [f"{d},{d}-{i},{x}" for i, x in enumerate(a)]
    f = r.choice([.7, .85, 1.2, 1.5]) if bad else 1.0; shown = {d: round(v * (f if d == T else 1), 2) for d, v in right.items()}
    (o / "payments.csv").write_text("paid_on,payment_id,amount\n" + "\n".join(rows)); (o / "daily_income.csv").write_text("day,income\n" + "\n".join(f"{d},{v}" for d, v in shown.items()))
    (o / "daily_income.sql").write_text("SELECT paid_on AS day, ROUND(SUM(amount), 2) AS income FROM payments GROUP BY 1")
    (o / "runs.csv").write_text("job,day,status,start\n" + "\n".join(f"{j},{d},success,{d}T0{h}:30:00" for d in days for j, h in (("payments", 1), ("daily_income", 4))))
    al = dict(id=f"I{seed}", day=T, table="daily_income", fired_at=f"{T}T07:00:00", title="daily_income looks unusual", observed=shown[T])
    split = lambda v, n: (lambda w: [round(v * x / sum(w), 2) for x in w])([r.uniform(.2, 1) for _ in range(n)])
    def L(name, head, lines): (o / name).write_text("\n".join([head, *lines]))
    plain = lambda ch=1.0, all_=1.0: [f"{d},{round(v * all_ * (ch if d == T else 1), 2)}" for d, v in right.items()]
    other = r.choice([.8, 1.3]); want = right[T]
    if kind == "by region": L("general_ledger.csv", "date,region,amount", [f"{d},{n},{x}" for d, v in right.items() for n, x in zip(("North", "South", "East", "West"), split(v, 4))])
    if kind == "by shop and channel": L("ledger.csv", "day,shop,channel,total", [f"{d},{s},{c},{x}" for d, v in right.items() for (s, c), x in zip([(s, c) for s in ("s1", "s2") for c in ("web", "till")], split(v, 4))])
    if kind == "with a total row": L("ledger.csv", "day,country,amount", [y for d, v in right.items() for y in (*(f"{d},{n},{x}" for n, x in zip(("DE", "FR"), split(v, 2))), f"{d},Total,{v}")])
    if kind == "two agree": L("ledger.csv", "day,amount", plain()); L("settlement.csv", "day,amount", plain())
    if kind == "two disagree today": L("ledger.csv", "day,amount", plain()); L(r.choice(["ledger_v0.csv", "a_ledger.csv"]), "day,amount", plain(other)); want = None
    if kind == "two disagree, alert states one": L("ledger.csv", "day,amount", plain()); L(r.choice(["ledger_v0.csv", "a_ledger.csv"]), "day,amount", plain(other)); al["expected"] = right[T]
    if kind == "another ledger beside it": L("ledger.csv", "day,amount", plain()); L(r.choice(["vat_ledger.csv", "a_refund_ledger.csv"]), "day,amount", plain(1, r.uniform(.05, .3)))
    if kind == "currencies": L("ledger.csv", "day,currency,amount", [f"{d},{c},{x}" for d, v in right.items() for c, x in zip(("EUR", "USD", "INR"), split(v, 3))]); want = None
    if kind == "provisional and final": L("ledger.csv", "day,amount,status", [y for d, v in right.items() for y in r.sample([f"{d},{v},final", f"{d},{round(v * other, 2)},provisional"], 2)])
    (o / "alert.json").write_text(json.dumps(al)); return T, want
if __name__ == "__main__":
    code, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path.insert(0, code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    print("kind | bad days: right reference, closed as fine | healthy: right reference, blamed at any level, closed as fine")
    for k in KINDS:
        c = dict(b=[0, 0], h=[0, 0, 0])
        for s in range(first, first + n):
            for bad in (1, 0):
                with tempfile.TemporaryDirectory() as d:
                    T, want = make(Path(d) / "i", k, s, bad); read_any(Path(d) / "i", Path(d) / "o"); got = json.loads((Path(d) / "o/ledger.json").read_text()).get(T); p = investigate(Path(d) / "o")
                ok = got is None if want is None else got is not None and abs(got - want) < .05; fine = p["verdict"] in ("FALSE_ALARM", "NO_INCIDENT")
                if bad: c["b"][0] += ok; c["b"][1] += fine
                else: c["h"][0] += ok; c["h"][1] += bool(p["root"]); c["h"][2] += fine
        print(f"{k} | {c['b']} | {c['h']} of {n}", flush=True)
