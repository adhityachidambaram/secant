"""Measurements by table and day, readings by minute, and totals from an independent source."""
from __future__ import annotations

import csv
import io
import re
from collections import Counter
from datetime import date, timedelta
from typing import Any

from . import meaning
from .entities import Entities
from .recognise import Said
from .times import moment

_SHARES = ("dup_share", "null_share")
_NOT_A_MEASURE = ("value", "baseline", "metric")


class Measured:
    def __init__(self, entities: Entities, node: str, day: str) -> None:
        self.entities, self.node, self.day = entities, node, day
        self.tables: dict[str, dict[str, dict[str, Any]]] = {}
        self.usual: dict[str, dict[str, float]] = {}
        self.readings: dict[tuple[str, str], list[tuple[str, float]]] = {}
        self.files: dict[str, set[str]] = {}
        self.file = ""  # review R2: the files each owner's readings came from
        self.assumed: list[str] = []
        self.counted: dict[str, dict[str, int]] = {}

    def count(self, table: str, day: str, rows: float) -> None:
        """The number of rows a run says it wrote."""
        self.counted.setdefault(table, {})[day] = int(rows)

    def _keep_counts(self) -> None:
        """A row count alone can show that a table is damaged. It can't show that a table is sound, so a usual one is left out."""
        for table, days in self.counted.items():
            others = [n for d, n in days.items() if d != self.day]
            if table not in self.tables and self.day in days and others and not min(others) <= days[self.day] <= max(others):
                self.tables[table] = {d: dict(rows=n) for d, n in sorted(days.items())}

    def read(self, s: Said) -> None:
        self.file = str(s.where[0]) if s.where else ""
        said = s.text("metric") or ("" if s.has("job", "table") else s.text("name"))
        owner = self._owner(s, said)
        at = s.when("day") or s.when("time", "start", "end")
        names = s.get("columns")
        names = re.split(r"\s*[|,;]\s*", names) if isinstance(names, str) and re.search(r"[|,;]", names) else names
        if isinstance(names, list) and at and all(isinstance(x, str) for x in names):
            self._put(owner, "columns", at, names)
        if days := s.days:
            for d, value in days.items():
                if (n := meaning.number(value)) is not None:
                    self._put(owner, self._measure(said or s.named or s.where[-1], owner), moment(d), n)
            return
        if isinstance(series := s.record.value.get("series"), list):
            name = self._measure(said or s.named or s.where[-1], owner)
            for back, value in enumerate(reversed(series)):
                self._put(owner, name, f"{date.fromisoformat(self.day) - timedelta(days=back)}T00:00:00", float(value))
            self.assumed.append(f"the values of {name} have no dates; the last one is taken as {self.day}")
            return
        values = {k: v for k, v in s.measured.items() if not meaning.roles(k) & {"region", "api", "account"}}
        single = next((meaning.number(v) for v in s.all("value", "observed") if meaning.number(v) is not None), None) if said else None
        found = {self._measure(said, owner): single} if single is not None else {self._measure(k, owner): v for k, v in values.items() if not meaning.roles(k) & set(_NOT_A_MEASURE)}
        for name, value in found.items():
            self._put(owner, name, at or f"{self.day}T00:00:00", value)
            usual = next((meaning.number(v) for v in s.all("baseline", "expected") if meaning.number(v) is not None), None)
            if usual is not None and len(found) == 1:
                self.usual.setdefault(owner, {})[name] = usual

    def _owner(self, s: Said, said: str) -> str:
        for value in s.all("table", "job", "service", "name", "id"):
            if isinstance(value, str) and (known := self.entities.find(value)):
                return known
        if s.named and (known := self.entities.find(s.named)):
            return known
        if named := self.entities.named_in(f"{said.replace('.', ' ').replace(':', ' ')} {' '.join(s.where)}"):
            return named[0]
        stated = s.text("table", "job", "service") or (s.named if s.named and not meaning.measure(s.named) and not meaning.place((s.named,)) else "")
        return self.entities.add(stated) if stated else self.node

    def _measure(self, said: str, owner: str) -> str:
        name = meaning.spelled(said)
        for way in (meaning.spelled(owner), meaning.spelled(owner).rpartition(".")[2]):
            name = name.replace(way, "").strip("._") or name
        return meaning.measure(name.rpartition(".")[2]) or meaning.measure(name) or name.replace(".", "_")

    def _put(self, owner: str, name: str, at: str | None, value: Any) -> None:
        if at is None:
            return
        if name in _SHARES and isinstance(value, float) and value > 1:
            value /= 100
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        self.readings.setdefault((owner, name), []).append((at, value))
        self.files.setdefault(owner, set()).add(self.file)

    def finish(self) -> str | None:
        """Several readings a day are telemetry and are returned as the text of telemetry.csv; one a day describes the table's day."""
        fast = {}
        for key, values in self.readings.items():
            most = max(Counter(at[:10] for at, _ in values).values())
            if most > 2 and all(isinstance(v, (int, float)) for _, v in values) and len({at for at, _ in values}) > 2:
                fast[key] = values
                continue
            for at, value in sorted(values, key=lambda x: x[0]):
                self.tables.setdefault(key[0], {}).setdefault(at[:10], {})[key[1]] = value
        for table, usual in self.usual.items():
            if set(self.tables.get(table, {})) == {self.day}:
                self.tables[table]["usual"] = usual
        self._keep_counts()
        if not fast:
            return None
        out, times = io.StringIO(), sorted({at for values in fast.values() for at, _ in values})
        by_key = {key: dict(values) for key, values in fast.items()}
        rows = csv.writer(out, lineterminator="\n")
        rows.writerow(["time", *(f"{node}_{name.replace('_', '-')}" for node, name in by_key)])
        rows.writerows([at, *(values.get(at, "") for values in by_key.values())] for at in times)
        return out.getvalue()


def reference_totals(found: list[Said]) -> dict[str, float]:
    """{day: value} from a ledger, a settlement or a control total."""
    out: dict[str, float] = {}
    for s in found:
        totals = {k: n for k, v in s.days.items() if (n := meaning.number(v)) is not None}
        at = s.when("day") or s.when("time")
        value = next((n for v in s.all("expected", "value", "observed") if (n := meaning.number(v)) is not None), None)
        if value is None and at:
            value = next(iter(s.measured.values()), None)
        if at and value is not None:
            totals[at[:10]] = value
        out.update({(moment(k) or k)[:10]: v for k, v in totals.items()})
    return out
