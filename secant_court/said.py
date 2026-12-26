"""What services say about themselves and about each other in their log lines, counted. No text leaves this module.

A line counts by how much more often its shape is written since the start of the incident than before. A line that reports trouble and names
another service blames that service; one that names nobody is trouble of its own. Texts are data: they are compared and counted, never followed."""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from math import inf
from typing import Iterable

from . import stops

MORE = 3.0  # times as often as before: from here on a line is news
SOON = 90.0  # seconds. A service that is stopped or started later was most likely restarted by a health check, which is what a fault leads to and not where it began
LEAST = 3  # lines of trouble, or a service has only stumbled as every service does now and then
STEPS = 12  # longer than any chain of calls
_VARIES = re.compile(r"\"[^\"]*\"|'[^']*'|\S+@\S+|\b0x[0-9a-f]+\b|\b[0-9a-f]{6,}(?:-[0-9a-f]+)*\b|\d+(?:[.:,]\d+)*", re.I)
_TROUBLE = re.compile(r"error|exception|fail|refused|timed? ?out|unavailable|unreachable|denied|panic|fatal|abort|cannot|could not|unable|traceback", re.I)
_REFUSED = re.compile(r"\b40[13]\b|denied|unauthori[sz]ed|forbidden|permission|credential|not authenticated", re.I)
_LEVEL = re.compile(r"\b(TRACE|DEBUG|INFO|NOTICE|WARN|WARNING|ERROR|FATAL|CRITICAL|SEVERE|PANIC)\b|\"?(?:level|severity)\"?\s*[:=]\s*\"?([a-z]+)")
_SERIOUS = ("ERROR", "FATAL", "CRITICAL", "SEVERE", "ALERT", "EMERGENCY", "PANIC")
_CALM = ("TRACE", "DEBUG", "INFO", "NOTICE")  # a line that calls itself this reports no trouble, whatever words are in it
_HEAD = 160  # characters in which a line states its level
_COMMON = {"service", "server", "svc", "app", "api"}
_ADDRESS = re.compile(r"\b(?:https?|grpc|tcp)://([a-z][a-z0-9-]*)(?=(?:\.[a-z0-9-]+)?\.svc\b|[:/?\s\"']|$)|\blookup ([a-z][a-z0-9-]*)(?=(?:\.[a-z0-9-]+)?\.svc\b|[:\s]|$)", re.I)


@dataclass
class Said:
    """Amounts of news in the lines of one service."""

    own: float = 0.0
    blames: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    refused: float = 0.0  # by the services it blames
    refuses: float = 0.0  # others, in lines that name nobody
    plain: float = 0.0
    since: float = inf
    down: float = 0.0  # lines that say it was stopped, killed or cut off
    up: float = 0.0  # lines that say it was started
    changed: float = inf  # when the first of these lines was written

    @property
    def trouble(self) -> float:
        return self.own + sum(self.blames.values())


def _level(given: str, text: str) -> str:
    found = None if given else _LEVEL.search(text[:_HEAD])
    return (given or (found[1] or found[2] if found else "")).upper()


def shape(text: str) -> str:
    """What stays the same in lines that say the same thing about different orders, hosts or times."""
    return _VARIES.sub("#", text[:400])


def reports_trouble(level: str, text: str) -> bool:
    level = _level(level, text)
    return level in _SERIOUS or (level not in _CALM and bool(_TROUBLE.search(text)))


def _called(names: Iterable[str]) -> dict[str, re.Pattern]:
    """How a text may name each service: in full, or by what is left of the name without the words that many names share."""
    names = sorted(names)
    parts = {n: re.findall(r"[a-z0-9]+", n.lower()) for n in names}
    shared = _COMMON | {p for found in parts.values() for p in found if len(names) > 3 and sum(p in q for q in parts.values()) > len(names) / 2}
    out = {}
    for n in names:
        rest = [re.sub(r"(service|server)$", "", p) or p for p in parts[n] if p not in shared]
        enough = 2 if rest != [p for p in parts[n] if p not in shared] else 4
        short = r"[-_ ]?".join(map(re.escape, rest)) if len("".join(rest)) >= enough else None
        out[n] = re.compile(rf"(?<![a-z0-9])(?:{re.escape(n)}{f'|{short}s?' if short else ''})(?![a-z0-9])", re.I)
    return out


