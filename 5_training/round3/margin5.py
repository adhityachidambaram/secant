"""Should the points overturn Secant only with a clear lead? Weights as learn5b fits them, left-out systems."""
import learn5b as B, gate5, numpy as np, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from learn5b import *
def go(j):
    s, o, f, pull = j; _, w = B.job(j); return w
def score(t, w, f): return w[0] * np.log(np.maximum(t["p"], f)) + t["x"] @ w[1:]
if __name__ == "__main__":
    ROWS = B.ROWS = table(); S = [s for s in SHORT.values() if any(t["sys"] == s for t in ROWS) and s not in ("own1", "ownp")]
    K = [(o, f, .01) for o in (1, 3) for f in (.005, .001)]; J = [(s, *k) for k in K for s in S]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: W = dict(zip(J, ex.map(go, J)))
    for k in K:
        for lead in (0, .3, .6, 1.0, 1.5):
            o = {}; tk = {}
            for t in ROWS:
                if t["sys"] in S and not t["h"]:
                    z = score(t, W[(t["sys"], *k)], k[1]); a = int(np.argmax(t["p"])); i = int(np.argmax(z)); i = i if z[i] - z[a] > lead or not t["p"].any() else a
                    r = o.setdefault((t["sys"], t["copy"]), [0, 0]); r[0] += bool(t["names"] and t["y"][i]); r[1] += 1
            show(f"own {k[0]} floor {k[1]} lead {lead}", o)
