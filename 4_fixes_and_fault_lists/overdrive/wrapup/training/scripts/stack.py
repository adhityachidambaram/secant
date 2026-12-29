"""Leave one whole system out again, now adding to what Secant already believes. python stack.py [--ours]"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, pickle, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from math import log
from pathlib import Path
import numpy as np
import loso
from loso import Pack, Line, Trees, soft, weigh, kin, judge, system, rel
from points import Points, Held
from judge import S as NS, TODAY
loso.T3 = Path.home() / "data/tables4"
def belief(t):
    """Secant's own belief in every node, as its order gives it, and whether it would name anybody."""
    n = len(t["nodes"]); p = np.zeros(n); inn = (t["order"] >= 0) & (t["order"] < t["known"])
    if inn.any():
        if t["speaks"]:
            z = t["big"][:, :NS].astype(float) @ TODAY; z = np.where(inn, z, -1e9); e = np.exp(z - z.max()); p = e / e.sum()
        else: p = np.where(inn, 0.5 ** (t["order"] + 1.0), 0)
    return p, bool(p.max() > .5 or t["rises"] >= log(2)) if inn.any() else False
def dress(t, how):
    p, names = belief(t); few, big = t["x"], t["big"]
    own = np.c_[np.log(p + 1e-3), p == p.max(), p]
    t["was"] = (p, names)
    t["x"] = {"few": few, "own+few": np.c_[own, few], "all": np.c_[big, few], "own+all": np.c_[own, big, few], "own": own}[how].astype(np.float32); t["case"] = np.r_[t["case"], float(names), p.max()].astype(np.float32)
    return t
def baseline(rows):
    q = np.concatenate([t["was"][0] for t in rows]); return q, np.array([0.0 if t["was"][1] else 2.0 for t in rows])
def _go(job):
    name, s = job; how, make = MODELS[name]; r = np.random.default_rng(0)
    rows = [dress(dict(t), how) for t in REAL + OWN if t["sys"] == s or (t["source"] not in ("rcaeval", "dejavud", "live2", "oldfinal", "practice2") or t["copy"] == "whole" or r.random() < .4)]
    test = [t for t in rows if t["sys"] == s]; learn = [t for t in rows if t["sys"] == "ours" or kin(t["sys"]) != kin(s)]
    p = Pack(test)
    if make is None: return judge(*baseline(test), p)
    m = make().fit(Pack(learn, weigh(learn, ours=OURS))); return judge(*m.say(p), p)
OURS = float(os.environ.get("OURS", 1))
MODELS = {"Secant's order": ("own", None), "fixed points": ("own+few", Points), "points, learned a little": ("own+few", lambda: Held(.05)), "points, learned more": ("own+few", lambda: Held(.005)), "few signs": ("few", Line), "own + few": ("own+few", Line), "own + few, held back": ("own+few", lambda: Line(l2=2e-2)), "all numbers": ("all", lambda: Line(l2=5e-3)), "own + all": ("own+all", lambda: Line(l2=5e-3)), "trees own + few": ("own+few", Trees)}
if __name__ == "__main__":
    pick = os.environ.get("ONLY"); MODELS = {k: v for k, v in MODELS.items() if not pick or any(x in k for x in pick.split(","))}
    REAL = loso.load(["rcaeval", "teastore", "petshop", "social", "dejavud", "hotel"]); OWN = loso.load(["live2", "practice2", "oldfinal"]) if "--ours" in sys.argv else []
    for t in OWN: t["sys"] = "ours"
    S = sorted({t["sys"] for t in REAL}); new = [s for s in S if s in ("Hotel", "PetShop", "Social Network", "TeaStore", "Ticket DejaVu")]
    print("right of outages (sick one first in order) | quiet accused | right on a quarter of the evidence\n" + f"{'':22}" + "".join(f"{s:>27}" for s in S) + "   never learned: right, quiet accused, mean")
    jobs = [(n, s) for n in MODELS for s in S]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool: done = dict(zip(jobs, pool.map(_go, jobs)))
    for n in MODELS:
        out, a, q, me = [], 0, 0, []
        for s in S:
            w, th = done[n, s]["whole"], done[n, s]["thin"]; out.append(f"{w[0]}/{w[1]} ({w[2]}) q{w[3]}/{w[4]} {th[0] / max(th[1], 1):.0%}")
            if s in new: a += w[0]; q += w[3]; me.append(w[0] / w[1])
        print(f"{n:22}" + "".join(f"{o:>27}" for o in out) + f"   {a} q{q} {np.mean(me):.3f}", flush=True)
