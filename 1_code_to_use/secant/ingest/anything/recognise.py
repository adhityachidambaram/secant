"""Say what each record is. Where it stands is a hint; what it holds decides."""
from __future__ import annotations

import re
from typing import Any

from secant_court.status import normalise

from . import meaning
from .sources import Record
from .times import is_day, moment

_ENTITY = ("job", "table", "service", "name")
_RUN_STATES = {"SUCCESS", "FAILED", "SKIPPED", "PARTIAL", "RUNNING"}
_SQL = re.compile(r"^\s*(?:--[^\n]*\n\s*|/\*(?:[^*]|\*(?!/))*+\*/\s*)*+(?:with|select|insert\s+into|create\s+(?:or\s+replace\s+)?(?:temp\w*\s+)?(?:table|view)|merge\s+into|update\s+\w)\b", re.I | re.S)
_COARSE = set(meaning.NAMES["coarse"])
KINDS = ("alert", "run", "change", "log", "metric", "edge", "node", "past", "reference", "sql", "health", "config", "answer")


class Said:
    """A record by meaning: asks for a role and gets the value, whatever the field is called."""

    def __init__(self, record: Record, learned: dict[str, str] | None = None) -> None:
        self.record, self.where, self.named = record, record.where, record.named
        learned = learned or {}
        self._by_role: dict[str, list[tuple[int, str, Any]]] = {}
        if record.named and is_day(record.named):
            self.named = None
            self._by_role["day"] = [(0, 0, "", record.named)]
        self.place = meaning.place(record.where)
        for order, (name, value) in enumerate(record.value.items()):
            depth = name.count(".")
            for role in meaning.roles(name):
                role = "title" if role == "change_id" and meaning.is_sentence(value) else role  # change: "Removed a role from ..." says what was changed
                self._by_role.setdefault(role, []).append((depth + 5 * (name.rpartition(".")[2] in _COARSE), order, name, value))
            for role in () if meaning.roles(name) else meaning.loose_roles(name):
                self._by_role.setdefault(role, []).append((depth + 10, order, name, value))
            if name in learned:
                self._by_role.setdefault(learned[name], []).append((depth + 20, order, name, value))
        for found in self._by_role.values():
            found.sort(key=lambda x: (x[0], x[1]))

    def all(self, *wanted: str) -> list[Any]:
        return [value for role in wanted for *_, value in self._by_role.get(role, ())]

    def get(self, *wanted: str) -> Any:
        return next(iter(self.all(*wanted)), None)

    def names(self, *wanted: str) -> list[str]:
        """The field names that hold these roles."""
        return [name for role in wanted for _, _, name, _ in self._by_role.get(role, ()) if name]

    def has(self, *wanted: str) -> bool:
        return any(role in self._by_role for role in wanted)

    def text(self, *wanted: str) -> str:
        return next((str(v).strip() for v in self.all(*wanted) if isinstance(v, (str, int)) and not isinstance(v, bool) and str(v).strip()), "")

    def when(self, *wanted: str) -> str | None:
        return next((at for v in self.all(*wanted) if (at := moment(v))), None)

    def many(self, *wanted: str) -> list[str]:
        """Names in a list, in "a, b", or as the text of small records."""
        out: list[str] = []
        for value in self.all(*wanted):
            for item in value if isinstance(value, list) else re.split(r"\s*[,;]\s*", value) if isinstance(value, str) else []:
                if isinstance(item, dict):
                    item = Said(Record({meaning.spelled(k): v for k, v in item.items()}, ())).text("table", "job", "name", "id", "service", "files")
                if isinstance(item, str) and item.strip():
                    out.append(item.strip())
        return list(dict.fromkeys(out))

    @property
    def state(self) -> str | None:
        """How a run ended, when the record says so in any way."""
        for value in self.all("status"):
            if isinstance(value, bool):
                return "SUCCESS" if value else "FAILED"
            if (state := normalise(value)) in _RUN_STATES:
                return "FAILED" if state == "SUCCESS" and self.text("error") else state
            if any(normalise(word) in _RUN_STATES for word in state.split("_")):  # success_with_warnings
                return state
        code = meaning.number(self.get("exit_code"))
        return None if code is None else "FAILED" if code else "SUCCESS"

    @property
    def sql(self) -> str | None:
        return next((v for v in self.all("sql") if isinstance(v, str) and _SQL.match(v)), None)

    @property
    def days(self) -> dict[str, Any]:
        """{"2026-12-20": 1000, ...}: values by day."""
        return {k: v for k, v in self.record.value.items() if is_day(k)}

    @property
    def measured(self) -> dict[str, Any]:
        """Fields that measure something: {field name: number}."""
        out = {}
        for name, value in self.record.value.items():
            kinds = meaning.roles(name)
            if kinds & {"id", "change_id", "exit_code", "time", "start", "end", "day", "fired", "level", "status", "files", "deadline", "expected", "observed", "baseline"}:
                continue
            if (n := meaning.number(value)) is not None and not is_day(str(value)):
                out[name] = n
        return out


