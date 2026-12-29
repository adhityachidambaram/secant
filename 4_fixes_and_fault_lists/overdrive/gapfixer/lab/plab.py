"""Outages in the way real systems record them: readings of containers and services with jumpy noise, requests with ids, few lines or none.
python plab.py <code> <first> <n> [form]   SECANT_POINTS=on|off is taken from the environment. Forms: full, no requests, half the readings gone, sick one unread, short past, few lines."""
import sys, os, json, random, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
T0 = datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc); iso = lambda s: (T0 + timedelta(seconds=s)).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"
KINDS = ["replaced", "gone", "hidden database held back", "own processor", "own slowness", "few errors", "failing with a busy backup", "nothing, noise", "nothing, busy hour", "nothing, planned backup"]
NAMES = ["edge", "accounts", "menu", "tables", "notify", "vouchers", "ratings", "kitchen", "couriers", "maps"]
def make(out, kind, seed, form):
    r = random.Random(f"{kind}|{seed}|{form}"); out = Path(out); out.mkdir(parents=True, exist_ok=True); n = r.randint(5, 9); names = r.sample(NAMES, n); up = {i: r.randrange(0, i) for i in range(1, n)}
    db, backup = r.choice(["store-db", "pg-0", "mysql"]), r.choice(["nightly-dump", "archiver"]); start, end, step = (3600, 4500, 30) if form != "short past" else (420, 1320, 30)
    leaves = [i for i in range(1, n)]; sick = r.choice(leaves); front_of_db = r.choice(leaves); truth = [names[sick]]
    if kind == "hidden database held back": sick, truth = front_of_db, [db]
    if kind.startswith("nothing"): truth = []
    kids = defaultdict(list); [kids[p].append(c) for c, p in up.items()]; spans, k = [], 0
    def go(i, at, tr, parent, on):
        nonlocal k; k += 1; sid = f"{k:x}"; t = at + r.uniform(.001, .004); code = 200; ill = on and i == sick and truth
        for c in kids[i]:
            if r.random() < .9:
                if on and truth and c == sick and kind in ("replaced", "gone"): code = 500; t += .05; continue
                t, got = go(c, t, tr, sid, on); code = max(code, 500 if got >= 500 and r.random() < .9 else 200)
        t += r.expovariate(1 / .006)
        if ill and kind in ("own slowness", "hidden database held back"): t += r.uniform(.2, .7)
        if ill and kind == "own processor": t += r.uniform(.05, .3)
        if ill and kind in ("few errors", "failing with a busy backup") and r.random() < (.08 if kind == "few errors" else .4): code = 500
        if r.random() < .004: code = 500
        spans.append(dict(trace_id=tr, span_id=sid, parent_span_id=parent, service=names[i], start_time=iso(at), duration_ms=round((t - at) * 1000, 3), status_code=code)); return t + .0005, code
    at = 0
    while at < end:
        on = at >= start; go(0, at, f"t{at}", "", on); at += (4 if not (kind == "nothing, busy hour" and on) else 2)
    rows, base = [], {}
    for i, who in enumerate([*names, db, backup]):
        ctr = i >= n; b = dict(cpu_usage=r.uniform(.05, .5), memory_working_set=r.uniform(1e8, 9e8), network_receive=r.uniform(1e3, 1e5)) | (dict(cpu_throttled=0.0) if r.random() < .6 or who == db else {}) | ({} if ctr else dict(requests_rate=r.uniform(5, 80), error_rate=r.uniform(0, .3), latency_p50=r.uniform(.005, .05), latency_p99=r.uniform(.05, .4)))
        walk = 1.0
        for at in range(0, end, step):
            on = at >= start; ill = on and truth and who == truth[0]; walk = min(max(walk * r.lognormvariate(0, .05), .7), 1.4)
            if ill and kind == "gone" or (form == "sick one unread" and truth and who == truth[0]) or (form == "half the readings gone" and r.random() < .5): continue
            for m, v in b.items():
                x = v * r.lognormvariate(0, .12) * (walk if m != "memory_working_set" else 1) * (r.uniform(2, 5) if m in ("latency_p99", "network_receive", "cpu_usage") and r.random() < .02 else 1)
                if on and kind == "nothing, busy hour" and m in ("cpu_usage", "requests_rate", "network_receive"): x *= 1.9
                if ill and kind == "replaced": x *= .25 if m == "memory_working_set" else .02 if m == "requests_rate" else 1
                if ill and kind == "own processor": x *= 4 if m == "cpu_usage" else 6 if "latency" in m else 1
                if ill and kind == "own slowness" and "latency" in m: x *= 12
                if ill and who == db: x = x * 12 if m == "cpu_usage" else r.uniform(.5, .8) if m == "cpu_throttled" else x
                if ill and kind in ("few errors", "failing with a busy backup") and m == "error_rate": x += 2 if kind == "few errors" else 9
                if on and who == backup and "backup" in kind: x *= 9 if m == "cpu_usage" else 4 if m == "network_receive" else 1
                if on and truth and i == 0 and m == "error_rate" and kind in ("replaced", "gone", "failing with a busy backup"): x += r.uniform(4, 8)
                if on and truth and m.startswith("latency") and kind in ("own slowness", "own processor", "hidden database held back"):
                    j, hit = sick, set()
                    while j in up: j = up[j]; hit.add(j)
                    if i in hit or (kind.startswith("hidden") and i == sick): x += .3
                rows.append((iso(at), who, m, round(x, 6)))
    (out / "readings.csv").write_text("timestamp,service,metric,value\n" + "\n".join(",".join(map(str, x)) for x in rows) + "\n")
    if form != "no requests": (out / "traces.jsonl").write_text("\n".join(map(json.dumps, spans)))
    lines = [dict(ts=iso(at), service=w, level="INFO", message=r.choice(["served {} requests", "gc took {} ms", "refreshed {} keys"]).format(r.randint(3, 99))) for w in names for at in range(0, end, 120)]
    if truth and form != "few lines" and kind in ("replaced", "gone"): lines += [dict(ts=iso(start + 10 * i), service=names[up[sick]], level="ERROR", message=f"call to {names[sick]} failed: connection refused") for i in range(40)]
    if truth and kind == "failing with a busy backup": lines += [dict(ts=iso(start + 10 * i), service=names[sick], level="ERROR", message="unhandled exception in handler") for i in range(30)]
    lines.sort(key=lambda x: x["ts"]); (out / "logs.jsonl").write_text("\n".join(map(json.dumps, lines)))
    (out / "alert.json").write_text(json.dumps(dict(id=f"I{seed}", service=names[0], title="requests slow or failing" if truth else "synthetic probe slow once", fired_at=iso(start + 300), started_at=iso(start)))); return truth
