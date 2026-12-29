"""One outage, whole or thinned, becomes a table: one row of numbers for each service, and who asks whom."""
from __future__ import annotations

import random
from dataclasses import replace

import data  # noqa: F401  sets the path to the repository
import numpy as np
from secant_court.paths import Span, follow
from secant_court.said import listen
from secant_court.signs import NAMES as SIGNS
from secant_court.signs import signs
from secant_court.telemetry import Telemetry, also_known, levels, order_by_rule, speaks, split_name

from secant_court.soft import NAMES as SOFT
from secant_court.soft import soft

COLUMNS = SIGNS + SOFT
MEASURES = (("latency", "duration"), ("latency", "response-time"), ("error", "failures"), ("workload", "requests"), ("mem", "memory-rss"), ("cpu", "cpu-seconds"), ("connection", "open-connections"))


def table(o) -> dict:
    """`rule` is the order of the plain rule, `speaks` whether today's Secant would use its weights here."""
    t = Telemetry(o.times, o.series)
    moves = levels(t, o.since) if o.times else {}
    ways = follow(o.spans, o.since)
    said = listen(o.lines, o.since, {split_name(c)[0] for c in o.series} | {x[1] for x in o.lines if x[1]} | {s.service for s in o.spans})
    by_rule = order_by_rule(moves)
    rule = [r.node for r in by_rule]
    known = {split_name(c)[0] for c in o.series} | {s.service for s in o.spans} | {x[1] for x in o.lines if x[1]}
    heard = [n for n in also_known(said, ways) if n not in moves]
    today = rule + heard
    nodes = today + sorted(n for n in known if n not in today)
    hard = signs(moves | {n: [] for n in heard}, rule[0] if rule else None, said, ways) if today else {}
    weak, asks = soft(o.times, o.series, o.since, o.spans, o.lines, nodes)
    at = {n: i for i, n in enumerate(nodes)}
    x = np.array([[*hard.get(n, [0.0] * len(SIGNS)), *weak[n]] for n in nodes], np.float32).reshape(len(nodes), len(COLUMNS))
    return dict(name=o.name, source=o.source, kind=o.kind, group=o.group, side=o.side, nodes=nodes, x=x, y=np.array([n in o.right for n in nodes]), healthy=not o.right, known=len(today), speaks=bool(today) and speaks(moves, said, ways),
                rises=max((float(by_rule[0].rise), 0.0)) if by_rule else 0.0, edges=np.array([(at[a], at[b]) for a, found in asks.items() for b in found], np.int32).reshape(-1, 2), system=o.note.get("system", ""))


def thin(o, keep: float, rng: random.Random):
    """As the examiner does it: log lines, readings and requests taken out at random, down to the share that is kept."""
    if keep >= 1:
        return o
    traces = {s.trace for s in o.spans}
    held = {t for t in sorted(traces) if rng.random() < keep}
    lines = [(*x[:4], n) for x in o.lines if (n := sum(rng.random() < keep for _ in range(x[4])) if x[4] < 50 else round(x[4] * keep))]
    return replace(o, series={k: [v if rng.random() < keep else None for v in found] for k, found in o.series.items()}, lines=lines, spans=[s for s in o.spans if s.trace in held])


def damage(o, rng: random.Random):
    """One to four things that go wrong with real evidence. Every copy stays in the group of its outage."""
    done = []
    for _ in range(rng.choice((1, 1, 2, 2, 3, 4))):
        what = rng.choice(("thin", "thin", "thin", "no readings", "no requests", "no lines", "blind service", "blind service", "coarse", "short past", "short after", "late alert", "early alert", "few measures", "other names", "jitter", "blind fault", "clock", "mute lines", "sampled"))
        o = _damage(o, what, rng)
        done.append(what)
    return o, done