def is_query(text: str) -> bool:
    return bool(_SQL.match(text))


def _points(s: Said) -> dict[str, float]:
    """How much the content alone speaks for each kind."""
    text, at, thing = s.has("message", "title", "error"), s.has("time", "start", "fired"), s.has(*_ENTITY) or bool(s.named)
    state, level = s.state, meaning.level(s.get("level")) if s.has("level") else None
    pair = s.has("before") and s.has("after")
    numbers, day = s.measured, s.has("day") or bool(s.days)
    only_named = s.place == "lineage" and thing and not (at or day or state or text or numbers)
    p = dict.fromkeys(KINDS, 0.0)
    p["log"] = (1.0 * bool(level) + 1.0 * at + 0.5 * thing) if text and at else 0.0
    p["run"] = (2.0 + 1.0 * at + 0.5 * s.has("end") + 0.5 * day - 1.5 * bool(level) - 1.0 * s.has("diff", "files")) if state and thing else 0.0
    p["change"] = (1.5 * s.has("change_id") + 1.5 * s.has("diff", "files") + 1.5 * pair + 1.0 * s.has("author") + 0.5 * at - 1.0 * bool(level) - 1.0 * bool(state and s.has("start", "end"))
                   if (text or pair) and (s.has("change_id", "diff", "files") or pair or s.has("author")) else 0.5 * (text and (at or thing)))
    p["metric"] = (1.5 + 1.0 * s.has("metric") + 0.5 * at + 0.5 * day - 1.0 * bool(level)) if (numbers and (thing or s.has("metric") or day)) or len(s.days) > 1 else 0.0
    p["edge"] = 2.5 if len(s.record.value) <= 5 and all(isinstance(s.get(r), str) for r in ("edge_from", "edge_to")) and not text and (not pair or s.place == "lineage") else 0.0
    p["node"] = 2.5 if (thing or s.has("id")) and any(isinstance(v, list) for v in s.all("upstream", "downstream", "outputs")) else 1.0 + 0.6 * sum(s.has(r) for r in ("region", "account", "api", "deadline", "upstream", "outputs", "downstream")) if thing and s.has("upstream", "outputs", "downstream", "region", "account", "deadline", "kind") and not (at or day or state) else 1.0 * only_named
    p["past"] = (2.5 if s.has("fix", "answer") and s.has("title", "message", "id") else 0.5 * text) + 1.5 * (s.has("signature") and text and not at)
    p["sql"] = 2.0 if s.sql else 0.0
    p["reference"] = 1.0 if numbers and (day or s.has("day", "time")) or len(s.days) else 0.5 * s.has("expected")
    p["alert"] = 1.0 * bool(meaning.severity(s.get("level")) if s.has("level") else None) + 1.5 * s.has("fired") + 0.5 * s.has("title") + 1.0 * s.has("observed", "expected") if text or s.has("observed") else 0.0
    p["health"] = 1.0 if text else 0.0
    p["config"] = 0.1
    return p


_HINTS = {"alert": ("alert",), "log": ("log",), "run": ("run",), "change": ("change",), "audit": ("log", "change"), "metric": ("metric",), "lineage": ("node", "edge"), "past": ("past",),
          "reference": ("reference",), "config": ("config",), "sql": ("sql",), "health": ("health",), "answer": ("answer",)}


def kind_of(s: Said) -> str | None:
    """The kind this record most likely is, or None when nothing fits."""
    if s.place == "answer":
        return "answer"
    if s.place == "timeline" and (said := s.text("title", "message")):
        return "change" if meaning.tells_a_change(said) else "log"
    points = _points(s)
    for hinted in _HINTS.get(s.place or "", ()):
        if points[hinted] > 0:
            points[hinted] += 2.0
    if s.place == "data":
        return None
    if len(s.where) == 1 and s.place in (None, "alert") and points["alert"]:
        points["alert"] += 1.5
    best = max(points, key=lambda k: (points[k], -KINDS.index(k)))
    return best if points[best] >= 1.5 else None