def one(a):
    code, kind, seed, form = a
    if code not in sys.path: sys.path.insert(0, code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as d:
        truth = make(d + "/i", kind, seed, form)
        try: read_any(Path(d + "/i"), Path(d + "/o")); p = investigate(d + "/o")
        except Exception as e: return kind, form, seed, truth, f"error {type(e).__name__} {e}"[:90], None, False
    root = (p["root"] or "").partition(":")[2]; return kind, form, seed, truth, root, p["band"], (root == truth[0]) if truth else not root
if __name__ == "__main__":
    code, first, n, forms = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), (sys.argv[4] if len(sys.argv) > 4 else "full").split(",")
    with ProcessPoolExecutor(4) as ex: got = list(ex.map(one, [(code, k, first + i, f) for f in forms for k in KINDS for i in range(n)]))
    for f in forms:
        g = [x for x in got if x[1] == f]; print(f"{f}: outages {sum(x[6] for x in g if x[3])} of {sum(bool(x[3]) for x in g)}, healthy {sum(x[6] for x in g if not x[3])} of {sum(not x[3] for x in g)}, sure and wrong {sum(not x[6] and x[5] not in ('LOW', None) for x in g)}, errors {[x[4] for x in g if str(x[4]).startswith('error')][:1]} | " + ", ".join(f"{k} {sum(x[6] for x in g if x[0] == k)}/{n}" for k in KINDS))
