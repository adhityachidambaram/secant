"""Puts trained networks into the one file that Secant reads, with what turns belief into an answer. Those three numbers are chosen on the choosing side, with networks that never learned from it.

python export.py --choose-with a_1 a_2 ... --ship b_1_both b_2_both ... --out ../repo/secant_court/net.npz"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from judge import line, mark, score, tables
from nets import Net
from train import ALL, RUNS, answers


def load(name: str) -> tuple[Net, dict]:
    f = np.load(RUNS / f"{name}.npz", allow_pickle=False)
    shape = json.loads(str(f["shape"]))
    net = Net(shape["columns"], shape["width"], shape["rounds"], 0, 0.0, shape["context"], shape["prior"])
    for k, t in net.w.items():
        t.v = f["w " + k]
    return net, f


def heated(got: list[tuple[np.ndarray, float]], heat: float) -> list[tuple[np.ndarray, float]]:
    out = []
    for p, q in got:
        every = np.maximum(np.append(p, q), 1e-9) ** (1 / heat)
        every /= every.sum()
        out.append((every[:-1], float(every[-1])))
    return out


def loss(rows: list[dict], got: list[tuple[np.ndarray, float]]) -> float:
    by: dict[str, list[float]] = {}
    for t, (p, q) in zip(rows, got):
        by.setdefault(t["copy"], []).append(-np.log(max(q if t["healthy"] else p[t["y"]].sum(), 1e-7)))
    return float(np.mean([np.mean(v) for v in by.values()]))


def fit_answers(rows: list[dict], got: list[tuple[np.ndarray, float]]) -> dict:
    heat = min(np.arange(0.7, 3.01, 0.05), key=lambda h: loss(rows, heated(got, h)))
    got = heated(got, heat)
    bars = (0.5, 0.7, 1.0, 1.4, 2.0, 3.0)
    best = max(score(mark(rows, got, b)) for b in bars)
    bar = max(b for b in bars if score(mark(rows, got, b)) >= best - 0.002)  # of equals the one that accuses least
    sure = 1.01
    for s in np.arange(0.99, 0.69, -0.01):  # the lowest belief from which 98.5 of 100 named are right, with whole and with thin evidence alike
        ok = True
        for part in (lambda t: t["copy"] == "whole", lambda t: t["copy"] != "whole"):
            hit = [bool(t["y"][int(np.argmax(p))]) for t, (p, q) in zip(rows, got) if part(t) and p.max() >= s]
            ok &= len(hit) > 20 and np.mean(hit) >= 0.985
        if not ok:
            break
        sure = float(s)
    return dict(heat=round(float(heat), 2), names_from=bar, sure_from=round(sure, 2))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--choose-with", nargs="+", required=True)
    a.add_argument("--ship", nargs="+", required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--sure", type=float, help="be sure only from here, where that is stricter than what the choosing side asks for")
    a.add_argument("--names", type=float, help="name a service from so many times the belief in nobody, instead of what the choosing side gives")
    x = a.parse_args()
    rows = tables(*ALL[1:], side="choose")
    nets, files = zip(*map(load, x.choose_with))
    got = [answers([n], rows, f["use"], f["mid"], f["scale"]) for n, f in zip(nets, files)]
    got = [(np.mean([g[i][0] for g in got], 0), float(np.mean([g[i][1] for g in got]))) for i in range(len(rows))]
    about = fit_answers(rows, got)
    about["names_from"] = x.names or about["names_from"]
    about["sure_from"] = max(about["sure_from"], x.sure or 0)
    print(about, "right on the choosing side", round(score(mark(rows, heated(got, about["heat"]), about["names_from"])), 4), "\n", line(mark(rows, heated(got, about["heat"]), about["names_from"])))
    ship, files = zip(*map(load, x.ship))
    assert all(len(f["use"]) == ship[0].shape["columns"] == rows[0]["x"].shape[1] for f in files), "the shipped networks read all the numbers"
    keep = {f"{i} {k}": t.v.astype(np.float16) for i, n in enumerate(ship) for k, t in n.w.items()}
    # each network was trained with its own middle and scale: bring them to the first one's
    mid, scale = files[0]["mid"], files[0]["scale"]
    for f in files[1:]:
        assert np.allclose(f["mid"], mid) and np.allclose(f["scale"], scale), "train the shipped networks with one middle and scale (--like)"
    np.savez_compressed(x.out, about=json.dumps(about | dict(rounds=[n.shape["rounds"] for n in ship], networks=list(x.ship))), mid=mid.astype(np.float32), scale=scale.astype(np.float32), **keep)
    print(x.out, x.out.stat().st_size // 1000, "kB")
