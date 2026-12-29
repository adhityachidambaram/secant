"""Leave one whole system out: python loso.py. Compares fixed points, a straight-line model, trees and a small network over the few signs, and round 6 as it is (its own answers, from the whole Secant)."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json, pickle, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
from few import CASE, NAMES
warnings.filterwarnings("ignore")
T3 = Path.home() / "data/tables3"
def system(t):
    if t["source"] == "rcaeval": return {"ob": "Online Boutique", "ss": "Sock Shop", "tt": "Train Ticket"}[t["system"]]
    return dict(teastore="TeaStore", petshop="PetShop", social="Social Network", dejavud="Ticket DejaVu", anomodtt="Train Ticket", hotel="Hotel").get(t["source"], "ours")
def load(names):
    rows = []
    for n in names:
        if (T3 / f"{n}.pkl").exists():
            rows += pickle.loads((T3 / f"{n}.pkl").read_bytes())
    for t in rows: t["sys"] = system(t)
    return rows
class Pack:
    """Many outages in one long table, for sums per outage."""
    def __init__(s, rows, weight=None):
        s.rows = rows; s.x = np.concatenate([t["x"] for t in rows]).astype(np.float64); s.c = np.stack([t["case"] for t in rows]).astype(np.float64)
        n = np.array([len(t["nodes"]) for t in rows]); s.start = np.concatenate([[0], np.cumsum(n)]); s.of = np.repeat(np.arange(len(rows)), n)
        s.y = np.concatenate([t["y"] for t in rows]).astype(float); s.h = np.array([t["healthy"] for t in rows], float); s.w = np.ones(len(rows)) if weight is None else weight
def soft(z, z0, p):
    top = np.maximum(np.maximum.reduceat(z, p.start[:-1]), z0); e, e0 = np.exp(z - top[p.of]), np.exp(z0 - top); tot = np.add.reduceat(e, p.start[:-1]) + e0
    return e / tot[p.of], e0 / tot
class Line:
    """Points for every sign, added up; nobody has points of its own from the case. Plain gradient steps."""
    def __init__(s, l2=1e-3, steps=250): s.l2, s.steps = l2, steps
    def fit(s, p):
        s.sd = np.maximum(p.x.std(0), .05); s.cm, s.cs = p.c.mean(0), np.maximum(p.c.std(0), .05)
        X, C = p.x / s.sd, np.c_[np.ones(len(p.c)), (p.c - s.cm) / s.cs]; w, v = np.zeros(X.shape[1]), np.zeros(C.shape[1]); m = [np.zeros_like(w), np.zeros_like(v)]; q = [np.zeros_like(w), np.zeros_like(v)]; W = p.w / p.w.sum()
        for i in range(1, s.steps + 1):
            a, b = soft(X @ w, C @ v, p); right = np.add.reduceat(a * p.y, p.start[:-1]); tgt = np.where(p.h[p.of] > 0, 0, a * p.y / np.maximum(right[p.of], 1e-12)); tgt0 = p.h
            g = [X.T @ ((a - tgt) * W[p.of]) + s.l2 * w, C.T @ ((b - tgt0) * W) + s.l2 * np.r_[0, v[1:]]]
            for j, t in enumerate((w, v)):
                m[j] = .9 * m[j] + .1 * g[j]; q[j] = .99 * q[j] + .01 * g[j] ** 2; t -= .05 * (1 if i < s.steps * .6 else .2) * (m[j] / (1 - .9 ** i)) / (np.sqrt(q[j] / (1 - .99 ** i)) + 1e-8)
        s.wt, s.v = w, v; return s
    def say(s, p): return soft(p.x / s.sd @ s.wt, np.c_[np.ones(len(p.c)), (p.c - s.cm) / s.cs] @ s.v, p)
def rel(p):
    """for trees: every number, the case's numbers and the gap to the best other service."""
    best = np.maximum.reduceat(p.x, p.start[:-1]); return np.c_[p.x, p.x - best[p.of], p.c[p.of]]
