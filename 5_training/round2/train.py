"""Trains one network and marks it on the choosing side as it goes.

python train.py --name set48 --rounds 0 --width 48 --seed 1 [--use all|signs|soft] [--prior] [--sims 1.0] [--steps 6000] [--both]"""
from __future__ import annotations

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

import numpy as np

from features import COLUMNS
from judge import S, TODAY, line, mark, score, tables
from nets import Adam, Batch, Net, backward

RUNS = Path.home() / "data/runs2"
ALL = ("sim", "own", "rcaeval", "practice2", "teastore", "oldfinal")
POOL = {"simulated": "sim", "rcaeval": "rca", "practice2": "new", "teastore": "shop", "oldfinal": "old"}


ROUND2 = {f"{g} {w}" for g in ("held", "again") for w in ("ratio", "strength", "last")} | {"asked less by its askers", "asked less, strength", "its askers still come", "askers without it fail", "askers without it are slower", "came from nowhere", "comes with failures", "load against its askers", "load against the rest", "only its container is seen", "such services", "pace"}


def columns(use: str, n: int) -> np.ndarray:
    return dict(all=np.arange(n), signs=np.arange(S), soft=np.arange(S, n), round1=np.array([i for i, c in enumerate(COLUMNS) if c not in ROUND2]))[use]


class Mix:
    """Draws outages: first the source, then the outage, then one of its copies, so that neither a large source nor an outage with many copies rules the learning."""

    def __init__(self, rows: list[dict], r, sims: float):
        self.r, by = r, defaultdict(lambda: defaultdict(list))
        for t in rows:
            by[POOL.get(t["source"], "own")][t["group"]].append(t)
        self.pools = {k: list(v.values()) for k, v in by.items()}
        share = {"sim": 0.45 * sims, "own": 0.4, "rca": 0.15, "new": 0.12, "shop": 0.08, "old": 0.1}
        self.names = [k for k in share if k in self.pools and share[k] > 0]
        self.share = np.array([share[k] for k in self.names]) / sum(share[k] for k in self.names)

    def draw(self, n: int) -> list[dict]:
        out = []
        for k, m in zip(self.names, self.r.multinomial(n, self.share)):
            for i in self.r.integers(0, len(self.pools[k]), m):
                copies = self.pools[k][i]
                out.append(copies[0] if self.r.random() < 0.35 else copies[self.r.integers(0, len(copies))])
        return out


def answers(nets: list[Net], rows: list[dict], use, mid, scale, size: int = 256) -> list[tuple[np.ndarray, float]]:
    out = []
    for i in range(0, len(rows), size):
        b = Batch(rows[i:i + size], use, mid, scale)
        got = [net.beliefs(b) for net in nets]
        p, q = np.mean([g[0] for g in got], 0), np.mean([g[1] for g in got], 0)
        out += [(p[a:e], float(q[j])) for j, (a, e) in enumerate(zip(b.start, b.start[1:]))]
    return out


def give_prior(rows: list[dict], w: np.ndarray) -> None:
    for t in rows:
        z = np.zeros(len(t["nodes"]))
        k = t["known"]
        if k:
            z[:k] = t["x"][:k, :S].astype(float) @ w
            z -= z.max()
            z[k:] = -4.0
        t["prior"] = np.clip(z, -8, 0)


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--name", required=True)
    a.add_argument("--rounds", type=int, default=0)
    a.add_argument("--width", type=int, default=48)
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--use", default="all")
    a.add_argument("--prior", action="store_true")
    a.add_argument("--plain", action="store_true", help="no look at the other services")
    a.add_argument("--sims", type=float, default=1.0)
    a.add_argument("--steps", type=int, default=6000)
    a.add_argument("--batch", type=int, default=64)
    a.add_argument("--rate", type=float, default=2e-3)
    a.add_argument("--drop", type=float, default=0.1)
    a.add_argument("--calm", type=float, default=1.0, help="how much a healthy system weighs against an outage")
    a.add_argument("--both", action="store_true", help="the last fit: learn from the choosing side as well, and mark nothing")
    a.add_argument("--prior-weights", type=Path)
    x = a.parse_args()
    learn = tables(*ALL, side=None if x.both else "learn")
    if not x.sims:
        learn = [t for t in learn if t["source"] != "simulated"]
    choose = [] if x.both else tables(*ALL[1:], side="choose")
    for t in learn:
        t["weight"] = x.calm if t["healthy"] else 1.0
    r = np.random.default_rng(x.seed)
    use = columns(x.use, learn[0]["x"].shape[1])
    fixed = np.random.default_rng(0)  # the same middle and scale for every seed, so that several networks can share one file
    some = np.concatenate([learn[i]["x"][:, use] for i in fixed.integers(0, len(learn), 6000)]).astype(np.float32)
    mid, scale = some.mean(0), np.maximum(some.std(0), 0.05)
    if x.prior:
        w = np.array(json.loads(x.prior_weights.read_text())) if x.prior_weights else TODAY
        give_prior(learn, w)
        give_prior(choose, w)
    net = Net(len(use), x.width, x.rounds, x.seed, x.drop, not x.plain, x.prior)
    adam, mix, start, seen = Adam(net.w, x.rate), Mix(learn, r, x.sims), time.time(), []
    log = []
    for step in range(1, x.steps + 1):
        b = Batch(mix.draw(x.batch), use, mid, scale)
        loss = net.loss(b, r)
        backward(loss)
        adam.step(x.rate * min(1, step / 200) * 0.5 * (1 + np.cos(np.pi * step / x.steps)) + 1e-6)
        seen.append(float(loss.v))
        if choose and (step % 1500 == 0 or step == x.steps):
            out = mark(choose, answers([net], choose, use, mid, scale))
            log.append((step, round(float(np.mean(seen[-500:])), 4), round(score(out), 4), round(score(out, "first"), 4)))
            print(x.name, x.seed, *log[-1], f"{time.time() - start:.0f}s", flush=True)
    if choose:
        print(x.name, x.seed, "RIGHT", line(out), flush=True)
    RUNS.mkdir(parents=True, exist_ok=True)
    np.savez(RUNS / f"{x.name}_{x.seed}{'_both' if x.both else ''}.npz", shape=json.dumps(net.shape), use=use, mid=mid, scale=scale, log=json.dumps(log), args=json.dumps(vars(x), default=str), **{"w " + k: v for k, v in net.numbers().items()})


if __name__ == "__main__":
    main()
