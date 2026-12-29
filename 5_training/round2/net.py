"""A small network that weighs what the evidence shows of every service, all services at once, and says where the fault sits or that nobody shows one.

It reads the signs of signs.py and the numbers of soft.py, which still mean something where little evidence is left. Every service hears from those it
asks and those that ask it, and from the whole system. No name, no order and no number of services goes into it, so it reads a system it has never met
like any other. The numbers in net.npz are learned by SECANT_RESEARCH/network/train.py; what it learned from, and what was kept aside, is in
SECANT_RESEARCH/network/SPLIT.md. SECANT_PLACES=signs goes back to the weights of signs.json."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from math import exp, log
from pathlib import Path

import numpy as np

FILE = Path(__file__).with_name("net.npz")


def on() -> bool:
    return os.environ.get("SECANT_PLACES", "network") != "signs" and FILE.exists()


class _Net:
    def __init__(self, w: dict[str, np.ndarray], rounds: int):
        self.w, self.rounds = w, rounds

    def step(self, name: str, x: np.ndarray) -> np.ndarray:
        w = self.w
        z = x @ w[name + ".w"] + w[name + ".b"]
        m = z.mean(1, keepdims=True)
        z = (z - m) / np.sqrt(((z - m) ** 2).mean(1, keepdims=True) + 1e-5) * w[name + ".s"] + w[name + ".m"]
        return np.where(z > 0, z, 0.01 * z)

    def scores(self, x: np.ndarray, asks: list[list[int]], asked: list[list[int]]) -> tuple[np.ndarray, float]:
        w, n = self.w, len(x)

        def near(h: np.ndarray, rows: list[list[int]]) -> list[np.ndarray]:
            nothing = np.zeros(h.shape[1], h.dtype)
            return [np.stack([h[r].max(0) if r else nothing for r in rows]), np.stack([h[r].mean(0) if r else nothing for r in rows])]
        whole = lambda h: [np.broadcast_to(h.max(0), h.shape), np.broadcast_to(h.mean(0), h.shape)]
        h = self.step("in", x)
        for i in range(self.rounds):
            h = h + self.step(f"r{i}", np.concatenate([h, *near(h, asks), *near(h, asked), *whole(h)], 1))
        h = h + self.step("mix", np.concatenate([h, *whole(h)], 1))
        z = (h @ w["out.w"] + w["out.b"])[:, 0]
        q = np.concatenate([h.max(0), h.mean(0)])[None] @ w["none.w"] + w["none.b"]
        return z.reshape(n), float((np.where(q > 0, q, 0.01 * q) @ w["none2.w"] + w["none2.b"])[0, 0])


@lru_cache(maxsize=1)
def _model() -> tuple[dict, list[_Net], dict[str, np.ndarray]]:
    with np.load(FILE, allow_pickle=False) as f:
        about, held = json.loads(str(f["about"])), {k: f[k].astype(np.float32) for k in f.files if k != "about"}
    nets = [_Net({k.split(" ", 1)[1]: v for k, v in held.items() if k.startswith(f"{i} ")}, about["rounds"][i]) for i in range(len(about["rounds"]))]
    return about, nets, held


def beliefs(rows: dict[str, list[float]], asks: dict[str, list[str]]) -> tuple[dict[str, float], float]:
    """How the belief is shared out among the services of one incident, and how much of it goes to nobody."""
    about, nets, held = _model()
    names = list(rows)
    at = {n: i for i, n in enumerate(names)}
    x = np.clip((np.array([rows[n] for n in names], np.float32) - held["mid"]) / held["scale"], -8, 8)
    out, back = [sorted({at[b] for b in asks.get(n, ()) if b in at}) for n in names], [[] for _ in names]
    for a, found in enumerate(out):
        for b in found:
            back[b].append(a)
    total = np.zeros(len(names) + 1)
    for net in nets:
        z, q = net.scores(x, out, back)
        every = np.append(z, q).astype(float)
        e = np.exp(every - every.max())
        total += e / e.sum()
    total = np.maximum(total / len(nets), 1e-9) ** (1 / about["heat"])  # heat: how much its belief is spread out, so that it is right as often as it says
    total /= total.sum()
    return {n: float(p) for n, p in zip(names, total)}, float(total[-1])


def names_from() -> float:
    """A service is named from so many times the belief that nobody holds a fault."""
    return _model()[0]["names_from"]


def sure_from() -> float:
    return _model()[0]["sure_from"]
