"""The jobs, tables and services of one incident, and every way its records write their names."""
from __future__ import annotations

import re

from ..sql_files import plain_sql

_FILE_END = re.compile(r"\.(py|sql|ya?ml|json|csv|log|txt|tf|sh|js|java|parquet)$", re.I)
_ADDRESS = re.compile(r"/(?:tables|datasets|jobs|topics|subscriptions|dags|tasks|services|instances|buckets)/([^/]+)$")
_DBT = re.compile(r"^(?:model|seed|snapshot|source|exposure|analysis|operation|test)\.[^.]+\.(?=[^.])")  # model.shop.orders is dbt's name for orders
_PART = r"(?:`[^`]+`|\"[^\"]+\"|\[[^\]]+\]|[\w$-]+)"
_TABLE_IN_QUERY = re.compile(rf"\b(from|join)(\s+)((?:{_PART}\s*\.\s*)*{_PART})(?!\s*\()", re.I)
_NO_TABLE = re.compile(r"\b(?:extract|trim|substring|overlay)\s*\([^()]*$", re.I)
_ALIAS = re.compile(r"\s+(?:as\s+)?(?!(?:on|using|where|join|left|right|inner|outer|full|cross|natural|group|order|having|limit|union|except|intersect|qualify|window|tablesample|for|asof|semi|anti|lateral)\b)[a-z_\"`]", re.I)


def _plain(name: str) -> str:
    return re.sub(r"[^a-z0-9.]+", "_", name.lower()).strip("_.")


def _bare(name: str) -> str:
    return _DBT.sub("", re.sub(r"[`\"\[\]]", "", name).strip().strip("'"))


def _ways(name: str) -> tuple[list[str], list[str]]:
    """The whole name in each spelling, and its shorter ends: project.sales.orders; sales.orders and orders."""
    name = _FILE_END.sub("", _bare(name))
    address = _ADDRESS.search(name)
    last = name.rpartition("/")[2]
    last = last.rpartition(":")[2] if "." in last.rpartition(":")[2] else last  # project:dataset.table, but dashboard:orders is not the table orders
    parts = _plain(last).split(".")
    whole = [_plain(name), *([_plain(address.group(1))] if address else []), ".".join(parts)]
    return list(dict.fromkeys(whole)), [".".join(parts[i:]) for i in range(1, len(parts))]


def _agree(a: str, b: str) -> bool:
    """raw.orders may be project.raw.orders or just orders, and never mart.orders."""
    return f".{a}".endswith(f".{b}") or f".{b}".endswith(f".{a}")


class Entities:
    def __init__(self) -> None:
        self.names: dict[str, None] = {}
        self._rows: dict[str, str] = {}
        self._whole: dict[str, str] = {}
        self._part: dict[str, set[str]] = {}
        self._written: dict[str, str] = {}
        self._pattern: re.Pattern[str] | None = None

    def rows_of(self, tables: list[str]) -> None:
        """Tables whose rows came with the incident. They keep the name they have in their database, because the queries run on them."""
        self._rows |= {_ways(t)[0][-1]: t for t in tables}

    def add(self, name: str) -> str:
        """The name under which this thing is already known, or this name from now on."""
        if known := self.find(name):
            return known
        whole, ends = _ways(name)
        table = self._table(name)
        stored = table if table and table not in self.names else _bare(name) or name
        self.names[stored], self._written[stored], self._pattern = None, whole[-1], None
        self._whole |= {way: stored for way in (_ways(stored)[0][-1], *whole)}
        for way in ends:
            self._part.setdefault(way, set()).add(stored)
        return stored

    def find(self, said: str) -> str | None:
        """The known thing a field means, however it is written; None when it is unknown or could be two things."""
        whole, ends = _ways(str(said))
        for way in whole:
            if known := self._whole.get(way):
                return known
        for way in whole:
            if len(found := self._part.get(way, ())) == 1:
                return next(iter(found))
        return next((known for way in ends if (known := self._whole.get(way)) and _agree(whole[-1], self._written[known])), None)

    def named_in(self, text: str) -> list[str]:
        """The known things a text names, in the order they appear. Longer names win over names inside them."""
        if not self.names or not text:
            return []
        if self._pattern is None:
            ways = sorted({w for w in (*self._whole, *self._part) if len(w) > 2}, key=len, reverse=True)
            self._pattern = re.compile(r"(?<![a-z0-9_])(" + "|".join(re.escape(w).replace("_", r"[_\-\s:]") for w in ways) + r")(?![a-z0-9_])") if ways else re.compile("(?!x)x")
        return list(dict.fromkeys(n for m in self._pattern.finditer(text.lower()) if (n := self.find(m.group(1)))))

    def _table(self, name: str) -> str | None:
        whole, ends = _ways(name)
        return next((self._rows[way] for way in (*whole, *ends) if way in self._rows), None)

    def query(self, text: str | None) -> str:
        """A stored query as the copy can run it: `project.sales.orders` becomes the name that this table has there."""
        sql = plain_sql(text)

        def one(m: re.Match[str]) -> str:
            path = re.sub(r"[`\"\[\]\s]", "", m.group(3))
            table = self._table(path) or path
            if _NO_TABLE.search(sql[:m.start()]) or table == m.group(3) and "." not in table:
                return m.group(0)
            last = path.rpartition(".")[2]
            alias = "" if table == last or _ALIAS.match(sql, m.end()) else f' AS "{last}"'
            return f'{m.group(1)}{m.group(2)}"{table}"{alias}'
        return _TABLE_IN_QUERY.sub(one, sql).replace("`", '"')
