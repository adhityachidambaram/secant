"""How much our own recordings should weigh. live2 is never learned from here; the real systems are left out one by one. python learn5b.py"""
import learn5 as L, numpy as np, sys
from learn5 import *
def fit(rows, pull, floor, w0, a0, ownw, steps=250):
    k = {t["name"]: 0 for t in rows}
    return None
def job(j):
    s, ownw, floor, pull = j
    keep = [t for t in ROWS if t["sys"] != "own2" and (fam(t["sys"]) != fam(s) or s == "own2")]
    # own counts as `ownw` systems: repeat its family weight through a scaled copy count
    rows = [t for t in keep if not t["h"] and t["y"].any()]; n = {}
    for t in rows: n[fam(t["sys"]), t["copy"]] = n.get((fam(t["sys"]), t["copy"]), 0) + 1
    X = np.concatenate([np.c_[np.log(np.maximum(t["p"], floor)), t["x"]] for t in rows]); y = np.concatenate([t["y"] for t in rows]); l = np.array([len(t["y"]) for t in rows]); st = np.r_[0, np.cumsum(l)]; of = np.repeat(np.arange(len(rows)), l)
    W = np.array([(1 if t["copy"] == "whol" else .5) * (ownw if fam(t["sys"]) == "own" else 1) / n[fam(t["sys"]), t["copy"]] for t in rows]); W /= W.sum(); c = np.r_[1.0, [HAND[k] for k in NAMES]]; w = c.copy(); m = q = np.zeros_like(w)
    for i in range(1, 251):
        z = X @ w; e = np.exp(z - np.maximum.reduceat(z, st[:-1])[of]); p = e / np.add.reduceat(e, st[:-1])[of]; r = np.add.reduceat(p * y, st[:-1])[of]
        g = X.T @ ((p - p * y / np.maximum(r, 1e-12)) * W[of]) + pull * (w - c); m = .9 * m + .1 * g; q = .99 * q + .01 * g * g
        w = np.maximum(w - .04 * (m / (1 - .9 ** i)) / (np.sqrt(q / (1 - .99 ** i)) + 1e-8), 0)
    return run([t for t in ROWS if t["sys"] == s], dict(zip(NAMES, w[1:])), w[0], floor), w
if __name__ == "__main__":
    ROWS = table(); S = [s for s in SHORT.values() if any(t["sys"] == s for t in ROWS) and s not in ("own1", "ownp")]; show("Secant's own order", run([t for t in ROWS if t["sys"] in S], None))
    K = [(o, f, .01) for o in (1, 3, 6) for f in (.02, .005, .001)]; J = [(s, *k) for k in K for s in S]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: got = dict(zip(J, ex.map(job, J)))
    for k in K:
        o = {}
        for s in S: o |= got[(s, *k)][0]
        show(f"own counts {k[0]}, floor {k[1]}", o)
    if "--w" in sys.argv: print({k: round(float(v), 2) for k, v in zip(["belief", *NAMES], got[("own2", 3, .005, .01)][1])})
