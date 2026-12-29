"""Six kinds of model on the same outages, one whole system left out of the learning each time.
A today's Secant (round 7's order and gate)   A+ with the points   B plain rule, and the biggest swing   C network only, on the raw course of the readings: a set, a sequence and a graph network
D causal reasoning only: which single fault, passed on along who asks whom, explains what is seen   E network over Secant's signs, its belief and the causal score   F the mix chosen on the learning systems
python af.py <model>...   writes ~/data/od/af_<model>.pkl"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import json, pickle, sys, time, warnings, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import nets
from nets import Adam, Net, T, backward, cat, linear, norm, relu
from stack import belief
from odset import BACK, CH, KINDS, ON
from gate5 import NAMES, capped
warnings.filterwarnings("ignore")
OUT = Path.home() / "data/od"; F = np.float32
SRC = ("teastore", "petshop", "social", "hotel", "dejavud", "live2", "oldfinal", "practice2", "B", "A1", "A2", "IT", "rcaeval")
TEST = ("Tea", "Pet", "Soc", "Hot", "TT", "Bank", "Net", "IBM", "own", "OB", "SS")
FAM = {}
def load():
    rows = []
    for s in SRC:
        f = OUT / f"set/{s}.pkl"
        if f.exists():
            for t in pickle.loads(f.read_bytes()):
                if "empty" in t: t |= dict(nodes=["?"], y=np.zeros(1, bool)); 
                else:
                    t["p"], t["names"] = belief(t); t["few"] = capped(t["few"].astype(float)); t["big"] = t["big"].astype(F)
                    t["start"] = np.array(t["start"] if t["start"] is not None else [np.nan] * 18, float)
                rows.append(t)
    return rows
def soft(z): e = np.exp(z - z.max()); return e / e.sum()
P = json.loads((Path.home() / "work/r7code/secant_court/points.json").read_text()); W = np.array([P["points"].get(n, 0) for n in NAMES]); NEWS = NAMES.index("its lines tell something new")
def points_score(t): return (P["belief"] + P["belief with news in the lines"] * (t["few"][:, NEWS] > 0).any()) * np.log(np.maximum(t["p"], .005)) + t["few"] @ W
# --- D: one fault, passed on to those who ask, explains what is seen
def seen(t):
    s = np.abs(t["seq"].astype(float)); own = s[:, :, BACK:].mean(2); past = s[:, :, :BACK]; w = past[:, :, BACK // 2:].reshape(len(s), CH, 2, -1).mean(3).max(2) if BACK >= 4 else 0
    return np.maximum(own - w, 0).max(1), own
def causal(t, lam=.75, leak=.12):
    x, own = seen(t); a = 1 - np.exp(-x / 1.2); n = len(a); D = np.full((n, n), np.inf); np.fill_diagonal(D, 0)
    e = t["edges"]
    if len(e): D[e[:, 0], e[:, 1]] = 1  # asker, asked: trouble in the asked one reaches the asker
    for _ in range(4 if len(e) else 0): D = np.minimum(D, (D[:, :, None] + D[None]).min(1)) if n <= 80 else D
    q = np.where(np.isfinite(D), np.maximum(.95 * lam ** np.where(np.isfinite(D), D, 0), leak), leak); L = (a[:, None] * np.log(q) + (1 - a[:, None]) * np.log(1 - q)).sum(0); none = (a * np.log(leak) + (1 - a) * np.log(1 - leak)).sum()
    return L, none
# --- networks
class Seq(Net):
    """the same small filters slide over the course of every service's readings before the services are compared"""
    def __init__(self, channels, width=32, rounds=0, seed=0, filters=24, span=5, extra=0, **k):
        super().__init__(filters * 3 + extra, width, rounds, seed, **k); r = np.random.default_rng(seed + 9); self.c, self.f, self.sp, self.extra = channels, filters, span, extra
        self.w["conv.w"], self.w["conv.b"] = T((r.standard_normal((channels * span, filters)) / (channels * span) ** .5).astype(F)), T(np.zeros(filters, F))
    def scores(self, b, r=None):
        n = b.n; S = b.x[:, :self.c * (BACK + ON)].reshape(n, self.c, BACK + ON); L = BACK + ON - self.sp + 1
        win = np.lib.stride_tricks.sliding_window_view(S, self.sp, axis=2).transpose(0, 2, 1, 3).reshape(n * L, self.c * self.sp); h = relu(linear(T(win.astype(F)), self.w["conv.w"], self.w["conv.b"]))
        cut = BACK - self.sp + 1; hv = h.v.reshape(n, L, self.f); a, z = hv[:, :cut].mean(1), hv[:, cut:].mean(1); top = hv[:, cut:].max(1); hit = hv[:, cut:] == top[:, None]; hit = hit / np.maximum(hit.sum(1, keepdims=True), 1)
        def f(g):
            back = np.zeros_like(hv); q = self.f; back[:, :cut] += g[:, None, :q] / cut; back[:, cut:] += g[:, None, q:2 * q] / (L - cut) + g[:, None, 2 * q:3 * q] * hit; h.add(back.reshape(n * L, q).astype(F))
        pooled = T(np.concatenate([a, z, top], 1).astype(F), (h,), f); keep = b.x; b.x = None
        first = pooled if not self.extra else cat([pooled, T(keep[:, self.c * (BACK + ON):])])
        try: return self.rest(first, b, r)
        finally: b.x = keep
    def rest(self, x, b, r):
        w, s = self.w, self.shape; from nets import most, mean, plus, take; h = self.step("in", x, r); whole = lambda h: [take(most(h, b.all, b.of, b.k), b.of), take(mean(h, b.all, b.of, b.k), b.of)]
        for i in range(s["rounds"]):
            parts = [h, most(h, *b.asks, b.n), mean(h, *b.asks, b.n), most(h, *b.asked, b.n), mean(h, *b.asked, b.n), *whole(h)]; h = plus(h, self.step(f"r{i}", cat(parts), r))
        h = plus(h, self.step("mix", cat([h, *whole(h)]), r)); z = linear(h, w["out.w"], w["out.b"])
        if s["prior"]: z = plus(z, linear(T(b.prior), w["prior"], w["prior.b"]))
        return z, linear(relu(linear(cat([most(h, b.all, b.of, b.k), mean(h, b.all, b.of, b.k)]), w["none.w"], w["none.b"])), w["none2.w"], w["none2.b"])
