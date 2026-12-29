"""One line for every outage of the opened real systems: what the right service showed, how it ranked, what Secant (round 6) said. python why_table.py > table.md"""
import json
from collections import defaultdict, Counter
from pathlib import Path
from atlas import load
H = Path.home(); A = {**{c["case"]: ("TeaStore", H/"data/final/teastore", c) for c in json.loads((H/"data/r3/tea_r6.json").read_text())["cases"]},
     **{c["case"]: ("PetShop", H/"data/r3/petall", c) for c in json.loads((H/"data/r3/petall_r6.json").read_text())["cases"]},
     **{c["case"]: ("Social Network", H/"data/final2/real", c) for c in json.loads((H/"data/r3/real_r6.json").read_text())["cases"] if c["case"].startswith("social")}}
old = {c["case"]: c for c in json.loads((H/"data/r3/real_r6.json").read_text())["cases"]}
SAY = {"latency-avg": "average delay", "latency-50": "median delay", "latency-90": "90% delay", "latency-95": "95% delay", "latency-99": "99% delay", "error": "errors", "T.time": "request time", "cpu": "processor", "mem": "memory", "throttled": "throttled", "diskio": "disk"}
UP = ("latency-avg", "latency-50", "latency-90", "latency-95", "latency-99", "error", "T.time", "cpu", "throttled", "diskio")
def signs(out, right):
    """(sign, size, place among all services) for the right service, best place first."""
    got = []
    for m in UP:
        z = {n: v[m][0] for n, v in out.items() if m in v}
        for r in right:
            if r in z and z[r] > 4: got.append((1 + sum(x > z[r] for x in z.values()), -z[r], SAY[m]))
    drop = {n: v["mem"][3] / v["mem"][2] for n, v in out.items() if "mem" in v and v["mem"][2] > 0}
    for r in right:
        if r in drop and drop[r] < 0.8: got.append((1 + sum(x < drop[r] for x in drop.values()), -99, f"memory fell to {drop[r]:.0%}"))
    rate = {n: v["T.rate"][3] / v["T.rate"][2] for n, v in out.items() if "T.rate" in v and v["T.rate"][2] > 0.02}
    for r in right:
        if r in rate and rate[r] < 0.25: got.append((1 + sum(x < rate[r] for x in rate.values()), -99, f"requests fell to {rate[r]:.0%}"))
    fail = {n: v["T.fail"][3] for n, v in out.items() if "T.fail" in v}
    for r in right:
        if fail.get(r, 0) > 0.05: got.append((1 + sum(x > fail[r] for x in fail.values()), -99, f"{fail[r]:.0%} of its requests failed"))
    return sorted(got)
rows, sums = defaultdict(list), defaultdict(Counter)
for name, (system, root, c) in sorted(A.items()):
    if c["healthy"]: continue
    t, out = load(root / name); right = (t.get("expect") or {}).get("services") or [t["node"], *t["also"]]; s = signs(out, right)
    best = s[0][0] if s else None
    kind = "nothing moves" if not s else "it stands out most" if best == 1 else "among the first three" if best <= 3 else "hidden behind others"
    first = old[name] if system == "PetShop" else c
    ans = "right" if first["right"] else f"wrong: {first['root'][:34]}" if first["named"] else "no name"
    sums[system, kind][ans.split(":")[0]] += 1
    rows[system].append((name.replace("petshop_", ""), t["kind"], t["node"].split("_AWS")[0], "; ".join(f"{x[2]} (place {x[0]})" for x in s[:3]) or "nothing beyond its usual swings", kind, ans))
print("## In short\n\n| System | What the evidence shows of the sick service | Outages | Right | Wrong | No name |\n|---|---|--:|--:|--:|--:|")
for (a, k), n in sorted(sums.items()): print(f"| {a} | {k} | {sum(n.values())} | {n['right']} | {n['wrong']} | {n['no name']} |")
for a, r in rows.items():
    print(f"\n## {a}, every outage\n\n| Case | Fault | Sick service | Its clearest signs | Read as | Round 6 |\n|---|---|---|---|---|---|")
    for x in r: print("| " + " | ".join(x) + " |")
