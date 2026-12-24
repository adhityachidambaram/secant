"""Who depends on whom, from lists of parents or children, from edges, from jobs with inputs and outputs, or from the queries themselves."""
from __future__ import annotations

from typing import Any

from secant_court.sqlguard import inspect

from . import lines
from .entities import Entities
from .recognise import Said

_STORES = {"table", "view", "dataset", "topic", "file", "source", "seed", "snapshot", "bucket", "materialized_view", "materializedview", "relation", "queue", "collection", "object", "raw", "external_table"}
_CHILDREN = {"downstream", "consumers", "feeds", "children", "dependents", "used_by"}
_PARENTS = {"upstream", "depends_on", "dependencies", "parents", "inputs", "sources", "requires"}


class Graph:
    def __init__(self, entities: Entities) -> None:
        self.entities = entities
        self.parents: dict[str, dict[str, None]] = {}
        self.wrote: dict[str, dict[str, None]] = {}
        self.about: dict[str, dict[str, Any]] = {}
        self.stores: set[str] = set()
        self.queries: dict[str, str] = {}
        self.unsure: list[tuple[str, str]] = []  # neighbours whose direction the bundle does not say

    @property
    def known(self) -> bool:
        return any(self.parents.values()) or any(self.wrote.values()) or bool(self.unsure)

    def add(self, name: str) -> str:
        name = self.entities.add(name)
        self.parents.setdefault(name, {})
        return name

    def edge(self, parent: str, child: str) -> None:
        a, b = self.add(parent), self.add(child)
        if a != b:
            self.parents[b][a] = None

    def writes(self, job: str, table: str) -> None:
        job, table = self.add(job), self.add(table)
        if job != table:
            self.wrote.setdefault(job, {})[table] = None
            self.stores.add(table)

    # reading ------------------------------------------------------------------------------------------------------------------------------
    def read_node(self, s: Said) -> None:
        job, table = s.text("job"), s.text("table")
        name = job or table or s.text("name", "service") or s.named or s.text("id")
        if not name:
            return
        name = self.add(name)
        said = s.text("kind").lower().replace(" ", "_")
        if said in _STORES or (table and not job and not s.has("outputs")):
            self.stores.add(name)
        if job and table:
            self.writes(name, table)
        for child in s.many("outputs"):
            self.writes(name, child)
        for parent in s.many("upstream"):
            self.edge(parent, name)
        for child in s.many("downstream"):
            self.edge(name, child)
        about = self.about.setdefault(name, {})
        for role in ("region", "account", "api", "deadline"):
            if value := s.text(role):
                about.setdefault(role, value)
        if query := s.sql:
            self.read_query(name, query)
            self.queries.setdefault(name, query)

    def read_edge(self, s: Said) -> None:
        """a to b, or the job between them: source_table, target_table, job."""
        source, target, job = s.text("edge_from"), s.text("edge_to"), s.text("job")
        if job and job not in (source, target):
            self.edge(source, job)
            self.writes(job, target)
        else:
            self.edge(source, target)

    def read_neighbours(self, name: str, others: list[str], where: tuple[str, ...]) -> None:
        """{"report": ["mart"], "mart": ["staging"]}. When no word says whether these are parents or children, the direction is settled later."""
        words = {w.lower() for w in where}
        for other in others:
            if words & _CHILDREN:
                self.edge(name, other)
            elif words & _PARENTS:
                self.edge(other, name)
            else:
                self.unsure.append((self.add(name), self.add(other)))

    def read_text(self, text: str) -> str:
        """Takes the lines that draw a dependency (a -> b) out of a text and returns the rest."""
        rest = []
        for line in text.splitlines():
            for a, b in (edges := lines.arrows(line)):
                self.edge(a, b)
            if not edges:
                rest.append(line)
        return "\n".join(rest)

    def read_query(self, name: str, query: str) -> list[str]:
        """The tables a query reads are the parents of what it writes."""
        found = inspect(self.entities.query(query)).tables
        for table in found:
            if table.lower() != name.lower():
                self.edge(table, name)
        return found

    def settle(self, node: str | None, started: dict[str, str]) -> bool:
        """Neighbours without a stated direction are taken the way round that puts something above the alerted report, or that fits the times the jobs ran."""
        if not self.unsure:
            return False
        above, below = [(b, a) for a, b in self.unsure], list(self.unsure)

        def fits(edges: list[tuple[str, str]]) -> tuple[int, int]:
            ran = sum((started[a] < started[b]) - (started[a] > started[b]) for a, b in edges if a in started and b in started)
            return len({a for a, b in edges if b == node}) - len({b for a, b in edges if a == node}), ran
        for a, b in below if fits(below) > fits(above) else above:
            self.edge(a, b)
        self.unsure = []
        return True

    # the map the engine reads -------------------------------------------------------------------------------------------------------------
    def sinks(self) -> list[str]:
        """What nothing else reads."""
        read = {p for parents in self.parents.values() for p in parents} | {j for j, tables in self.wrote.items() if tables}
        return [n for n in self.parents if n not in read]

    def jobs(self) -> dict[str, dict]:
        """One entry per job with the tables it reads and writes. A thing that nobody is said to write is its own job."""
        writer: dict[str, list[str]] = {}
        for job, tables in self.wrote.items():
            for table in tables:
                writer.setdefault(table, []).append(job)
        for table in self.stores:  # a job directly above a table writes it
            if table not in writer and (makers := [p for p in self.parents[table] if p not in self.stores]):
                writer[table] = makers
                for job in makers:
                    self.wrote.setdefault(job, {})[table] = None
        out: dict[str, dict] = {}
        for name in self.parents:
            if name in writer:
                continue
            made = list(self.wrote.get(name, ())) or [name]
            read = {**self.parents[name], **{p: None for t in made if t != name for p in self.parents[t] if p != name and p not in made}}
            inputs = [t for p in read for t in (self.wrote.get(p) or [p])]
            about = self.about.get(name, {})
            out[name] = dict(inputs=[t for t in dict.fromkeys(inputs) if t not in made], outputs=made, region=about.get("region"), account=about.get("account"), api=about.get("api"),
                             **({"deadline": about["deadline"]} if about.get("deadline") else {}))
        return out
