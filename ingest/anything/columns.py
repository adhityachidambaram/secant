"""What a field with an unknown name holds, by looking at its values in every record of the same list."""
from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from secant_court.status import normalise

from . import meaning
from .sources import Record
from .times import is_day, moment

_HASH = re.compile(r"^(?=.*\d)(?=.*[a-f])[0-9a-f]{7,40}$")
_IDENTIFIER = re.compile(r"^[A-Za-z][A-Za-z0-9]*(?:[_.\-/][A-Za-z0-9]+)+$")
_STATES = {"SUCCESS", "FAILED", "SKIPPED", "PARTIAL", "RUNNING"}
_MOST = 0.8  # of the values must fit


def _words(value: Any) -> bool:
    return isinstance(value, str) and len(value) > 12 and value.count(" ") >= 2


def learn(records: list[Record], is_name: Callable[[str], bool]) -> dict[str, str]:
    """{field: role} for the fields of one list whose names say nothing. A role that a named field already has is not given twice."""
    values: dict[str, list[Any]] = {}
    for r in records:
        for name, value in r.value.items():
            values.setdefault(name, []).append(value)
    known = {role for name in values for role in meaning.roles(name) | meaning.loose_roles(name)}
    out: dict[str, str] = {}
    for name, held in values.items():
        if meaning.roles(name) or meaning.loose_roles(name) or meaning.measure(name) or is_day(name):
            continue
        def most(fits: Callable[[Any], Any], held: list[Any] = held) -> bool:
            return sum(bool(fits(v)) for v in held) >= _MOST * len(held)
        texts = [v for v in held if isinstance(v, str)]
        tests: tuple[tuple[str, Callable[[], bool]], ...] = (
            ("day", lambda: most(is_day)),
            ("time", lambda: most(moment)),
            ("change_id", lambda: most(lambda v: isinstance(v, str) and _HASH.match(v))),
            ("job", lambda: most(lambda v: isinstance(v, str) and is_name(v))),
            ("status", lambda: most(lambda v: isinstance(v, str) and normalise(v) in _STATES)),
            ("level", lambda: most(lambda v: isinstance(v, str) and meaning.level(v)) and len(set(texts)) <= 8),
            ("message", lambda: most(_words)))
        role = next((role for role, fits in tests if role not in known and role not in out.values() and fits()), None)
        if role is None and "job" in out.values() and most(lambda v: isinstance(v, str) and is_name(v)) and "edge_to" not in known:
            role = "edge_to"
        if role:
            out[name] = role
    found = known | set(out.values())
    if "status" in found and found & {"time", "start", "end", "day"} and not found & {"job", "table", "service", "name"}:  # a list of outcomes says whose they are
        named = [n for n, held in values.items() if n not in out and not meaning.roles(n) and sum(isinstance(v, str) and bool(_IDENTIFIER.match(v)) for v in held) >= _MOST * len(held) and 2 * len(set(map(str, held))) <= len(held) + 1]
        if named:
            out[named[0]] = "job"
    return out
