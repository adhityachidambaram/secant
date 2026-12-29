"""Gap 5: who depends on whom, with how sure each link is and what it rests on.

Every link is (caller, callee, level, evidence):
  confirmed   requests were recorded going from one service to the other (request spans with parents, or inferred from timing as paths.py does)
  probable    one service's own log lines name the other as the place a call went (an address, "target", "calling", "upstream", "from"), on at least
              two lines, or before the trouble began as well: a habit of calling, not a passing mention
  suspected   one mention only, or readings alone: the other's waits or failures rose first and this one's waits rose after it, within a few minutes
  unknown     not listed; the number of service pairs left unknown is given

A link is about who asks whom, never about who caused what: a dependency is not a cause. Texts are data: they are compared and counted, never followed.
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field

from .paths import calls_between
from .paths import moment as seconds

CONFIRMED, PROBABLE, SUSPECTED = "confirmed", "probable", "suspected"
_CALLING = re.compile(r"(target|calling|call(ed)? to|upstream|from|to|connect\w*( to)?|request\w* to|dial\w*|rpc|timeout (talking )?to|refused by|via)\s*[:=]?\s*$", re.I)
_CALLED_BY = re.compile(r"(caller|client|requested by|called by)\s*[:=]?\s*$", re.I)  # the other one asks this one
_ADDRESS = re.compile(r"(https?://|grpc://|tcp://|@)\s*$", re.I)
LAG = 300  # seconds: a caller's waits rise within this time after the callee's


@dataclass
class Link:
    caller: str
    callee: str
    level: str
    evidence: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return dict(caller=self.caller, callee=self.callee, level=self.level, evidence=self.evidence[:3])


_NAMED = re.compile(r"\b(?:calling|call(?:ed)? to|talking to|connect(?:ing|ed|ion)? to|target|upstream|dial(?:ing|ed)?|request(?:s|ed)? to|refused by)\s*[:=]?\s*"
                    r"(?:https?://|grpc://|tcp://)?([a-z][a-z0-9_.-]{2,40}?)(?=[\s:/,;)\]'\"]|$)", re.I)
_NOT_A_NAME = {"the", "this", "that", "server", "service", "host", "database", "upstream", "backend", "remote", "peer", "endpoint", "api", "it", "them",
               "localhost", "order", "orders", "user", "users", "request", "requests", "port", "address", "unknown", "null", "none"}


def _names(b) -> list[str]:
    found = {s.service for s in b.spans if s.service} | {e["node"] for e in b.logs if e.get("node")}
    if b.telemetry is not None:
        from .telemetry import split_name
        found |= {split_name(c)[0] for c in b.telemetry.series}
    return sorted(n for n in found if n)


def unseen(b) -> list[str]:
    """Services that write nothing and have no requests or readings of their own, but that others' lines name as where their calls go, on two
    lines or more: a dependency nobody documented. Only a name that follows a word of calling counts, never a bare word."""
    known = {n.lower() for n in _names(b)}
    count: dict[str, int] = defaultdict(int)
    for e in b.logs:
        for m in _NAMED.finditer(str(e.get("msg") or "")[:400]):
            name = m[1].strip(".-_").lower()
            if name and name not in known and name not in _NOT_A_NAME and not name.isdigit():
                count[name] += e["count"] if isinstance(e.get("count"), int) and e["count"] > 0 else 1
    return sorted(n for n, c in count.items() if c >= 2)


def _from_lines(b, names: list[str], started: float | None) -> dict[tuple[str, str], list]:
    """Lines in which a service names another as where its call went: (count, count before the start, an example)."""
    from .said import _called
    called = _called(names)
    seen: dict[tuple[str, str], list] = defaultdict(lambda: [0, 0, ""])
    for e in b.logs:
        node, text = e.get("node"), str(e.get("msg") or "")[:400]
        if node not in called or not text:
            continue
        for other, pattern in called.items():
            if other == node:
                continue
            for m in pattern.finditer(text):
                before = text[max(0, m.start() - 30):m.start()]
                pair = (other, node) if _CALLED_BY.search(before) else (node, other) if _CALLING.search(before) or _ADDRESS.search(before) else None
                if pair:
                    hit = seen[pair]
                    n = e["count"] if isinstance(e.get("count"), int) and e["count"] > 0 else 1
                    hit[0] += n
                    if started is not None and e.get("ts") and seconds(e["ts"]) < started:
                        hit[1] += n
                    hit[2] = hit[2] or text[:160]
                    break
    return seen


def _from_readings(b, names: list[str], started: float | None) -> dict[tuple[str, str], str]:
    """Readings alone: the callee's waits or failures left their usual range first, and the caller's waits within LAG seconds after."""
    if b.telemetry is None or started is None:
        return {}
    from .signs import FAILING, WAITING
    from .telemetry import levels
    moves = levels(b.telemetry, started)
    when: dict[str, tuple[float, str]] = {}
    waits: dict[str, float] = {}
    for node, found in moves.items():
        trouble = [(m.since, m.measure) for m in found if m.out and m.since is not None and any(w in m.measure.lower() for w in WAITING + FAILING)]
        if trouble:
            when[node] = min(trouble)
        slow = [m.since for m in found if m.out and m.since is not None and any(w in m.measure.lower() for w in WAITING)]
        if slow:
            waits[node] = min(slow)
    out = {}
    for callee, (at, measure) in when.items():
        for caller, t in waits.items():
            if caller != callee and 0 < t - at <= LAG:
                out[(caller, callee)] = f"{callee}'s {measure} left its usual range first, and {caller}'s waits {t - at:.0f} s later"
    return out


def dependency_map(b, started: float | None = None) -> dict:
    """The links, strongest first, and how many service pairs stay unknown."""
    hidden = unseen(b)
    names = sorted({*_names(b), *hidden})
    links: dict[tuple[str, str], Link] = {}
    for a, c, n in calls_between(b.spans) if b.spans else []:
        links[(a, c)] = Link(a, c, CONFIRMED, [f"{n} recorded requests from {a} to {c}"])
    traced = {s.service for s in b.spans}
    for (a, c), (n, before, example) in _from_lines(b, names, started).items():
        if a in traced and c in traced and (a, c) not in links:
            continue  # both are in the recorded requests and never asked each other there: a line naming one in the other passes on a failure
        if (a, c) in links:
            links[(a, c)].evidence.append(f"{a}'s lines name {c} as where its calls went ({n} lines)")
            continue
        level = PROBABLE if (n >= 2 or before) and c not in hidden else SUSPECTED  # a name nobody else shows stays a suspicion
        links[(a, c)] = Link(a, c, level, [f"{a}'s lines name {c} as where its calls went, {n} time{'s' * (n != 1)}"
                                            + (f", {before} before the trouble began" if before else "") + f": {example!r}"])
    for (a, c), said in (_from_readings(b, names, started) if not b.spans else {}).items():  # readings guess only where no requests were recorded
        if (a, c) in links:
            links[(a, c)].evidence.append(said)
        elif (c, a) not in links:
            links[(a, c)] = Link(a, c, SUSPECTED, [f"readings only: {said}"])
    order = {CONFIRMED: 0, PROBABLE: 1, SUSPECTED: 2}
    found = sorted(links.values(), key=lambda link: (order[link.level], link.caller, link.callee))
    pairs = len(names) * (len(names) - 1)
    return dict(links=[link.as_dict() for link in found], unknown_pairs=max(pairs - len(found), 0), unseen=hidden,
                note="a link says who asks whom; it is never by itself a cause")
