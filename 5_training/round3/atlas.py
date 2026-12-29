"""What every service of a recording shows, in plain numbers, before and after the alert. Reads recordings only, never Secant."""
import csv, json, math, statistics as st, sys
from collections import defaultdict
from pathlib import Path

def med(x): return st.median(x) if x else 0.0
def change(b, a, floor):
    """How many of its own usual swings the later middle lies away, and the ratio."""
    if len(b) < 4 or not a: return 0.0, 1.0
    m = med(b); swing = 1.4826 * med([abs(x - m) for x in b]); w = max(swing, 0.05 * abs(m), floor)
    n = med(a); return (n - m) / w, (n + floor) / (m + floor)

def load(folder):
    t = json.loads((folder / "truth.json").read_text()); on, off = t["fault_on"], t.get("fault_off") or 1e18
    rows = list(csv.reader((folder / "telemetry.csv").open())); head = rows[0]; out = defaultdict(dict)
    for i, c in enumerate(head[1:], 1):
        n, _, m = c.rpartition("_")
        b = [float(r[i]) for r in rows[1:] if r[i] and float(r[0]) < on]; a = [float(r[i]) for r in rows[1:] if r[i] and on <= float(r[0]) <= off]
        z, q = change(b, a, 1e-3 * (max(map(abs, b), default=0) or 1) + 1e-9); out[n][m] = (z, q, med(b), med(a), len(a))
    sp = [json.loads(x) for x in (folder / "traces.jsonl").read_text().splitlines()]
    if sp:
        t0, t1 = min(s["start"] for s in sp), max(s["start"] for s in sp); lb, la = max(on - t0, 1), max(min(off, t1) - on, 1)
        g = defaultdict(lambda: ([], []))
        for s in sp:
            if s["start"] <= off: g[s["service"]][s["start"] >= on].append(s)
        for n, (b, a) in g.items():
            out[n]["T.rate"] = (0, (len(a) / la + 1e-3) / (len(b) / lb + 1e-3), round(len(b) / lb, 3), round(len(a) / la, 3), len(a))
            out[n]["T.fail"] = (0, 0, sum(s["status"] >= 500 for s in b) / (len(b) or 1), sum(s["status"] >= 500 for s in a) / (len(a) or 1), len(a))
            z, q = change([s["seconds"] for s in b], [s["seconds"] for s in a], 1e-4); out[n]["T.time"] = (z, q, med([s["seconds"] for s in b]), med([s["seconds"] for s in a]), len(a))
    lg = [json.loads(x) for x in (folder / "logs.jsonl").read_text().splitlines()]
    for x in lg:
        if x["level"] in ("INFO", "DEBUG", "TRACE", "", None): continue
        k = "L.before" if x["time"] < on else "L.after"; c = out[x["service"]].get(k, (0, 0, 0, 0, 0)); out[x["service"]][k] = (0, 0, 0, c[3] + x["count"], 0)
    return t, out

def show(folder, top=9):
    t, out = load(folder); right = (t.get("expect") or {}).get("services") or [t["node"], *t["also"]]
    print(f"## {t['run']}  {t['kind']}  right={right}")
    def size(n): return max([abs(v[0]) for m, v in out[n].items() if m in ("latency-50", "latency-90", "error", "T.time")] + [50 * out[n].get("T.fail", (0,) * 5)[3]])
    order = sorted(out, key=size, reverse=True)
    for n in order[:top] + [r for r in right if r in order[top:]]:
        print(("  * " if n in right else "    ") + n[:48], {m: (round(v[0], 1), f"{v[2]:.3g}>{v[3]:.3g}") for m, v in sorted(out[n].items())})

if __name__ == "__main__":
    for f in sys.argv[1:]: show(Path(f))
