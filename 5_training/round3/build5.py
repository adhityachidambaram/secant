"""Tables of the few signs for every opened outage: python build3.py <source> ..."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import importlib.util, hashlib, json, pickle, random, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
import data
from build import calm, compact
from data import Outage
from features import thin, damage
from few import table3 as only3
from features import table
import numpy as np
from secant_court.telemetry import read
from secant_court.paths import Span
def table3(o):
    """The few signs beside everything Secant and round 2's network read, and Secant's own belief is worked out from those later."""
    nodes = sorted({c.rpartition("_")[0] for c in o.series} | {s.service for s in o.spans} | {x[1] for x in o.lines if x[1]})
    a = dict(name=o.name, source=o.source, kind=o.kind, group=o.group, nodes=nodes, y=np.array([n in o.right for n in nodes], bool), healthy=not o.right, system=o.note.get("system", ""), case=np.zeros(8, np.float32))
    if len(nodes) < 2: return a
    found = PT.count(o.times, o.series, o.since, o.spans, o.lines, nodes); a["x"] = np.stack([found[k] for k in SIGNS5], 1).astype(np.float32)
    key = OUT.parent / "big4" / (hashlib.md5(f"{o.source} {o.name} {o.since} {len(o.spans)} {len(o.lines)} {sum(v is not None for c in o.series.values() for v in c)}".encode()).hexdigest() + ".pkl")
    if key.exists(): t = pickle.loads(key.read_bytes())
    else:
        t = table(o); key.parent.mkdir(exist_ok=True); key.write_bytes(pickle.dumps(dict(nodes=t["nodes"], x=t["x"], known=t["known"], speaks=t["speaks"], rises=t["rises"]), 5))
    at = {n: i for i, n in enumerate(t["nodes"])}
    big = np.zeros((len(a["nodes"]), t["x"].shape[1]), np.float32); order = np.full(len(a["nodes"]), -1)
    for i, n in enumerate(a["nodes"]):
        if n in at: big[i], order[i] = t["x"][at[n]], at[n]
    return a | dict(big=np.nan_to_num(big), order=order, known=t["known"], speaks=t["speaks"], rises=t["rises"])
OUT = Path.home() / "data/tables5"
import shutil; (Path.home() / "work/repo/secant_court/points.py").write_text((Path.home() / "work/r6code/secant_court/points.py").read_text()); from secant_court import points as PT; from gate5 import NAMES as SIGNS5; warnings.filterwarnings("ignore")
def folder(f: Path, source: str) -> Outage:
    """As data.recording, but with every node of the authors' service as right."""
    from data import span
    t = json.loads((f / "truth.json").read_text()); right = (t.get("expect") or {}).get("services") or [n for n in (t.get("node"), *t.get("also", [])) if n]
    r = read(f / "telemetry.csv"); n = sum(x < t["fault_off"] for x in r.times)
    lines = [(x["time"], x["service"], x["level"], x["message"], x["count"]) for x in map(json.loads, (f / "logs.jsonl").read_text().splitlines()) if x["time"] < t["fault_off"]]
    spans = [s for x in (f / "traces.jsonl").read_text().splitlines() if (s := span(json.loads(x))) and s.start < t["fault_off"]]
    return Outage(f.name, source, t["kind"], f"{source} {f.name}", "learn", t["fault_on"], right, r.times[:n], {k: v[:n] for k, v in r.series.items()}, lines, spans, t["system"]["names"], dict(system=source))
def _one(job):
    f, source = job; rows = []
    o = compact(pickle.loads(f.read_bytes()) if f.suffix == ".pkl" else folder(f, source))
    jobs = [o] + ([calm(o)] if source in ("rcaeval", "dejavud") and o.since - o.times[0] > 200 else [])
    for q in jobs:
        r = random.Random(f"few {source} {q.name} {bool(q.right)}")
        for keep in (1.0, 0.25): rows.append(table3(thin(q, keep, r)) | dict(copy=f"thin {keep}" if keep < 1 else "whole"))
        for _ in range(1): rows.append(table3(damage(q, r)[0]) | dict(copy="damaged"))
    return [x for x in rows if len(x["nodes"]) > 1 and (x["y"].any() or x["healthy"])]
def main():
    H = Path.home() / "data"; OUT.mkdir(exist_ok=True)
    import importlib; K = Path.home() / "work/r7code/SECANT_RESEARCH"; sys.path[:0] = [str(K / "breaking_kit"), str(K / "benchmarking")]
    def older():
        import guard, third_test as tt; got = {}
        for name, (first, last, new, studied) in guard.TESTS.items():
            tt.TEST.update(first=first, last=last, new=new, studied=studied, alert=True)
            for f in tt.recordings(): got[f] = (f, "older")
        return list(got.values())
    where = dict(older=older(), petshop=[(f, "petshop") for f in sorted((H / "r3/petall").iterdir())], social=[(f, "social") for f in sorted((H / "final2/real").glob("social*"))], teastore=[(f, "teastore") for f in sorted((H / "final/teastore").iterdir()) if f.is_dir()],
                 rcaeval=[(f, "rcaeval") for f in sorted((H / "cache").glob("rcaeval*.pkl"))], live2=[(f, "live2") for f in sorted((H / "final2/live").iterdir()) if f.is_dir()], oldfinal=[(f, "oldfinal") for f in sorted((H / "final/live").iterdir()) if f.is_dir()],
                 own=[(f, "own") for f in sorted((H / "cache").glob("*.pkl")) if f.name.startswith(("drawn", "kit"))], practice2=[(f, "practice2") for f in sorted((H / "practice2").iterdir()) if (f / "truth.json").exists()], dejavud=[(f, "dejavud") for f in sorted((H / "r3/dejavud").glob("*"))], hotel=[(f, "hotel") for f in sorted((H / "r3/hotel").glob("*"))], anomodtt=[(f, "anomodtt") for f in sorted((H / "r3/anomodtt").glob("*"))])
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 4))) as pool:
        for s in sys.argv[1:]:
            rows = [r for got in pool.map(_one, where[s], chunksize=2) for r in got]
            (OUT / f"{s}.pkl").write_bytes(pickle.dumps(rows, 5)); print(s, len(where[s]), "cases", len(rows), "tables", flush=True)
if __name__ == "__main__": main()
