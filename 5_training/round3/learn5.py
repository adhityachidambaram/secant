"""Learn the points (never their direction), one whole system left out each time. python learn5.py"""
import os, sys
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from gate5 import HAND, NAMES, PT, SHORT, run, show, table
fam = lambda s: "own" if "own" in s else "tt" if s in ("TT*", "TkD") else s
def fit(rows, pull, floor, w0, a0, steps=250):
    rows = [t for t in rows if not t["h"] and t["y"].any()]; n = {}
    for t in rows: n[fam(t["sys"]), t["copy"]] = n.get((fam(t["sys"]), t["copy"]), 0) + 1
    X = np.concatenate([np.c_[np.log(np.maximum(t["p"], floor)), t["x"]] for t in rows]); y = np.concatenate([t["y"] for t in rows]); L = np.array([len(t["y"]) for t in rows]); st = np.r_[0, np.cumsum(L)]; of = np.repeat(np.arange(len(rows)), L)
    W = np.array([(1 if t["copy"] == "whol" else .5) / n[fam(t["sys"]), t["copy"]] for t in rows]); W /= W.sum(); c = np.r_[a0, w0]; w = c.copy(); m = q = np.zeros_like(w)
    for i in range(1, steps + 1):
        z = X @ w; e = np.exp(z - np.maximum.reduceat(z, st[:-1])[of]); p = e / np.add.reduceat(e, st[:-1])[of]; r = np.add.reduceat(p * y, st[:-1])[of]
        g = X.T @ ((p - p * y / np.maximum(r, 1e-12)) * W[of]) + pull * (w - c); m = .9 * m + .1 * g; q = .99 * q + .01 * g * g
        w = np.maximum(w - .04 * (m / (1 - .9 ** i)) / (np.sqrt(q / (1 - .99 ** i)) + 1e-8), 0)
    return w
def job(j):
    s, pull, floor = j; w = fit([t for t in ROWS if fam(t["sys"]) != fam(s)], pull, floor, np.array([HAND[n] for n in NAMES]), 1.0)
    return run([t for t in ROWS if t["sys"] == s], dict(zip(NAMES, w[1:])), w[0], floor), w
if __name__ == "__main__":
    ROWS = table(); S = sorted({t["sys"] for t in ROWS}); show("Secant's own order", run(ROWS, None)); show("fixed, belief 1, floor .02", run(ROWS, HAND, 1.0, .02))
    J = [(s, p, f) for p in (.03, .003) for f in (.02, .005) for s in S]
    with ProcessPoolExecutor(3, mp_context=mp.get_context("fork")) as ex: got = dict(zip(J, ex.map(job, J)))
    for p in (.03, .003):
        for f in (.02, .005):
            o = {}
            for s in S: o |= got[s, p, f][0]
            show(f"learned, pull {p}, floor {f}", o)
    w = got["Tea", .003, .02][1]; print("without TeaStore:", {k: round(float(v), 2) for k, v in zip(["belief", *NAMES], w)})