def raw(t): return t["seq"].reshape(len(t["nodes"]), -1).astype(F)
def signs(t):
    L, none = causal(t); L = np.clip(L - L.max(), -20, 0); st = np.nan_to_num(t["start"]); return np.c_[t["big"], t["few"], L, np.full(len(L), none - causal_max(t)), np.log(np.maximum(t["p"], .005)), t["p"] == t["p"].max(), np.tile(st, (len(L), 1))].astype(F)
def causal_max(t): return causal(t)[0].max()
NETS = {"C set": dict(x=raw, make=lambda n, s: Net(n, 40, 0, s, .15), steps=1400), "C sequence": dict(x=raw, make=lambda n, s: Seq(CH, 32, 0, s, p=.15), steps=900, wide=True), "C graph": dict(x=raw, make=lambda n, s: Seq(CH, 32, 2, s, p=.15), steps=800, wide=True),
        "E hybrid": dict(x=signs, make=lambda n, s: Net(n, 40, 1, s, .15, prior=True), steps=1200, prior=points_score)}
def fam(t): return t["sys"]
def learnable(rows, out):
    r = np.random.default_rng(3); L = [t for t in rows if t["sys"] != out and "empty" not in t and not (out == "own" and t["sys"] == "own") and t["source"] != "live2"]; n = {}
    for t in L: k = (t["sys"], t["healthy"]); n[k] = n.get(k, 0) + 1
    w = np.array([min(1, n[t["sys"], t["healthy"]] / 150) * (.5 if t["healthy"] else 1) * (2 if t["cond"] == "whole" else 1) / n[t["sys"], t["healthy"]] for t in L]); return L, w / w.sum()
