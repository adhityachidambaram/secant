"""The simple models and a small network on the three opened systems, after the fact and for information: only who is put first counts, nobody asks whether to name anybody.
All of them learned on every system that was open before (tables5), none on these. python compare3.py build <system> | python compare3.py score"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import json, pickle, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
warnings.filterwarnings("ignore")
H = Path.home() / "data"; OUT = H / "tables_final3"
def one(j):
    import build5
    from data import Outage
    from build import compact
    t = build5.table3(compact(build5.folder(*j))) | dict(copy="whole"); return t
def build(w):
    OUT.mkdir(exist_ok=True); jobs = [(f, w) for f in sorted((H / "final3" / w).iterdir()) if "quiet" not in f.name]
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 1))) as p: rows = list(p.map(one, jobs))
    (OUT / f"{w}.pkl").write_bytes(pickle.dumps([r for r in rows if len(r["nodes"]) > 1 and r["y"].any()], 5)); print(w, len(jobs), len(rows), flush=True)
def score():
    import gate5, loso, rivals5
    from gate5 import NAMES, SHORT, belief, capped
    P = json.loads((Path.home() / "work/r7code/secant_court/points.json").read_text())
    ROWS = gate5.table(); new = {}
    for f in sorted(OUT.glob("*.pkl")):
        for t in pickle.loads(f.read_bytes()):
            p, names = belief(t); new.setdefault(f.stem, []).append(dict(sys=f.stem, copy="whol", x=capped(t["x"].astype(float)), y=t["y"], h=False, p=p, names=True))
    w = np.array([P["points"].get(n, 0) for n in NAMES])
    print("Secant's own order", {k: (sum(bool(t["y"][int(np.argmax(t["p"]))]) for t in v), len(v)) for k, v in new.items()})
    print("points            ", {k: (sum(bool(t["y"][gate5.pick(t, w, P["belief"], .005)]) for t in v), len(v)) for k, v in new.items()})
    print("by chance         ", {k: round(sum(t["y"].mean() for t in v), 1) for k, v in new.items()})
    print("right among first three, own order", {k: sum(t["y"][np.argsort(-t["p"])[:3]].any() for t in v) for k, v in new.items()}, "points", {k: sum(t["y"][np.argsort(-(P["belief"] * np.log(np.maximum(t["p"], .005)) + t["x"] @ w))[:3]].any() for t in v) for k, v in new.items()})
    allnew = [dict(t, sys="NEW") for v in new.values() for t in v]
    for how in ("trees", "network"):
        out = {}
        for k, v in new.items():
            rivals5.ROWS = ROWS + [dict(t, sys="NEW") for t in v]; rivals5.fam = lambda s, f=rivals5.fam: s if s == "NEW" else f(s)
            out[k] = rivals5.job(("NEW", how))["NEW", "whol"]
        print(f"{how:18}", out, flush=True)
if __name__ == "__main__": build(sys.argv[2]) if sys.argv[1] == "build" else score()
