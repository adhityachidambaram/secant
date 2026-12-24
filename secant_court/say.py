"""How numbers, days and lists read in a sentence."""
from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

_KINDS = dict(api="the API", service="the region", access="the account", rule="the rule", table="the table")


def num(value: float | None) -> str:
    """Two decimals, or four significant digits for something small. Never the ten digits of a raw average."""
    if value is None:
        return "none"
    if float(value).is_integer():
        return f"{int(value):,}"
    return f"{value:,.2f}" if abs(value) >= 1 else f"{value:.4g}"


def percent(share: float) -> str:
    """One decimal, or two significant digits for a small share: 27.4%, 0.13%."""
    size = 100 * abs(share)
    return f"{round(size, 1):g}%" if size >= 1 or not size else f"{size:.2g}%"


def name(suspect: str) -> str:
    """What to call a suspect in a sentence, from its id."""
    kind, _, rest = suspect.partition(":")
    return f"{_KINDS.get(kind, kind)} {rest}" if rest else suspect


def listed(items: Iterable) -> str:
    words = [str(i) for i in items]
    return f"{', '.join(words[:-1])} and {words[-1]}" if len(words) > 1 else "".join(words)


def days(items: Iterable[str]) -> str:
    """'2026-12-17 to 2026-12-20' when nothing is missing in between, each day by name otherwise."""
    known = sorted(items)
    last = date.fromisoformat(known[0]) + timedelta(days=len(known) - 1) if known else None
    return f"{known[0]} to {known[-1]}" if len(known) > 2 and str(last) == known[-1] else listed(known)