class Trees:
    def fit(s, p):
        from sklearn.ensemble import HistGradientBoostingClassifier as G
        s.m = G(max_iter=200, learning_rate=.05, max_leaf_nodes=12, min_samples_leaf=40, l2_regularization=5.0, random_state=0).fit(rel(p), p.y, sample_weight=(p.w[p.of]) / p.w.mean())
        q = s.m.predict_proba(rel(p))[:, 1]; top = np.maximum.reduceat(q, p.start[:-1]); grid = np.linspace(.03, .7, 40); hit = np.array([top_right(q, p)[0]]).ravel()
        s.bar = max(grid, key=lambda g: (p.w * np.where(p.h > 0, top < g, (top >= g) & hit)).sum()); return s
    def say(s, p):
        q = s.m.predict_proba(rel(p))[:, 1]; return q, np.full(len(p.rows), s.bar)
def top_right(q, p):
    r = [];
    for a, b in zip(p.start, p.start[1:]): r.append(p.y[a:b][np.argmax(q[a:b])] > 0)
    return np.array(r), None
def weigh(rows, ours=0.0, quiet=1.0):
    """Every system counts the same, every outage in it the same, whole tables as much as all its copies; our own systems together count `ours` systems."""
    n = defaultdict(lambda: defaultdict(int))
    for t in rows: n[t["sys"], t["healthy"]][t["group"], t["copy"] == "whole"] += 1
    return np.array([(ours if t["sys"] == "ours" else 1.0) * (quiet if t["healthy"] else 1.0) / len(n[t["sys"], t["healthy"]]) / n[t["sys"], t["healthy"]][t["group"], t["copy"] == "whole"] for t in rows])
def judge(q, q0, p, bar=1.0):
    named = np.array([q[a:b].max() for a, b in zip(p.start, p.start[1:])]) > bar * q0; hit, _ = top_right(q, p)
    o = p.h == 0; res = {}
    for c in ("whole", "thin"):
        k = np.array([(t["copy"] == "whole") if c == "whole" else t["copy"].startswith("thin") for t in p.rows]); a = o & k; h = ~o & k
        res[c] = (int((hit & named & a).sum()), int(a.sum()), int((hit & a).sum()), int((named & h).sum()), int(h.sum()))
    return res
kin = lambda s: 'tt' if 'Ticket' in s else s
OURS = float(os.environ.get("OURS", 1.0))
if __name__ == "__main__":
    real = load(["rcaeval", "teastore", "petshop", "social", "dejavud", "anomodtt", "hotel"]); own = load(["live2", "practice2", "oldfinal", "own"]) if "--ours" in sys.argv else []
    for t in own: t["sys"] = "ours"
    S = sorted({t["sys"] for t in real}); print({s: (sum(t["sys"] == s and t["copy"] == "whole" and not t["healthy"] for t in real), sum(t["sys"] == s and t["copy"] == "whole" and t["healthy"] for t in real)) for s in S})
    models = {"line": lambda: Line(), "line, held back": lambda: Line(l2=2e-2), "trees": lambda: Trees()}
    models = {k: v for k, v in models.items() if not os.environ.get("ONLY") or os.environ["ONLY"] in k}
    print(f"{'':18}" + "".join(f"{s:>30}" for s in S) + "      mean\n   each: right/outages (first in order) quiet accused | thin copies right share")
    from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
    import multiprocessing as mp
    def _go(job):
        name, s = job; r = np.random.default_rng(0)
        learn = [t for t in real if kin(t["sys"]) != kin(s) and (t["source"] != "rcaeval" or t["copy"] == "whole" or r.random() < 0.3)] + [t for t in own if t["copy"] == "whole" or r.random() < 0.3]; test = [t for t in real if t["sys"] == s]
        p = Pack(learn, weigh(learn, ours=OURS)); m = models[name]().fit(p); return judge(*m.say(Pack(test)), Pack(test))
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as pool: done = dict(zip([(n, s) for n in models for s in S], pool.map(_go, [(n, s) for n in models for s in S])))
    for name in models:
        out, mean = [], []
        for s in S:
            r = done[name, s]; w, th = r["whole"], r["thin"]
            out.append(f"{w[0]}/{w[1]} ({w[2]}) q{w[3]}/{w[4]} | {th[0] / max(th[1], 1):.0%}"); mean.append(w[0] / w[1])
        print(f"{name:18}" + "".join(f"{o:>30}" for o in out) + f"   {np.mean(mean):.3f}", flush=True)
