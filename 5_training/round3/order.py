"""Learn only the order of the services, from outages alone, and leave one whole system out. Secant's gate decides whether anybody is named. python order.py"""
import os, sys, itertools
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, loso
from pathlib import Path
from few import NAMES
from points import fixed, P, OWN
from gate import table, run, show, SYS
from loso import kin
def learn(rows, pull, w0, floor, steps=300, free=None):
    """pull: how hard the points are held where they were set. Every system counts the same; signs keep their direction."""
    rows = [t for t in rows if not t["healthy"] and t["y"].any()]; n = {}
    for t in rows: n[t["sys"]] = n.get(t["sys"], 0) + 1
    X = np.concatenate([t["x"] for t in rows]).astype(float); X[:, 0] = np.maximum(X[:, 0], np.log(floor)); y = np.concatenate([t["y"] for t in rows]); L = np.array([len(t["y"]) for t in rows]); st = np.r_[0, np.cumsum(L)]; of = np.repeat(np.arange(len(rows)), L)
    W = np.array([1 / n[t["sys"]] for t in rows]); W /= W.sum(); w = w0.copy(); m = q = np.zeros_like(w); lo, hi = np.where(w0 > 0, 0, -np.inf), np.where(w0 < 0, 0, np.inf); mask = w0 != 0
    for i in range(1, steps + 1):
        z = X @ w; e = np.exp(z - np.maximum.reduceat(z, st[:-1])[of]); a = e / np.add.reduceat(e, st[:-1])[of]; r = np.add.reduceat(a * y, st[:-1])[of]
        g = (X.T @ ((a - a * y / np.maximum(r, 1e-12)) * W[of]) + pull * (w - w0)) * mask; m = .9 * m + .1 * g; q = .99 * q + .01 * g * g
        w = np.clip(w - .03 * (m / (1 - .9 ** i)) / (np.sqrt(q / (1 - .99 ** i)) + 1e-8), lo, hi)
    return w
def left_out(rows, pull, floor, extra=(), w0=None):
    w0 = fixed() if w0 is None else w0; out = {}
    for s in sorted({t["sys"] for t in rows}):
        test = [t | dict(x=np.c_[np.maximum(t["x"][:, :1], np.log(floor)), t["x"][:, 1:]]) for t in rows if t["sys"] == s]
        w = w0 if pull is None else learn([t for t in rows if kin(t["sys"]) != kin(s)] + [t for t in extra if kin(t["sys"]) != kin(s)], pull, w0, floor)
        out |= run(test, w)
    return out
if __name__ == "__main__":
    rows = table()
    for floor in (.001, .01, .03, .1):
        show(f"floor {floor}, fixed", left_out(rows, None, floor))
        for pull in (.1, .02, .004): show(f"floor {floor}, learned, pull {pull}", left_out(rows, pull, floor))
