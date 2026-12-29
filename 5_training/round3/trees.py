"""The strong simple models: a linear one over all the numbers, boosted trees and random trees, each seeing the same table as the networks, with what the other services show beside it."""
from __future__ import annotations

import argparse
import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import pickle
import time
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier

from judge import S, line, mark, score, tables
from train import Mix


def wide(t: dict) -> np.ndarray:
    """A service's own numbers, how far they lie from the highest of the others, and the highest among those it asks and those that ask it."""
    x = t["x"].astype(np.float32)
    n = len(x)
    order = np.argsort(-x, 0)
    first, second = np.take_along_axis(x, order[:1], 0), np.take_along_axis(x, order[1:2], 0)
    others = np.where(np.arange(n)[:, None] == order[0], second, first)
    down, up = np.zeros_like(x), np.zeros_like(x)
    for a, b in t["edges"]:
        down[a] = np.maximum(down[a], x[b])
        up[b] = np.maximum(up[b], x[a])
    return np.concatenate([x, x - others, down[:, S:], up[:, S:]], 1)


def answers(models: list, rows: list[dict]) -> list[tuple[np.ndarray, float]]:
    out, size = [], np.cumsum([0, *(len(t["nodes"]) for t in rows)])
    x = np.concatenate([wide(t) for t in rows])
    p = np.mean([m.predict_proba(x)[:, 1] for m in models], 0)
    odds = np.clip(p, 1e-5, 1 - 1e-5) / (1 - np.clip(p, 1e-5, 1 - 1e-5))
    for a, b in zip(size, size[1:]):
        o = odds[a:b]
        out.append((o / (1 + o.sum()), float(1 / (1 + o.sum()))))
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--kind", default="boosted")
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--n", type=int, default=25000)
    a.add_argument("--leaves", type=int, default=31)
    a.add_argument("--threads", type=int, default=1)
    x = a.parse_args()
    learn, choose = tables("sim", "own", "rcaeval", side="learn"), tables("own", "rcaeval", side="choose")
    r, start = np.random.default_rng(x.seed), time.time()
    rows = Mix(learn, r, 1.0).draw(x.n)
    big, y = np.concatenate([wide(t) for t in rows]), np.concatenate([t["y"] for t in rows]).astype(int)
    if x.kind == "boosted":
        m = HistGradientBoostingClassifier(max_iter=400, learning_rate=0.06, max_leaf_nodes=x.leaves, l2_regularization=1.0, min_samples_leaf=40, max_features=0.3, random_state=x.seed, early_stopping=False)
    else:
        m = ExtraTreesClassifier(300, min_samples_leaf=3, max_features=0.15, n_jobs=x.threads, random_state=x.seed)
    m.fit(big, y)
    out = mark(choose, answers([m], choose))
    print(x.kind, x.seed, f"right {score(out):.4f} first {score(out, 'first'):.4f} {time.time() - start:.0f}s\n", line(out))
    (Path.home() / "data/runs").mkdir(exist_ok=True)
    (Path.home() / f"data/runs/{x.kind}_{x.leaves}_{x.seed}.pkl").write_bytes(pickle.dumps(m))
