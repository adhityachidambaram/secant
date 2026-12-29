"""Today's weights, the plain rule, and today's method fitted again on the learning side only."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from judge import S, TODAY, by_rule, by_weights, line, mark, score, tables
import train_ranker as tr


def refit(rows: list[dict], strength: float = 0.002) -> np.ndarray:
    """The loss of train_ranker.fit: the share of belief at the faulty service, a source counts by the square root of its size, and learning starts at what the signs mean."""
    begin = np.array([tr.MEANING.get(n, tr.TODAY.get(n, 0.0) if hasattr(tr, "TODAY") else 0.0) for n in tr.NAMES])
    rows = [t for t in rows if t["speaks"] and not t["healthy"] and t["y"][:t["known"]].any()]
    size = defaultdict(int)
    for t in rows:
        size[t["source"]] += 1
    c = np.array([(3.0 if t["source"] != "rcaeval" else 1.0) / size[t["source"]] ** 0.5 for t in rows])
    c /= c.sum()
    x = np.concatenate([t["x"][:t["known"], :S] for t in rows]).astype(float)
    y = np.concatenate([t["y"][:t["known"]] for t in rows]).astype(float)
    k = [t["known"] for t in rows]
    start, of = np.concatenate([[0], np.cumsum(k)])[:-1], np.repeat(np.arange(len(k)), k)

    def loss(w):
        z = x @ w
        p = np.exp(z - np.maximum.reduceat(z, start)[of])
        p /= np.add.reduceat(p, start)[of]
        inside = np.maximum(np.add.reduceat(p * y, start), 1e-12)
        return strength * (w - begin) @ (w - begin) - c @ np.log(inside), 2 * strength * (w - begin) - x.T @ (c[of] * (p * y / inside[of] - p))
    return minimize(loss, begin.copy(), jac=True, method="L-BFGS-B", options=dict(maxiter=400)).x


if __name__ == "__main__":
    learn, choose = tables("own", "rcaeval", side="learn"), tables("own", "rcaeval", side="choose")
    print(len(learn), len(choose))
    w = refit([t for t in learn if t["copy"] == "whole"])
    w2 = refit(learn)
    (Path.home() / "data/refit.json").write_text(json.dumps(list(map(float, w))))
    (Path.home() / "data/refit_all_copies.json").write_text(json.dumps(list(map(float, w2))))
    for name, f in (("rule", by_rule), ("today (has seen these)", lambda t: by_weights(t, TODAY)), ("today, learning side only", lambda t: by_weights(t, w)), ("same, with thinned copies", lambda t: by_weights(t, w2))):
        out = mark(choose, [f(t) for t in choose])
        print(f"{name}: right {score(out):.4f} first {score(out, 'first'):.4f}\n   ", line(out), "\n   wrong", line(out, "wrong"))
