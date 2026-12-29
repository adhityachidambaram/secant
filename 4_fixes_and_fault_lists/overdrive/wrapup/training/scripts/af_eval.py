"""Reads what every kind of model said, builds the mix F, and compares all of them. python af_eval.py > file"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json, pickle, sys, time, warnings
from math import log
import numpy as np
import af
from af import OUT, TEST, W, causal, load, points_score, seen, soft
from odset import CONDS
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
ROWS = [t for t in load()]; key = lambda t: (t["source"], t["name"], t["cond"])
SAY = {}  # model -> key -> (belief per service, chance that nothing is wrong)
def put(m, t, p, q): SAY.setdefault(m, {})[key(t)] = (p, float(q))
for t in ROWS:
    if "empty" in t: continue
    p, names = t["p"], t["names"]; put("A Secant", t, p, 0 if names else 1)
    s = soft(points_score(t)); put("A+ points", t, s, 0 if names else 1)
    n = len(p); put("B rule", t, 0.5 ** (np.arange(n) + 1.0), 0 if t["rises"] >= log(2) else 1)
    x, _ = seen(t); put("B swing", t, soft(x), 0 if x.max() > np.log1p(3) else 1)
    L, none = causal(t); e = np.exp(np.r_[L, none] / 1.5 - max(L.max(), none) / 1.5); e /= e.sum(); put("D causal", t, e[:-1] / max(e[:-1].sum(), 1e-9), e[-1])
for m in af.NETS:
    f = OUT / f"af_{m.replace(' ', '_')}.pkl"
    if f.exists():
        got = pickle.loads(f.read_bytes()); ks = set.intersection(*(set(v) for v in got.values()))
        for t in ROWS:
            if key(t) in ks: P = [g[key(t)] for g in got.values()]; p = np.mean([a / max(a.sum(), 1e-9) for a, _ in P], 0); put(m, t, p, np.mean([b for _, b in P]))
# --- the gate: line over how the start stands out and what Secant believes; learned without the system it is used on
def gate_x(t):
    s = np.nan_to_num(t["start"][:15]); p = t["p"]; o = np.sort(p)[::-1]; return np.r_[s, o[0], o[0] - (o[1] if len(o) > 1 else 0), min(t["rises"], 6), t["speaks"], SAY["E hybrid"][key(t)][1] if "E hybrid" in SAY and key(t) in SAY["E hybrid"] else 0]
use = [t for t in ROWS if "empty" not in t and t["sys"] in TEST]; G = {}
def grp(t): return t["sys"]
def fit_gate(out, cols=slice(None)):
    L = [t for t in use if t["sys"] != out and t["source"] != "live2"]; X = np.array([gate_x(t) for t in L])[:, cols]; y = np.array([not t["healthy"] for t in L]); n = {}
    for t in L: k = (t["sys"], t["healthy"]); n[k] = n.get(k, 0) + 1
    w = np.array([min(1, n[t["sys"], t["healthy"]] / 150) / n[t["sys"], t["healthy"]] for t in L]); m = make_pipeline(StandardScaler(), LogisticRegression(C=.3)); m.fit(X, y, logisticregression__sample_weight=w / w.mean()); return m
GATE = {o: fit_gate(o) for o in TEST if any(t["sys"] == o for t in use)}
for t in use: G[key(t)] = 0.0
for o, m in GATE.items():
    S = [t for t in use if t["sys"] == o]
    for t, p in zip(S, m.predict_proba(np.array([gate_x(t) for t in S]))[:, 1]): G[key(t)] = float(p)
BAR = float(os.environ.get("BAR", .25))
for t in use: p, q = SAY["A+ points"][key(t)]; put("A+ points, gate", t, p, 0 if q < .5 and G[key(t)] >= BAR else 1)
# --- F: log beliefs added up, how much each counts learned on the other systems
PARTS = [m for m in ("A+ points", "E hybrid", "C graph", "D causal") if m in SAY]
def parts(t): return np.stack([np.log(np.maximum(SAY[m][key(t)][0], 1e-3)) for m in PARTS], 1)
def fit_mix(out):
    L = [t for t in use if t["sys"] != out and not t["healthy"] and t["y"].any() and t["source"] != "live2" and all(key(t) in SAY[m] for m in PARTS)]; n = {}
    for t in L: n[t["sys"]] = n.get(t["sys"], 0) + 1
    X = [parts(t) for t in L]; w = np.array([1 / n[t["sys"]] for t in L]); w /= w.sum(); size = np.array([len(x) for x in X]); st = np.r_[0, np.cumsum(size)[:-1]]; of = np.repeat(np.arange(len(L)), size); Z = np.concatenate(X); y = np.concatenate([t["y"] for t in L]); a = np.r_[1.0, np.zeros(len(PARTS) - 1) + .2]; m = v = np.zeros_like(a)
    for i in range(1, 300):
        z = Z @ a; e = np.exp(z - np.maximum.reduceat(z, st)[of]); p = e / np.add.reduceat(e, st)[of]; r = np.maximum(np.add.reduceat(p * y, st)[of], 1e-9); g = Z.T @ ((p - p * y / r) * w[of]); m = .9 * m + .1 * g; v = .99 * v + .01 * g * g; a = np.maximum(a - .03 * (m / (1 - .9 ** i)) / (np.sqrt(v / (1 - .99 ** i)) + 1e-8), 0)
    return a
MIX = {}
if len(PARTS) > 2:
    for o in GATE:
        MIX[o] = fit_mix(o)
        for t in use:
            if t["sys"] == o and all(key(t) in SAY[m] for m in PARTS): put("F mix", t, soft(parts(t) @ MIX[o]), 0 if SAY["A Secant"][key(t)][1] < .5 and G[key(t)] >= BAR else 1)
MODELS = [m for m in ("A Secant", "A+ points", "A+ points, gate", "B rule", "B swing", "C set", "C sequence", "C graph", "D causal", "E hybrid", "F mix") if m in SAY]
def score(m, rows):
    h = c = n = r = f = 0; conf, hit = [], []
    for t in rows:
        if "empty" in t: h += not t["healthy"]; c += t["healthy"]; continue
        if key(t) not in SAY[m]: return None
        p, q = SAY[m][key(t)]; named = q < .5
        if t["healthy"]: c += 1; f += named
        else: h += 1; g = bool(t["y"][int(np.argmax(p))]); n += g; r += g and named; conf.append(p.max()); hit.append(g)
    return dict(h=h, c=c, first=n, right=r, calm=f, conf=np.array(conf), hit=np.array(hit, float))
def ece(c, h, k=10):
    b = np.minimum((c * k).astype(int), k - 1); return sum(abs(c[b == i].mean() - h[b == i].mean()) * (b == i).mean() for i in range(k) if (b == i).any())
if __name__ == "__main__":
    print("weights of the mix", {o: a.round(2).tolist() for o, a in MIX.items()}, PARTS); S = [s for s in TEST if s in GATE]; R = {}
    print("\nWHO, whole evidence: outages with a right service first; / named and right; calm accused"); print("model".ljust(17) + " ".join(s.rjust(13) for s in S) + "   mean share first")
    for m in MODELS:
        line, sh = [], []
        for s in S:
            d = score(m, [t for t in ROWS if t["sys"] == s and t["cond"] == "whole" and t["source"] not in ("oldfinal", "practice2")])
            line.append(f"{d['first']}/{d['right']}/{d['calm']}".rjust(13) if d else "-".rjust(13)); sh.append(d["first"] / d["h"] if d and d["h"] else np.nan)
            if d: R[m, s] = {k: v for k, v in d.items() if k not in ("conf", "hit")}
        print(m.ljust(17) + " ".join(line) + f"   {np.nanmean(sh):.3f}")
    print("of".ljust(17) + " ".join(f"{R['A Secant', s]['h']}/{R['A Secant', s]['c']}".rjust(13) for s in S))
    real = [s for s in S if s not in ("own", "OB", "SS")]
    for title, SS_ in (("real systems nobody learned from (Tea Pet Soc Hot TT Bank Net IBM)", real), ("own 240", ["own"])):
        print(f"\nEVIDENCE LOST, {title}: first right (named and right, calm accused)"); print("model".ljust(17) + " ".join(c.rjust(14) for c in CONDS))
        for m in MODELS:
            line = []
            for c in CONDS:
                rows = [t for t in ROWS if t["sys"] in SS_ and t["cond"] == c and t["source"] not in ("oldfinal", "practice2", "rcaeval")]; d = score(m, rows); line.append(f"{d['first']} ({d['right']},{d['calm']})".rjust(14) if d else "-".rjust(14)); R[m, title[:4], c] = {k: v for k, v in d.items() if k not in ("conf", "hit")} if d else None
            print(m.ljust(17) + " ".join(line))
        print("of", d["h"], d["c"])
    print("\nCONFIDENCE on the real systems: Brier, calibration error; right among the surest half")
    for m in MODELS:
        o = []
        for c in ("whole", "mcar25", "mnar"):
            d = score(m, [t for t in ROWS if t["sys"] in real and t["cond"] == c and t["source"] != "rcaeval"])
            if d: k = np.argsort(-d["conf"])[:len(d["conf"]) // 2]; o.append(f"{c}: {np.mean((d['conf'] - d['hit']) ** 2):.3f} {ece(d['conf'], d['hit']):.3f} {d['hit'][k].mean():.2f}")
        print(m.ljust(17), "   ".join(o))
    pickle.dump(R, open(OUT / "af_table.pkl", "wb"))
