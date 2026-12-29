"""A8: an export whose dates are written day first or month first, on alert days up to the 12th. python dates.py <code> <first> <n>"""
import sys, json, tempfile, datetime as dt, random
code, first, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [code, "/root/work/aud"]
import mk
from ingest.anything import read_any
from secant_court.court import investigate
for form in ("day first", "month first"):
    for f in (1.0, .8):
        good = closed = blamed = 0
        for s in range(first, first + n):
            r = random.Random(s); mk.D0 = dt.date(2026, r.randint(2, 12), r.randint(2, 12)); T = str(mk.D0); d = tempfile.mkdtemp()
            mk.raw_orders(d + "/i", seed=s, n=14, report_factor=f, datefmt=(lambda x: f"{x[8:]}/{x[5:7]}/{x[:4]}") if form == "day first" else (lambda x: f"{x[5:7]}/{x[8:]}/{x[:4]}"))
            read_any(d + "/i", d + "/o"); L = json.load(open(d + "/o/ledger.json")); p = investigate(d + "/o"); want = [str(mk.D0 - dt.timedelta(days=i)) for i in range(14, -1, -1)]
            good += sorted(L) == want; closed += p["verdict"] in ("FALSE_ALARM", "NO_INCIDENT"); blamed += bool(p["root"])
        print(form, "report right" if f == 1 else "report 20% low", "| ledger days read right", good, "closed as fine", closed, "something named", blamed, "of", n, flush=True)
