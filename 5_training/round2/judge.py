"""Loads the tables and marks answers. The same marks for every method: today's weights, the plain rule, trees and networks."""
from __future__ import annotations

import pickle
from collections import defaultdict
from math import log
from pathlib import Path

import numpy as np

import data  # noqa: F401
from secant_court.signs import NAMES as SIGNS
from secant_court.signs import weights

TABLES = Path.home() / "data/tables2"
S = len(SIGNS)
TODAY = np.array(weights())


def tables(*names: str, side: str | None = None) -> list[dict]:
    found = []
    for name in names:
        for f in sorted(TABLES.glob(f"{name}*_*.pkl")):
            found += [t for t in pickle.loads(f.read_bytes()) if side in (None, t["side"])]
    return found


def by_weights(t: dict, w: np.ndarray) -> tuple[np.ndarray, float]:
    """As telemetry.order and where.look do it: the weights where something speaks, the rule elsewhere; a name only for more than half of the belief or a reading that doubled."""
    n, p = len(t["nodes"]), np.zeros(len(t["nodes"]))
    k = t["known"]
    if not k:
        return p, 1.0
    if t["speaks"]:
        z = t["x"][:k, :S].astype(float) @ w
        e = np.exp(z - z.max())
        p[:k] = e / e.sum()
    else:
        p[:k] = 0.5 ** np.arange(1, k + 1)
    if p.max() > 0.5 or t["rises"] >= log(2):
        return p, 0.0
    return p, 1.0


def by_rule(t: dict) -> tuple[np.ndarray, float]:
    p, k = np.zeros(len(t["nodes"])), t["known"]
    p[:k] = 0.5 ** np.arange(1, k + 1)
    return p, 0.0 if t["rises"] >= log(2) else 1.0


GROUPS = {
    "new kinds": lambda t: t["source"] == "drawn" and not t["healthy"] and t["kept"],
    "known kinds": lambda t: t["source"] == "drawn" and not t["healthy"] and not t["kept"],
    "train ticket": lambda t: t["source"] == "rcaeval" and not t["healthy"],
    "kit": lambda t: t["source"] == "kit" and not t["healthy"],
    "teastore": lambda t: t["source"] == "teastore" and not t["healthy"],
    "old final": lambda t: t["source"] == "oldfinal" and not t["healthy"],
    "healthy": lambda t: t["healthy"] and t["source"] in ("drawn", "kit"),
    "healthy final": lambda t: t["healthy"] and t["source"] == "oldfinal",
    "calm shop": lambda t: t["healthy"] and t["source"] == "teastore",
    "calm ticket": lambda t: t["healthy"] and t["source"] == "rcaeval",
}


def mark(rows: list[dict], answers: list[tuple[np.ndarray, float]], bar: float = 1.0) -> dict:
    """bar: a service is named when its belief is more than bar times the belief in nobody."""
    from split import KEPT_KINDS
    out = defaultdict(lambda: defaultdict(list))
    for t, (p, q) in zip(rows, answers):
        t["kept"] = t["kind"] in KEPT_KINDS
        top = int(np.argmax(p))
        named = p[top] > bar * q
        for g, fits in GROUPS.items():
            if fits(t):
                copy = t["copy"]
                o = out[g, copy]
                o["first"].append(bool(t["y"][top]) if not t["healthy"] else False)
                o["third"].append(bool(t["y"][np.argsort(-p)[:3]].any()))
                o["right"].append((not named) if t["healthy"] else bool(named and t["y"][top]))
                o["wrong"].append(bool(named and not t["y"][top]))
                o["belief"].append(float(p[top]))
                o["group"].append(t["group"])
    return out


def line(out: dict, what: str = "right") -> str:
    return " ".join(f"{g}/{c.replace('thin ', '').replace('whole', '1').replace('damaged', 'dmg')} {np.mean(o[what]):.3f}" for (g, c), o in sorted(out.items(), key=lambda x: (list(GROUPS).index(x[0][0]), x[0][1])))


def score(out: dict, what: str = "right") -> float:
    """One number to choose by: every group counts the same, and within it the whole evidence as much as all the thinner copies together."""
    parts = defaultdict(dict)
    for (g, c), o in out.items():
        parts[g][c] = np.mean(o[what])
    if what != "right":
        parts.pop("healthy", None)
        [parts.pop(g, None) for g in ("calm ticket", "calm shop", "healthy final")]
    return float(np.mean([0.5 * p["whole"] + 0.5 * np.mean([v for c, v in p.items() if c != "whole"]) for p in parts.values()]))
