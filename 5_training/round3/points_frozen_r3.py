"""A few plain signs that held on systems recorded by strangers, given points on top of what the learned signs believe.

The learned signs grew up on small shops where the sick service usually reports its own trouble. On real systems it often does not: it was replaced and its memory starts afresh, its requests
stop while its callers fail, or it is a database that only its container shows. Each number here is held against the service's own past, and a reading that jumps all the time says less when it
jumps again. Which way a sign points was set by hand from what it means; how much it counts was learned from outages of eight systems recorded by strangers and some of our own
(SECANT_RESEARCH/real_systems), and is the same for every system. No name of a service or a system plays a part.

Only the order can change, never whether anybody is named: that stays with the learned signs and the rule. A service put first by the points is never sure.
SECANT_POINTS=off gives the order without them."""
from __future__ import annotations

import json
import os
from collections import Counter, defaultdict
from dataclasses import replace
from math import log, log1p
from pathlib import Path
from typing import Iterable

import numpy as np

from .paths import ENOUGH, _walk

KINDS = (("held", ("throttl", "steal", "quota", "cfs")), ("again", ("restart", "oom", "killed", "not_ready", "evict")), ("err", ("error", "fail", "refused", "timeout", "5xx", "4xx")),
         ("tail", ("latency-9", "latency-99", "p90", "p95", "p99")), ("wait", ("latency", "duration", "response", "-time", "wait", "delay", "lag", "seconds")), ("cpu", ("cpu",)), ("mem", ("mem", "heap", "rss")),
         ("load", ("workload", "load", "request", "throughput", "traffic", "rps", "qps", "count")), ("own", ("disk", "socket", "net", "pool", "connection", "session", "queue", "thread", "handle", "fd", "io")))
_LEARNED = json.loads((Path(__file__).parent / "points.json").read_text(encoding="utf-8"))
BELIEF, POINTS = _LEARNED["belief"], _LEARNED["points"]  # what the learned signs believe, and every sign here, count this much
FLOOR = 0.005  # nobody is ruled out by the learned signs alone
OPEN = 1.5  # a sign without a measure for "much" stops counting here
TOP = log1p(300)


def on() -> bool:
    return os.environ.get("SECANT_POINTS", "on").lower() != "off"


def kind_of(measure: str) -> str | None:
    m = measure.lower()
    return next((k for k, words in KINDS if any(w in m for w in words)), None)


