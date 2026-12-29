"""May a stored query be replayed? Decided from the database's own parser, not from a pattern.

A replay is proof only if running the query twice gives the same answer. So a query that writes is never run, one that
draws random values or reads the table it writes is never used as proof, and one that reads the clock runs with the clock
stopped at the moment of the original run."""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from functools import lru_cache

import duckdb

CLOCK = {"now", "today", "current_date", "current_timestamp", "current_time", "get_current_timestamp", "get_current_time",
         "transaction_timestamp", "current_localtimestamp", "current_localtime", "localtimestamp", "localtime"}
UNREPEATABLE = {"sample", "random", "setseed", "uuid", "uuidv4", "uuidv7", "gen_random_uuid", "nextval", "currval", "txid_current",
                "current_connection_id", "current_transaction_id", "current_query_id"}
WHO = {"current_user", "session_user", "current_role", "current_setting"}  # the answer depends on who runs it, or on that session's settings
SAFE_TABLE_FUNCTIONS = {"range", "generate_series", "unnest", "repeat"}
_local = threading.local()


@dataclass(frozen=True)
class Eligibility:
    """verdict: replayable, clock (replayable once the clock is stopped), unrepeatable, writes, outside, unreadable."""

    verdict: str
    reason: str = ""
    functions: frozenset[str] = frozenset()
    tables: frozenset[str] = frozenset()
    columns: frozenset[str] = frozenset()
    takes_all_columns: bool = False

    @property
    def runs(self) -> bool:
        return self.verdict in ("replayable", "clock")

    @property
    def refused(self) -> bool:
        return self.verdict in ("writes", "outside")


@dataclass
class _Found:
    functions: set[str] = field(default_factory=set)
    table_functions: set[str] = field(default_factory=set)
    tables: set[str] = field(default_factory=set)
    named_queries: set[str] = field(default_factory=set)
    columns: set[str] = field(default_factory=set)
    star: bool = False

    def walk(self, node) -> None:
        if isinstance(node, list):
            for item in node:
                self.walk(item)
        elif isinstance(node, dict):
            if isinstance(node.get("sample"), dict):  # USING SAMPLE and TABLESAMPLE: another draw on every run
                self.functions.add("sample")
            if node.get("type") == "BASE_TABLE":
                self.tables.add(str(node.get("table_name")).lower())
            elif node.get("type") == "TABLE_FUNCTION":
                self.table_functions.add(str((node.get("function") or {}).get("function_name")).lower())
            elif node.get("class") == "FUNCTION":
                self.functions.add(str(node.get("function_name")).lower())
            elif node.get("class") == "COLUMN_REF":
                name = str((node.get("column_names") or [""])[-1]).lower()
                (self.functions if name in CLOCK | WHO else self.columns).add(name)
            elif node.get("class") == "STAR":
                self.star = True
            self.columns |= {str(name).lower() for name in node.get("using_columns") or []}
            if "cte_map" in node:
                self.named_queries |= {str(entry.get("key")).lower() for entry in (node["cte_map"] or {}).get("map", [])}
            for value in node.values():
                self.walk(value)


def _parser() -> duckdb.DuckDBPyConnection:
    if not hasattr(_local, "parser"):
        _local.parser = duckdb.connect(config={"threads": 1})
        _local.parser.execute("SET enable_external_access = false")
    return _local.parser


def _tree(text: str) -> dict:
    return json.loads(_parser().execute("SELECT json_serialize_sql(?)", [text.rstrip(";")]).fetchone()[0])


@lru_cache(maxsize=2048)
def inspect(sql: str) -> Eligibility:
    text = (sql or "").strip()
    try:
        statements = _parser().extract_statements(text)
    except duckdb.Error as exc:
        return Eligibility("unreadable", f"the parser does not accept it: {str(exc).splitlines()[0][:120]}")
    kinds = [str(s.type).rsplit(".", 1)[-1] for s in statements]
    if len(kinds) != 1 or kinds[0] != "SELECT":
        return Eligibility("writes", f"not a single read-only query ({', '.join(kinds) or 'empty'})")
    tree = _tree(text)
    if tree.get("error"):
        return Eligibility("writes", "not a plain SELECT")
    found = _Found()
    found.walk(tree)
    parts = dict(functions=frozenset(found.functions), tables=frozenset(found.tables - found.named_queries), columns=frozenset(found.columns), takes_all_columns=found.star)
    if outside := sorted(found.table_functions - SAFE_TABLE_FUNCTIONS):
        return Eligibility("outside", f"reads outside the snapshot ({', '.join(outside)})", **parts)
    if drawn := sorted(found.functions & UNREPEATABLE):
        return Eligibility("unrepeatable", f"{', '.join(drawn)}() gives a new value on every run", **parts)
    if who := sorted(found.functions & WHO):
        return Eligibility("unrepeatable", f"{', '.join(who)} depends on who runs it, so the copy may not see the same rows", **parts)
    if clock := sorted(found.functions & CLOCK):
        return Eligibility("clock", f"reads the clock ({', '.join(clock)})", **parts)
    return Eligibility("replayable", **parts)


@lru_cache(maxsize=512)
def _meaning(sql: str) -> str | None:
    """The parsed query without text positions, so comments and layout do not count. None when it does not parse."""
    def bare(node):
        if isinstance(node, dict):
            return {k: bare(v) for k, v in node.items() if k != "query_location"}
        return [bare(v) for v in node] if isinstance(node, list) else node
    if inspect(sql).verdict == "unreadable":
        return None
    tree = _tree(sql.strip())
    return None if tree.get("error") else json.dumps(bare(tree), sort_keys=True)


def same_meaning(a: str, b: str) -> bool:
    return a.split() == b.split() or ((left := _meaning(a)) is not None and left == _meaning(b))