def job(j):
    name, out, seed = j; c = NETS[name]; L, w = learnable(ROWS, out); test = [t for t in ROWS if t["sys"] == out and "empty" not in t]; a = time.time(); r = np.random.default_rng(seed)
    X = [c["x"](t) for t in L]; smp = np.concatenate([X[i] for i in r.choice(len(X), min(1500, len(X)), p=w)]); mid, sc = (np.zeros(smp.shape[1]), np.ones(smp.shape[1])) if c.get("wide") else (smp.mean(0), np.maximum(smp.std(0), .1)); mid, sc = mid.astype(F), sc.astype(F); use = np.arange(len(mid))
    def pack(ts, xs):
        o = []
        for t, x in zip(ts, xs):
            n = len(x); k = np.arange(n)
            if n > 40 and ts is not test: k = np.r_[np.flatnonzero(t["y"]), r.choice(np.flatnonzero(~t["y"]), 38, replace=False)]; k = np.sort(k)
            e = t["edges"]; m = -np.ones(n, int); m[k] = np.arange(len(k)); e = m[e] if len(e) else e.reshape(-1, 2); e = e[(e >= 0).all(1)] if len(e) else np.zeros((0, 2), int)
            d = dict(nodes=k, x=x[k], y=t["y"][k], healthy=t["healthy"], edges=e)
            if "prior" in c: z = c["prior"](t); d["prior"] = (z - z.max())[k]
            o.append(d)
        return nets.Batch(o, use, mid, sc)
    net = c["make"](X[0].shape[1], seed); opt = Adam(net.w, 3e-3, 3e-3); steps = c["steps"]
    for s in range(steps):
        i = r.choice(len(L), 24, p=w); backward(net.loss(pack([L[k] for k in i], [X[k] for k in i]), r)); opt.step(3e-3 * min(1, (s + 1) / 50) * (.5 + .5 * np.cos(np.pi * s / steps)))
    took = time.time() - a; out_ = {}; a = time.time()
    for i in range(0, len(test), 64):
        part = test[i:i + 64]; b = pack(part, [c["x"](t) for t in part]) if False else None
        o = [dict(nodes=np.arange(len(t["nodes"])), x=c["x"](t), y=t["y"], healthy=t["healthy"], edges=t["edges"] if len(t["edges"]) else np.zeros((0, 2), int), **({"prior": (lambda z: z - z.max())(c["prior"](t))} if "prior" in c else {})) for t in part]; b = nets.Batch(o, use, mid, sc); p, q = net.beliefs(b)
        for k, t in enumerate(part): out_[t["source"], t["name"], t["cond"]] = (p[b.start[k]:b.start[k + 1]], float(q[k]))
    return name, out, seed, out_, took, (time.time() - a) / max(len(test), 1), sum(t.v.size for t in net.w.values())
if __name__ == "__main__":
    ROWS = load(); print(len(ROWS), "tables", flush=True); names = sys.argv[1].split(","); seeds = range(int(os.environ.get("SEEDS", 1))); only = os.environ.get("OUTS", ",".join(TEST)).split(",")
    J = [(n, o, s) for n in names for o in only for s in seeds if any(t["sys"] == o for t in ROWS)]; got = {}
    with ProcessPoolExecutor(int(os.environ.get("WORKERS", 4)), mp_context=mp.get_context("fork")) as ex:
        for n, o, s, r, a, b, size in ex.map(job, J):
            got.setdefault(n, {}).setdefault(s, {}).update(r); w = [t for t in ROWS if t["sys"] == o and t["cond"] == "whole" and "empty" not in t]; h = [t for t in w if not t["healthy"]]; right = sum(bool(t["y"][int(np.argmax(r[t["source"], t["name"], "whole"][0]))]) for t in h); calm = [t for t in w if t["healthy"]]
            print(f"{n:11} without {o:5} first right {right}/{len(h)}  calm accused {sum(r[t['source'], t['name'], 'whole'][1] < .5 for t in calm)}/{len(calm)}  outages missed {sum(r[t['source'], t['name'], 'whole'][1] >= .5 for t in h)}  learned in {a:.0f} s, {1000 * b:.1f} ms each, {size} weights", flush=True)
    for n in names: (OUT / f"af_{n.replace(' ', '_')}.pkl").write_bytes(pickle.dumps(got[n], 5))
