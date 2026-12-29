"""Trees and a small network over the very same signs, one system left out each time."""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1"); os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, warnings, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from learn5 import fam
from gate5 import NAMES, SHORT, run, show, table
warnings.filterwarnings("ignore")
def wide(t):
    x = np.c_[np.log(np.maximum(t["p"], .005)), t["x"]]; return np.c_[x, x - x.max(0)]
def job(j):
    s, how = j; r = np.random.default_rng(1)
    rows = [t for t in ROWS if t["sys"] != "own2" and (fam(t["sys"]) != fam(s) or s == "own2") and not t["h"] and t["y"].any()]; n = {}
    for t in rows: n[fam(t["sys"])] = n.get(fam(t["sys"]), 0) + 1
    # of a big system's hundreds of innocent services thirty are enough
    X, y, w = [], [], []
    for t in rows:
        x = wide(t); k = np.where(t["y"])[0]; o = np.where(~t["y"])[0]; o = r.choice(o, min(len(o), 30), replace=False); i = np.r_[k, o]; X.append(x[i]); y.append(t["y"][i]); w.append(np.full(len(i), (3 if fam(t["sys"]) == "own" else 1) / n[fam(t["sys"])]))
    X, y, w = np.concatenate(X), np.concatenate(y), np.concatenate(w)
    if how == "trees":
        from sklearn.ensemble import HistGradientBoostingClassifier as G
        m = G(max_iter=120, learning_rate=.06, max_leaf_nodes=10, min_samples_leaf=30, l2_regularization=5, random_state=0).fit(X, y, sample_weight=w / w.mean()); f = lambda t: m.predict_proba(wide(t))[:, 1]
    else:
        from sklearn.neural_network import MLPClassifier
        mu, sd = X.mean(0), np.maximum(X.std(0), .05); i = r.choice(len(y), min(60000, 3 * len(y)), p=w / w.sum()); m = MLPClassifier((24, 12), alpha=1e-2, max_iter=12, random_state=0, early_stopping=False).fit((X[i] - mu) / sd, y[i]); f = lambda t: m.predict_proba((wide(t) - mu) / sd)[:, 1]
    out = {}
    for t in ROWS:
        if t["sys"] == s and not t["h"]:
            k = out.setdefault((s, t["copy"]), [0, 0]); k[0] += bool(t["names"] and t["y"][int(np.argmax(f(t)))]); k[1] += 1
    return out
if __name__ == "__main__":
    ROWS = table(); S = [s for s in SHORT.values() if any(t["sys"] == s for t in ROWS) and s not in ("own1", "ownp")]; J = [(s, h) for h in ("trees", "network") for s in S]
    with ProcessPoolExecutor(4, mp_context=mp.get_context("fork")) as ex: got = dict(zip(J, ex.map(job, J)))
    for h in ("trees", "network"):
        o = {}
        for s in S: o |= got[s, h]
        show(h, o)
