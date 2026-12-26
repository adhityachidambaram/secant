"""Signs in the readings, log lines and requests of a service that speak for or against it as the place of a fault, and what experience says each is worth.

They are used where services report failures, fall silent or lose time in recorded requests, and where the readings leave it open while the log lines or a short jump do not:
failures travel to the callers, and the largest rise in waiting or in resources says little about where they began. Otherwise the order in telemetry.py stands.

Every sign is a share of the largest value any service shows in the same incident, or a yes or no. So it means the same in a system of five
services and of fifty, whatever the units. The weights in signs.json are learned by SECANT_RESEARCH/benchmarking/train_ranker.py from failures
with a known culprit; no name of a service, a system or an incident goes into them."""
from __future__ import annotations

import json
from functools import lru_cache
from math import exp, inf, log
from pathlib import Path

from .paths import Path as Way
from .said import Said, where_blame_ends

FILE = Path(__file__).with_name("signs.json")
MOST = log(50)  # a rise from nothing, or beyond fifty times, counts as this
CLEAR = log(4 / 3)  # a third above the usual level
TWICE = log(2)
OWN = ("cpu", "mem", "disk", "socket", "net", "pool", "connection", "queue")  # a node's own resources
WAITING = ("latency", "duration", "response", "-time", "wait", "delay", "lag")  # time spent, which rises in the callers as well
FAILING = ("error", "fail", "refused", "timeout")
ASKED = ("workload", "load", "request", "throughput", "traffic")
NAMES = ("own rise", "own rise, bare", "typical wait", "slowest wait", "wait gained", "failures", "failures, bare", "asked more", "asked less", "answers faster",
         "moved first", "moved at all", "furthest from usual", "fails without waiting", "waits without own rise", "chosen by the rule",
         "silent", "blamed", "blamed most", "blamed, blames nobody", "blamed while silent", "own errors", "own errors, most", "blames others", "refused by another", "accuses a healthy one", "errors first", "new lines", "blame ends here", "blame ends here, most", "refuses others",
         "slowest wait, bare", "chosen by the rule, by how much", "blamed and says nothing", "blamed by how many",
         "loses time", "late after answering", "failures begin here", "no longer reached", "asks and is refused", "slower at its own work",
         "short jump", "short jump, bare", "short jump, twice the next",
         "went down", "first to go down or come up", "went down, most", "came up again",
         "reached by nobody", "alone does not reach another", "alone is refused", "refuses everybody", "asks a living one in vain",
         "asks again and again", "answers, then its asker fails")
SURE_AT_LEAST = 0.98  # chosen on the learning recordings with each kind of fault left out in turn: from 0.94, three of 365 named with certainty were wrong; from 0.98, one of 327
STARTING = {"asks again and again": 6.0, "answers, then its asker fails": 6.0}  # where training starts for the two signs added after the last training
UNLEARNED = {name: 0.0 for name in STARTING}  # until training gives them a weight they count for nothing: on the third test they gained no answer and lost one
PLAIN = ("own rise, bare", "slowest wait, bare", "silent", "own errors", "blame ends here", "failures begin here", "loses time", "late after answering",
         "short jump, twice the next", "went down", "came up again", "reached by nobody", "alone does not reach another", "alone is refused", "refuses everybody")  # what shows at the service itself; without one of them it is named, but never with certainty
JUMPS = ("cpu",)  # a service that was just started again, with a new version or after a crash, works hard for a moment
SILENT = "readings"  # the measure that stands for a service whose readings stopped; its level is the share that is missing


def _of(words: tuple[str, ...], move) -> bool:
    return any(w in move.measure.lower() for w in words)


def failing(moves: dict[str, list]) -> dict[str, object]:
    """The services that report clearly more failures than usual, each with the measure that says so."""
    found = {node: [m for m in its if m.rise and m.out and _of(FAILING, m)] for node, its in moves.items()}
    return {node: max(its, key=lambda m: m.level - m.usual) for node, its in found.items() if its}


def _fall(move) -> float:
    return min(log(move.usual / max(move.level, move.usual / 50)), MOST) if move.usual > 0 and move.level < move.usual and move.out else 0.0