def _damage(o, what: str, rng: random.Random):
    names = sorted({c.rpartition("_")[0] for c in o.series})
    if what == "thin":
        return thin(o, rng.choice((0.75, 0.5, 0.35, 0.25, 0.15, 0.1)), rng)
    if what == "no readings" and (o.spans or o.lines):
        return replace(o, series={}, times=[])
    if what == "no requests" and (o.series or o.lines):
        return replace(o, spans=[])
    if what == "no lines" and (o.series or o.spans):
        return replace(o, lines=[])
    if what in ("blind service", "blind fault") and names:
        gone = set(rng.sample(names, max(1, round(len(names) * rng.uniform(0.1, 0.5))))) if what == "blind service" else set(o.right[:1])
        which = rng.choice(("readings", "readings", "requests", "lines"))
        if which == "readings":
            return replace(o, series={k: v for k, v in o.series.items() if k.rpartition("_")[0] not in gone})
        if which == "requests":
            return replace(o, spans=[s for s in o.spans if s.service not in gone])
        return replace(o, lines=[x for x in o.lines if x[1] not in gone])
    if what == "coarse" and len(o.times) > 12:
        step = rng.choice((2, 3, 5))
        return replace(o, times=o.times[::step], series={k: v[::step] for k, v in o.series.items()})
    if what in ("short past", "short after"):
        first, last = (o.times[0], o.times[-1]) if o.times else (min((s.start for s in o.spans), default=o.since), max((s.start for s in o.spans), default=o.since))
        a = o.since - (o.since - first) * rng.uniform(0.1, 0.6) if what == "short past" else first
        b = o.since + (last - o.since) * rng.uniform(0.15, 0.6) if what == "short after" else last + 1
        at = [i for i, x in enumerate(o.times) if a <= x <= b]
        first_of = {}
        for s in o.spans:
            first_of[s.trace] = min(first_of.get(s.trace, s.start), s.start)
        return replace(o, times=[o.times[i] for i in at], series={k: [v[i] for i in at] for k, v in o.series.items()}, lines=[x for x in o.lines if a <= x[0] <= b], spans=[s for s in o.spans if a <= first_of[s.trace] <= b])
    if what in ("late alert", "early alert") and o.times:
        far = (o.times[-1] - o.since) * rng.uniform(0.05, 0.4) if what == "late alert" else -(o.since - o.times[0]) * rng.uniform(0.05, 0.3)
        return replace(o, since=o.since + far)
    if what == "few measures" and o.series:
        kinds = sorted({c.rpartition("_")[2] for c in o.series})
        kept = set(rng.sample(kinds, max(1, len(kinds) // 2)))
        return replace(o, series={k: v for k, v in o.series.items() if k.rpartition("_")[2] in kept})
    if what == "other names" and o.series:
        swap = dict(rng.sample(MEASURES, 3))
        new = lambda k: (lambda n, _, m: f"{n}_{next((m.replace(a, b) for a, b in swap.items() if a in m), m)}")(*k.rpartition("_"))
        return replace(o, series={new(k): v for k, v in o.series.items()})
    if what == "jitter" and o.series:
        size = rng.choice((0.05, 0.15, 0.3))
        return replace(o, series={k: [None if x is None else x * max(0.0, 1 + rng.gauss(0, size)) for x in v] for k, v in o.series.items()})
    if what == "clock" and o.spans:
        node, off = rng.choice(sorted({s.service for s in o.spans})), rng.uniform(-2, 2)
        return replace(o, spans=[Span(s.trace, s.service, s.start + off, s.seconds, s.status, s.id, s.parent) if s.service == node else s for s in o.spans], lines=[(x[0] + off, *x[1:]) if x[1] == node else x for x in o.lines])
    if what == "mute lines" and o.lines:  # nobody writes whom it blames
        import re
        every = re.compile("|".join(sorted(map(re.escape, {*names, *(s.service for s in o.spans)}), key=len, reverse=True)) or "$^")
        return replace(o, lines=[(*x[:3], every.sub("upstream", x[3]), x[4]) for x in o.lines])
    if what == "sampled" and o.spans:
        kept = {t for t in {s.trace for s in o.spans} if rng.random() < rng.uniform(0.02, 0.2)}
        return replace(o, spans=[s for s in o.spans if s.trace in kept])
    return o