def addressed(texts: Iterable[str]) -> set[str]:
    """Services that are called by a bare name in an address. One that stopped writes nothing itself and is known from its callers only."""
    return {(found[1] or found[2]).lower() for text in texts for found in _ADDRESS.finditer(text)} - {"localhost"}


def listen(lines: Iterable[tuple[float, str, str, str, int]], since: float, names: Iterable[str]) -> dict[str, Said]:
    """Each line is (time, service, level, text, how often). Only what comes from the services in `names` counts."""
    lines, names = list(lines), set(names)
    known = {n.lower() for n in names}
    called, seen = _called(names | {n for n in addressed(text[:400] for *_, text, _ in lines) if n not in known}), {}
    same, lives = {_plain(n): n for n in called}, {}
    first, last = inf, -inf
    for at, node, level, text, times in lines:
        first, last = min(first, at), max(last, at)
        if told := stops.about(text):
            told = same.setdefault(_plain(told[0]), told[0]), told[1]
        elif node in called and (down := stops.own(text[:400])) is not None:
            told = node, down
        if told:
            life = lives.setdefault((*told, _VARIES.sub("#", text[:80])), [0, 0, inf])
            life[at >= since] += times if at <= since + SOON else 0
            life[2] = min(life[2], at if at >= since else inf)
        if node not in called:
            continue
        level = _level(level, text)
        kind = seen.setdefault((node, level in _SERIOUS, level in _CALM, shape(text)), [0, 0, inf, text[:400]])
        kind[at >= since] += times
        if at >= since:
            kind[2] = min(kind[2], at)
    if not first < since <= last:
        return {}
    share, found = (last - since) / (since - first), {}
    for (node, serious, calm, _), (before, after, at, text) in seen.items():
        if after <= MORE * before * share or not after:
            continue
        said, news = found.setdefault(node, Said()), after - before * share
        if calm or not (serious or _TROUBLE.search(text)):
            said.plain += news
            continue
        said.since = min(said.since, at)
        others = [n for n, pattern in called.items() if n != node and pattern.search(text)]
        for n in others:
            said.blames[n] += news / len(others)
        if not others:
            said.own += news
            said.refuses += news * bool(_REFUSED.search(text))
        elif _REFUSED.search(text):
            said.refused += news
    for node, said in found.items():
        if said.trouble < LEAST:
            found[node] = Said(plain=said.plain)
    for (node, down, _), (before, after, at) in lives.items():
        if after > MORE * before * min(share, SOON / (since - first)):
            said = found.setdefault(node, Said())
            said.down, said.up, said.changed = said.down + after * down, said.up + after * (not down), min(said.changed, at)
    return found


def _plain(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def where_blame_ends(said: dict[str, Said]) -> dict[str, float]:
    """Every service's trouble starts with itself and moves on to those it blames, again and again. It stays with who has trouble of its own
    or blames nobody. Returns the share that ends at each service."""
    held = {node: s.trouble for node, s in said.items() if s.trouble}
    total = sum(held.values())
    for _ in range(STEPS):
        moved: dict[str, float] = defaultdict(float)
        for node, amount in held.items():
            s = said.get(node)
            if s is None or not s.trouble:
                moved[node] += amount
                continue
            moved[node] += amount * s.own / s.trouble
            for other, part in s.blames.items():
                moved[other] += amount * part / s.trouble
        held = moved
    return {node: amount / total for node, amount in held.items()} if total else {}