def _raw(moves: list) -> dict[str, float]:
    kind = lambda words, *but: [m for m in moves if _of(words, m) and not any(_of(b, m) for b in but)]
    failing, waits, own = kind(FAILING), kind(WAITING, FAILING), kind(OWN, WAITING, FAILING)
    asked = kind(ASKED, WAITING, FAILING, OWN)
    rise = lambda found: max((min(m.rise, MOST) for m in found), default=0.0)
    return dict(own=rise(own), typical=min((min(m.rise, MOST) for m in waits), default=0.0), slowest=rise(waits), gained=max((m.level - m.usual for m in waits if m.rise), default=0.0),
                failed=max((m.level - m.usual for m in failing if m.rise), default=0.0), more=rise(asked), less=max((_fall(m) for m in asked), default=0.0), faster=max((_fall(m) for m in waits), default=0.0),
                spreads=max((min(m.spreads, 1e6) for m in moves), default=0.0), jumped=min(max((m.jump for m in kind(JUMPS, WAITING, FAILING)), default=0.0), MOST),
                since=min((m.since for m in moves if m.since is not None), default=inf), out=float(any(m.out for m in moves)), timed=bool(waits))


def rose_clearly(moves: list) -> bool:
    """Its own resources or its waiting time stand a third above the usual."""
    r = _raw(moves)
    return max(r["own"], r["slowest"]) >= CLEAR


def jumped_alone(moves: dict[str, list]) -> str | None:
    """The service that worked hard for a moment, at least twice as hard as ever before and as any other."""
    jumps = sorted(((_raw(found)["jumped"], node) for node, found in moves.items()), reverse=True)
    return jumps[0][1] if jumps and jumps[0][0] - (jumps[1][0] if jumps[1:] else 0.0) >= TWICE else None


def signs(moves: dict[str, list], first: str | None = None, said: dict[str, Said] | None = None, ways: dict[str, Way] | None = None) -> dict[str, list[float]]:
    """One row per service, in the order of NAMES. A service without readings of its waiting time is not said to fail without waiting."""
    raw = {node: _raw([m for m in found if m.measure != SILENT]) for node, found in moves.items()}
    most = {k: max((r[k] for r in raw.values()), default=0.0) for k in ("own", "typical", "slowest", "gained", "failed", "more", "less", "faster", "spreads", "jumped")}
    began = min((r["since"] for r in raw.values()), default=inf)
    part = lambda r, k: r[k] / most[k] if most[k] else 0.0
    silent = {node: next((m.level for m in found if m.measure == SILENT), 0.0) for node, found in moves.items()}
    heard, nowhere = _heard(raw, silent, said or {}), Way()
    way = {node: (ways or {}).get(node, nowhere) for node in raw}
    living = {node for node, found in moves.items() if any(m.measure != SILENT for m in found) and not silent[node] and not (said and node in said and said[node].down)}
    alone, told = jumped_alone(moves), {node for node, s in (said or {}).items() if s.down or s.up}
    again = max((w.repeats for w in way.values()), default=0.0)
    if told and alone not in told:  # a jump stands for a start that nobody wrote about
        alone = None
    return {node: [part(r, "own"), r["own"] / MOST, part(r, "typical"), part(r, "slowest"), part(r, "gained"), part(r, "failed"), float(r["failed"] > 0), r["more"] / MOST, r["less"] / MOST, r["faster"] / MOST,
                   float(r["since"] == began < inf), r["out"], log(1 + r["spreads"]) / log(1 + most["spreads"]) if most["spreads"] else 0.0,
                   float(r["failed"] > 0 and r["timed"] and r["slowest"] < CLEAR), float(r["slowest"] >= CLEAR > r["own"]), float(node == first), silent[node], *heard[node][:-6],
                   r["slowest"] / MOST, max(r["own"], r["slowest"]) / MOST if node == first else 0.0, *heard[node][-6:-4],
                   way[node].gained, way[node].late, way[node].begins, way[node].missing, way[node].refused, float(way[node].slower),
                   part(r, "jumped"), r["jumped"] / MOST, float(node == alone), *heard[node][-4:],
                   way[node].shut, way[node].cut, way[node].denied, way[node].closed, sum(share for other, share in way[node].in_vain if other in living),
                   way[node].repeats / again if again else 0.0, way[node].spoiled] for node, r in raw.items()}


