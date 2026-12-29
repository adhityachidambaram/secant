"""Looked at after round 2's test was opened; nothing was changed after it. What the two versions do on the real sets with all the evidence, and without the log flood kind."""
import csv, json, statistics as s
from collections import Counter, defaultdict
from pathlib import Path
from final import exact
H = Path.home() / "data/final2"
load = lambda w, v, k=1.0: {c["case"]: c for c in json.loads((H / f"results/{w}_{v}_{k}.json").read_text())["cases"]}
def size(case, names):
    rows = list(csv.reader((H / "real" / case / "telemetry.csv").open())); t = json.loads((H / "real" / case / "truth.json").read_text()); best = 0
    for i, c in enumerate(rows[0]):
        n, _, m = c.rpartition("_")
        if n in names and m in ("latency-50", "latency-90", "error"):
            b = [float(x[i]) for x in rows[1:] if x[i] and float(x[0]) < t["fault_on"]]; a = [float(x[i]) for x in rows[1:] if x[i] and float(x[0]) >= t["fault_on"]]
            if len(b) > 4 and a:
                m0 = s.median(b); best = max(best, (max(a) - m0) / (s.median(abs(y - m0) for y in b) * 1.5 + 0.02 * abs(m0) + 1e-6))
    return best
o, n = load("real", "today"), load("real", "network")
pet = [c for c in o if c.startswith("petshop") and not o[c]["healthy"]]
truth = {c: json.loads((H / "real" / c / "truth.json").read_text()) for c in pet}
sizes = {c: size(c, truth[c]["expect"]["services"]) for c in pet}
for label, d in (("today", o), ("network", n)):
    t = defaultdict(Counter)
    for c in pet:
        t["clear (over 10 usual swings)" if sizes[c] > 10 else "faint"][("right" if d[c]["right"] else "wrong" if d[c]["named"] else "silent")] += 1
    print(label, {k: dict(v) for k, v in t.items()})
    print("   wrong names", Counter(d[c]["root"][:60] for c in pet if d[c]["named"] and not d[c]["right"]).most_common(6))
    k = defaultdict(lambda: [0, 0])
    for c in pet: k[truth[c]["node"], truth[c]["kind"]][0] += 1; k[truth[c]["node"], truth[c]["kind"]][1] += bool(d[c]["right"])
    print("   ", {f"{a[0][:40]} {a[1]}": f"{r}/{q}" for a, (q, r) in sorted(k.items())})
for k in (1.0, .5, .25, .1):
    a, b = load("live", "today", k), load("live", "network", k); cs = [c for c in a if not a[c]["healthy"] and a[c]["kind"] != "log_flood"]
    print("without log_flood", k, len(cs), sum(a[c]["right"] for c in cs), sum(b[c]["right"] for c in cs))
for w in ("live", "real"):
    for v in ("today", "network"):
        allc = [c for k in (1.0, .5, .25, .1) for c in load(w, v, k).values() if c["named"]]
        sure = [c for c in allc if c["sure"]]
        print(w, v, "named", len(allc), "right", f"{sum(c['right'] and not c['healthy'] for c in allc)/len(allc):.0%}", "said", f"{s.mean(c['confidence'] or 0 for c in allc):.2f}", "medium+", sum(not c['sure_wrong'] for c in sure), "of", len(sure))
