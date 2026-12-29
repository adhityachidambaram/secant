"""After the frozen version lost on the older cases: which repair keeps the gain on left-out real systems and loses nothing on the older cases? The older cases and the opened test systems are never learned from.
Learning as in final_fit5 (own counts 2, floor .005, pull .01), one system left out each time."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import sys, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import gate5
from gate5 import HAND, NAMES, table
from learn5 import fam
LINES = NAMES.index("new trouble in its lines"); NEWS = NAMES.index("its lines tell something new")
def prepare(t, how):
    x = t["x"].copy(); p = np.log(np.maximum(t["p"], .005)); said = x[:, NEWS if "news" in how else LINES].max() > 0; x[:, NEWS] = 0
    if "nostop" in how: x[:, NAMES.index("its readings stopped")] = 0
    cols = [p, p * said if "lines" in how else p * 0, x]
    return np.column_stack(cols)
def fit(rows, how, pull=.01, own=2, steps=250):
    rows = [t for t in rows if not t["h"] and t["y"].any() and t["names"]]; n = {}
    for t in rows: n[fam(t["sys"]), t["copy"]] = n.get((fam(t["sys"]), t["copy"]), 0) + 1
    X = np.concatenate([prepare(t, how) for t in rows]); y = np.concatenate([t["y"] for t in rows]); L = np.array([len(t["y"]) for t in rows]); st = np.r_[0, np.cumsum(L)]; of = np.repeat(np.arange(len(rows)), L)
    W = np.array([(1 if t["copy"] == "whol" else .5) * (own if fam(t["sys"]) == "own" else 1) / n[fam(t["sys"]), t["copy"]] for t in rows]); W /= W.sum()
    c = np.r_[1.0, 0.3, [HAND[k] for k in NAMES]]; w = c.copy(); m = q = np.zeros_like(w)
    for i in range(1, steps + 1):
        z = X @ w; e = np.exp(z - np.maximum.reduceat(z, st[:-1])[of]); p = e / np.add.reduceat(e, st[:-1])[of]; r = np.add.reduceat(p * y, st[:-1])[of]
        g = X.T @ ((p - p * y / np.maximum(r, 1e-12)) * W[of]) + pull * (w - c); m = .9 * m + .1 * g; q = .99 * q + .01 * g * g
        w = np.maximum(w - .04 * (m / (1 - .9 ** i)) / (np.sqrt(q / (1 - .99 ** i)) + 1e-8), 0)
    return w
def job(j):
    s, how = j; w = fit([t for t in ROWS if fam(t["sys"]) not in (fam(s), "old") and t["sys"] != "own2"], how); o = {}
    for t in ROWS:
        if t["sys"] == s and not t["h"] and t["y"].any():
            k = o.setdefault(t["copy"], [0, 0, 0, 0]); a, b = bool(t["y"][int(np.argmax(t["p"]))]), bool(t["y"][int(np.argmax(prepare(t, how) @ w))]); k[0] += a; k[1] += b; k[2] += b and not a; k[3] += a and not b
    return o, w
if __name__ == "__main__":
    ROWS = table(); S = ["Hot", "Pet", "Soc", "Tea", "TkD", "own2", "old"]; H = sys.argv[1:] or ["", "nostop", "lines", "nostop lines"]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: got = dict(zip([(s, h) for h in H for s in S], ex.map(job, [(s, h) for h in H for s in S])))
    for h in H:
        print(f"{h or 'bars only':14}", "  ".join(f"{s} {got[s, h][0]['whol'][0]}->{got[s, h][0]['whol'][1]} (+{got[s, h][0]['whol'][2]} -{got[s, h][0]['whol'][3]}) thin {got[s, h][0]['thin'][0]}->{got[s, h][0]['thin'][1]}" for s in S), "| belief", got["old", h][1][:2].round(2), flush=True)