def _heard(raw: dict[str, dict], silent: dict[str, float], said: dict[str, Said]) -> dict[str, list[float]]:
    """What the log lines say. Blame is a service's share of all blame by others; the rest is a share of the most any service shows."""
    nobody, blame = Said(), {node: sum(s.blames.get(node, 0.0) for who, s in said.items() if who != node) for node in raw}
    total, most = sum(blame.values()), max(blame.values(), default=0.0)
    loudest, plain = max((s.own for s in said.values()), default=0.0), max((s.plain for s in said.values()), default=0.0)
    began = min((s.since for s in said.values()), default=inf)
    healthy = lambda n: not (silent.get(n) or raw[n]["failed"] or raw[n]["slowest"] >= CLEAR or raw[n]["own"] >= CLEAR or said.get(n, nobody).trouble)
    changed, stopped = min((s.changed for s in said.values()), default=inf), max((s.down for s in said.values()), default=0.0)
    by, troubled = {node: sum(s.blames.get(node, 0.0) > 0 for who, s in said.items() if who != node) for node in raw}, sum(s.trouble > 0 for s in said.values())
    ends = where_blame_ends(said)
    furthest, rows = max(ends.values(), default=0.0), {}
    for node in raw:
        s = said.get(node, nobody)
        rows[node] = [blame[node] / total if total else 0.0, float(0 < blame[node] == most), float(blame[node] > 0 and not s.blames), float(blame[node] > 0 and silent[node] > 0),
                      float(s.own > 0), float(0 < s.own == loudest), sum(s.blames.values()) / s.trouble if s.trouble else 0.0, float(s.refused > 0),
                      float(any(n in raw and healthy(n) for n in s.blames)), float(s.since == began < inf), s.plain / plain if plain else 0.0,
                      ends.get(node, 0.0), float(0 < ends.get(node, 0.0) == furthest), s.refuses / s.trouble if s.trouble else 0.0,
                      ends.get(node, 0.0) * (not s.trouble), by[node] / troubled if troubled else 0.0,
                      float(s.down > 0), float(s.changed == changed < inf), float(0 < s.down == stopped), float(s.up > 0)]
    return rows


@lru_cache(maxsize=1)
def _learned() -> dict:
    return json.loads(FILE.read_text(encoding="utf-8"))


def weights() -> list[float]:
    return [_learned()["weights"].get(name, UNLEARNED.get(name, 0.0)) for name in NAMES]


def sure_from() -> float:
    """The share of belief from which a named service was right often enough in failures the weights had not seen."""
    return max(_learned()["sure_from"], SURE_AT_LEAST)


def certain(row: list[float], belief: float) -> bool:
    """May the service be named without a second one? Not where it is believed only for lack of others, and not where one asker alone is refused or no longer
    gets through and there is no other to compare with: that looks the same whether the lock is broken or the key is wrong, the service is gone or the address is."""
    sign = dict(zip(NAMES, row))
    return belief >= sure_from() and may_be_certain(sign)


def may_be_certain(sign: dict[str, float]) -> bool:
    told = max(sign[n] for n in ("alone is refused", "refuses everybody", "reached by nobody", "alone does not reach another", "silent", "went down")) >= 0.5
    return (told or max(sign["refuses others"], sign["asks and is refused"], sign["no longer reached"]) < 0.5) and max(sign[n] for n in PLAIN) >= 0.5


def beliefs(rows: dict[str, list[float]]) -> dict[str, float]:
    """How the belief is shared out among the services of one incident."""
    points = {node: score(row) for node, row in rows.items()}
    top = max(points.values(), default=0.0)
    parts = {node: exp(p - top) for node, p in points.items()}
    return {node: p / sum(parts.values()) for node, p in parts.items()}


def score(row: list[float]) -> float:
    return sum(w * x for w, x in zip(weights(), row))