def _swings(before: list[float], after: list[float], floor: float) -> tuple[float, float, float]:
    """How many of its usual swings the later middle lies off, signed, with the two middles. Its largest move over windows of the same length in its own past is taken into account."""
    b, a = np.array(before, float), np.array(after, float)
    m = float(np.median(b))
    swing = max(1.4826 * float(np.median(np.abs(b - m))), 0.05 * abs(m), floor)
    whole, early = float(np.median(a)), float(np.median(a[:max(1, (len(a) + 1) // 2)]))
    n = whole if abs(whole - m) >= abs(early - m) else early
    past, w = 0.0, max(1, min(len(a), len(b) // 6))
    if len(b) >= 6:
        k = len(b) // w
        past = float(np.abs(np.median(b[len(b) - k * w:].reshape(k, w), 1) - m).max()) / swing
    return (n - m) / swing * 3 / max(3.0, past) * min(1.0, (len(b) / 8) ** 0.5) * min(1.0, (len(a) / 3) ** 0.5), m, n


def count(times: list[float], series: dict[str, list], since: float, spans: list, lines: Iterable[tuple], nodes: list[str]) -> dict[str, np.ndarray]:
    """Every sign for every node, in the order of `nodes`."""
    from .said import reports_trouble

    size, at = len(nodes), {n: i for i, n in enumerate(nodes)}
    raw = defaultdict(lambda: np.zeros(size))
    late = [t >= since for t in times]
    has_load, has_delay = np.zeros(size, bool), np.zeros(size, bool)
    for column, values in series.items():
        n, _, measure = column.rpartition("_")
        k = kind_of(measure)
        if n not in at or k is None:
            continue
        i, b, a = at[n], [v for v, x in zip(values, late) if v is not None and not x], [v for v, x in zip(values, late) if v is not None and x]
        if len(b) >= 5:
            raw["columns"][i] += 1
            raw["stopped"][i] += not a
        has_load[i] |= k == "load"
        has_delay[i] |= k in ("wait", "tail")
        if len(b) < 2 or not a:
            continue
        z, m, x = _swings(b, a, 1e-3 * max(map(abs, b)) + (0.5 if k in ("err", "load", "again") else 1e-9))
        raw[k + "+"][i], raw[k + "-"][i] = max(raw[k + "+"][i], z), max(raw[k + "-"][i], -z)
        if k in ("wait", "tail"):
            raw["seconds"][i] = max(raw["seconds"][i], x - m)
        if k == "mem" and m > 0 and z < -2:
            raw["fell"][i] = max(raw["fell"][i], log((m + 1e-9) / (max(x, 0) + 1e-9)))
        if k == "load":
            raw["load before"][i], raw["load after"][i] = max(raw["load before"][i], m), max(raw["load after"][i], x)
    asked = _requests(spans, since, at)
    if lines := list(lines):
        first, last = min(x[0] for x in lines), max(x[0] for x in lines)
        trouble = np.zeros((size, 2))
        for t, n, level, text, k in lines:
            if n in at and reports_trouble(level, text):
                trouble[at[n], int(t >= since)] += k
        per = trouble / np.array([max(since - first, 1.0), max(last - since, 1.0)])
        raw["trouble"], raw["trouble more"] = np.clip(np.log((per[:, 1] + 0.02) / (per[:, 0] + 0.02)), 0, 6), np.maximum(per[:, 1] - per[:, 0], 0)
    up = lambda k: np.minimum(np.log1p(np.maximum(raw[k], 0)), TOP)
    share = lambda v: v / v.max() if v.max() > 0 else v * 0
    fell = np.where(has_load, np.where(raw["load before"] > 0, np.clip(np.log((raw["load before"] + 0.5) / (raw["load after"] + 0.5)), -3, 5), 0), np.clip(asked["rate fell"], -3, 5))
    known = has_load | asked["asked before"]
    rest = np.where(known, np.clip(fell - (np.median(fell[known]) if known.any() else 0), -5, 5), 0)
    hidden = ~asked["seen"] & ~has_load & ~has_delay & (bool(spans) or has_load.any())
    use = np.maximum.reduce([up("cpu+"), up("held+"), up("own+"), up("mem+")])
    strong = [np.maximum(up("wait+"), up("tail+")), up("err+"), raw["fell"] * 2, np.maximum(rest, 0), use, np.minimum(np.log1p(asked["own time"]), TOP), np.maximum(asked["first failing"], 0) * 5, raw["trouble"]]
    leads = sum(((v >= v.max() - 1e-9) & (v.max() > 0.7)).astype(float) for v in strong) / 4
    stopped = raw["stopped"] / np.maximum(raw["columns"], 1) * (raw["stopped"].sum() < 0.6 * max(raw["columns"].sum(), 1))  # where nearly all stop, the recording ended, not a service
    found = {"its readings stopped": np.where(stopped > 0.5, stopped, 0.0), "memory and load both fell": np.minimum(np.clip(raw["fell"], 0, 2), np.clip(np.maximum(rest, asked["reached less"]), 0, 2)), "memory stepped": share(np.maximum(raw["mem+"], raw["mem-"])), "reached less by its askers": asked["reached less"],
             "first missing": share(asked["missing"]), "first missing below a failing asker": np.clip(asked["missing"], 0, 1), "only its container, busy or held": hidden * np.minimum(np.maximum(up("cpu+"), up("held+")), OPEN), "held back": np.minimum(up("held+"), OPEN), "restarts": np.minimum(up("again+"), OPEN),
             "processor": share(up("cpu+")), "own readings": share(up("own+")), "typical delay": share(up("wait+")), "tail delay": share(up("tail+")), "added seconds": share(raw["seconds"]), "own time": share(asked["own seconds"]), "errors": share(up("err+")),
             "requests fail": share(np.maximum(asked["fail"], 0)), "fails with nobody below failing": np.clip(asked["first failing"], 0, 1), "new trouble in its lines": share(raw["trouble more"]), "load fell against the rest": rest,
             "strongest of all signs": share(np.maximum.reduce(strong)), "how many signs lead": leads}
    return {k: np.nan_to_num(np.asarray(v, float)) for k, v in found.items()}


def _requests(spans: list, since: float, at: dict[str, int]) -> dict[str, np.ndarray]:
    """What the requests say of every service. Who asked whom comes from the ids where there are any, and from the times where not, as in paths.py."""
    size = len(at)
    traces = defaultdict(list)
    for s in spans:
        traces[s.trace].append(s)
    ordered = [sorted(found, key=lambda s: (s.start, -s.seconds)) for found in traces.values()]
    calls = Counter((s.service, c.service) for s, asked in _walk([t for t in ordered if t[0].start < since], Counter()) for c in asked)
    calls = Counter({pair: k for pair, k in calls.items() if k >= ENOUGH})
    n, seen, bad, alone, met, reached = np.zeros(2), *(np.zeros((size, 2)) for _ in range(5))
    unexplained = []  # failed requests with no failing one below: whether a usual callee is missing is known only once all are read
    own, usual, times_asked, later, here, askers = defaultdict(lambda: ([], [])), defaultdict(lambda: defaultdict(list)), defaultdict(int), [], [], defaultdict(set)
    for found in ordered:
        late = int(found[0].start >= since)
        n[late] += 1
        for s, asked in _walk([found], calls):
            have = {c.service for c in asked}
            for c in have:
                askers[c].add(s.service)
            if late:
                later.append((s, have))
            elif have:
                times_asked[s.service] += 1
                for c in have:
                    usual[s.service][c].append(min(k.start for k in asked if k.service == c) - s.start)
            if s.service not in at:
                continue
            i = at[s.service]
            seen[i, late] += 1
            if s.failed:
                bad[i, late] += 1
                if not any(k.failed for k in asked):
                    unexplained.append((i, late, s.service, have))
            if len(own[i][late]) < 4000:
                own[i][late].append(max(s.seconds - sum(k.seconds for k in asked), 0.0))
        here.append((late, {s.service for s in found}))
    for late, found in here:
        for b, who in askers.items():
            if b in at and who & found:
                met[at[b], late] += 1
                reached[at[b], late] += b in found
    # which usual callee is the first one missing below an asker, in the order it usually asks them
    order = {a: sorted((float(np.median(v)), c) for c, v in d.items() if len(v) >= max(3, 0.8 * times_asked[a])) for a, d in usual.items()}
    for i, late, service, have in unexplained:
        alone[i, late] += all(c in have for _, c in order.get(service, ()))
    missing = np.zeros(size)
    for s, have in later:
        gone = next((c for _, c in order.get(s.service, ()) if c not in have), None)
        if gone in at and (s.failed or have):
            missing[at[gone]] += 1.0 if s.failed else 0.3
    missing = missing / max(len({s.trace for s, _ in later}), 1)
    own_time, own_seconds = np.zeros(size), np.zeros(size)
    for i, (b, a) in own.items():
        if len(b) >= 3 and a:
            z, m, x = _swings(b, a, 1e-4)
            own_time[i], own_seconds[i] = max(z, 0), max(float(np.mean(a) - np.mean(b)), x - m, 0)
    before, now = reached[:, 0] / np.maximum(met[:, 0], 1), (reached[:, 1] + 0.25) / (met[:, 1] + 0.5)
    share_of = lambda v: v[:, 1] / (seen[:, 1] + 1) - v[:, 0] / (seen[:, 0] + 1)
    rate = np.where(seen[:, 0] >= 3, np.log((seen[:, 0] / max(n[0], 1) + 0.02) / (seen[:, 1] / max(n[1], 1) + 0.02)), 0) if n[0] >= 3 and n[1] >= 1 else np.zeros(size)
    return {"fail": share_of(bad), "first failing": share_of(alone), "own time": own_time, "own seconds": own_seconds, "missing": missing, "rate fell": rate, "seen": seen.sum(1) > 0, "asked before": seen[:, 0] >= 3,
            "reached less": np.where((met[:, 0] >= 3) & (met[:, 1] >= 3), np.clip(np.log((before + 0.02) / (now + 0.02)), -4, 4), 0)}


def regard(ranked: list, telemetry, since: float, spans: list, lines: Iterable[tuple], unread) -> list:
    """The same readings, with another service first where the points clearly put one there; as they are where the points agree. `unread` makes the entry of a service that had none."""
    lines = list(lines)
    series, times = (telemetry.series, telemetry.times) if telemetry else ({}, [])
    if not ranked or not series:  # learned where there are readings: log lines and requests alone are left to the learned signs
        return ranked
    nodes = sorted({r.node for r in ranked} | {c.rpartition("_")[0] for c in series} | {s.service for s in spans} | {x[1] for x in lines if x[1]})
    if len(nodes) < 2:
        return ranked
    belief = {r.node: r.belief if ranked[0].belief is not None else 0.5 ** (i + 1) for i, r in enumerate(ranked)}
    signs = count(times, series, since, spans, lines, nodes)
    total = BELIEF * np.log([max(belief.get(n) or 0.0, FLOOR) for n in nodes]) + sum(p * signs[k] for k, p in POINTS.items())
    first = nodes[int(np.argmax(total))]
    if first == ranked[0].node:
        return ranked
    e = np.exp(total - total.max())
    share = dict(zip(nodes, e / e.sum()))
    known = {r.node: r for r in ranked}
    head = known.get(first) or unread(first)
    return [replace(r, belief=float(share[r.node]), sure=False) for r in [head, *sorted((r for r in ranked if r.node != first), key=lambda r: -share[r.node])]]
