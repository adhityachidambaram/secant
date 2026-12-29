"""The same outage, given in different forms of log. And the other side: folders of nightly jobs, which must stay job incidents.
python forms.py <code> <open|held> <first> <n>"""
import sys, json, random, tempfile, re
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import olab
FORMS = ["service", "component", "k8s", "logger", "text brackets", "text colon", "csv", "files", "alert title only", "no alert"]
def reform(d, form):
    d = Path(d); L = [json.loads(x) for x in (d / "logs.jsonl").read_text().splitlines()]; A = json.loads((d / "alert.json").read_text()); f = d / "logs.jsonl"
    keys = dict(component=("time", "component", "severity", "text"), k8s=("@timestamp", "kubernetes.container_name", "level", "log"), logger=("asctime", "logger", "levelname", "message"))
    if form in keys: a, b, c, e = keys[form]; f.write_text("\n".join(json.dumps({a: x["ts"], b: x["service"], c: x["level"], e: x["message"]}) for x in L))
    elif form.startswith("text"): f.unlink(); (d / "app.log").write_text("\n".join(f"{x['ts'][:19].replace('T', ' ')} {x['level']} " + (f"[{x['service']}] " if "br" in form else f"{x['service']}: ") + x["message"] for x in L))
    elif form == "csv": f.unlink(); (d / "events.csv").write_text("timestamp,source,severity,description\n" + "\n".join(f"{x['ts']},{x['service']},{x['level']},\"{x['message']}\"" for x in L))
    elif form == "files":
        f.unlink(); (d / "logs").mkdir(); g = defaultdict(list); [g[x["service"]].append(f"{x['ts']} {x['level']} {x['message']}") for x in L]; [(d / "logs" / f"{k}.log").write_text("\n".join(v)) for k, v in g.items()]
    elif form == "alert title only": s = A.pop("service"); A["title"] = f"{s}: {A['title']}"; (d / "alert.json").write_text(json.dumps(A))
    elif form == "no alert": (d / "alert.json").unlink()
def nightly(d, seed, how):
    r = random.Random(f"{how}{seed}"); d = Path(d); d.mkdir(parents=True); jobs = r.sample(["load-orders", "sum-daily", "sync-stock", "export-tax", "refresh-prices"], 4); bad = r.choice(jobs); L = []; n = r.choice([3, 8])
    for day in range(20 - n + 1, 21):
        for i, j in enumerate(jobs):
            t = f"2026-12-{day:02d}T0{i + 1}"; L.append((f"{t}:00:04Z", j, "INFO", f"{j} started")); fail = day == 20 and j == bad
            L.append((f"{t}:07:09Z", j, "ERROR", r.choice(["could not read the source file: access denied", "column amount does not exist", "out of memory while sorting"])) if fail else (f"{t}:09:09Z", j, "INFO", f"{j} finished, {r.randint(900, 1100)} rows"))
    if how == "text": (d / "scheduler.log").write_text("\n".join(f"{a} {l} {j}: {m}" for a, j, l, m in L))
    else: (d / "logs.jsonl").write_text("\n".join(json.dumps({"ts": a, how: j, "level": l, "message": m}) for a, j, l, m in L))
    (d / "alert.json").write_text(json.dumps({"id": "N", ("job" if how == "text" else how): bad, "title": f"{bad} failed", "fired_at": "2026-12-20T06:00:00Z"})); return [bad]
def one(a):
    code, kind, form, which, seed = a
    if code not in sys.path: sys.path.insert(0, code)
    from ingest.anything import read_any
    from secant_court.court import investigate
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "i"; truth = nightly(d, seed, form) if kind == "nightly" else olab.make(d, kind, which, seed)
        if kind != "nightly": reform(d, form)
        try: read_any(d, Path(t) / "o"); p = investigate(Path(t) / "o")
        except Exception as e: return kind, form, seed, f"error {type(e).__name__} {e}"[:120], None, False
    root = p["root"] or ""; return kind, form, seed, root, p["band"], (root.partition(":")[2] in truth if truth else not root) and not (kind == "nightly" and root.startswith("service"))
if __name__ == "__main__":
    code, which, first, n = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); K = ["below first", "below, lines only", "two", "healthy, busy client named"]
    with ProcessPoolExecutor(4) as ex: got = list(ex.map(one, [(code, k, f, which, first + i) for f in FORMS for k in K for i in range(n)] + [(code, "nightly", f, which, first + i) for f in ("job", "service", "app", "text") for i in range(2 * n)]))
    g = defaultdict(list); [g[x[1], x[0]].append(x) for x in got]
    for f in FORMS: print(f"{f:18s}" + " | ".join(f"{k} {sum(x[5] for x in g[f, k])}/{n}" for k in K))
    print("outages", sum(x[5] for x in got if x[0] in K[:3]), "of", sum(x[0] in K[:3] for x in got), " healthy", sum(x[5] for x in got if x[0] == K[3]), "of", sum(x[0] == K[3] for x in got), " nightly", {f: sum(x[5] for x in g[f, "nightly"]) for f in ("job", "service", "app", "text")}, "of", 2 * n, " sure and wrong", sum(not x[5] and x[4] not in ("LOW", None) for x in got), " errors", [x for x in got if str(x[3]).startswith("error")][:2])
