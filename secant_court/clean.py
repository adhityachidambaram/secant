"""One unreadable value costs that value and not the investigation. What is left out is reported; nothing is repaired or guessed."""
from __future__ import annotations

from datetime import date, datetime
from math import isfinite
from typing import Any

from .words import norm_ts

_MEASURES, _LISTS = ("rows", "mean", "dup_share"), ("columns", "cats")


def number(value: Any) -> float | None:
    """A finite number, also when it was written as text."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        found = float(value)
    except (ValueError, OverflowError):
        return None
    return None if not isfinite(found) else found if isinstance(value, str) else value


def text(value: Any) -> str:
    return value if isinstance(value, str) else str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else ""


def names(value: Any) -> list[str]:
    return [v for v in value if isinstance(v, str) and v] if isinstance(value, (list, tuple)) else []


def moment(value: Any) -> str:
    """The time on our one clock, or nothing when it is no time."""
    try:
        found = norm_ts(value)
        datetime.fromisoformat(found)
    except (TypeError, ValueError):
        return ""
    return found


def is_day(value: Any) -> bool:
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def job(meta: dict) -> dict:
    return {**meta, "inputs": names(meta.get("inputs")), "outputs": names(meta.get("outputs")), **{k: text(meta[k]) or None for k in ("region", "account", "api", "deadline") if k in meta}}


def ledger(given: Any, flags: list[str]) -> dict[str, float]:
    given = given if isinstance(given, dict) else {}
    kept = {str(day): n for day, value in given.items() if (n := number(value)) is not None}
    if lost := sorted(str(day) for day in given if str(day) not in kept):
        flags.append(f"ledger.json: no readable number for {', '.join(lost[:3])}{' and others' if len(lost) > 3 else ''}")
    return kept


def metrics(given: Any, flags: list[str]) -> dict[str, dict[str, dict]]:
    """A day whose row count can't be read is left out, since a missing count would look like an empty table."""
    kept: dict[str, dict[str, dict]] = {}
    lost = 0
    for table, days in given.items() if isinstance(given, dict) else ():
        if not isinstance(days, dict):
            lost += 1
            continue
        kept[table] = {}
        for day, measured in days.items():
            if not isinstance(measured, dict) or "rows" in measured and number(measured["rows"]) is None:
                lost += 1
                continue
            numbers = {k: number(measured[k]) for k in _MEASURES if k in measured}
            lost += sum(n is None for n in numbers.values())
            lists = {k: [v for v in measured[k] if isinstance(v, (str, int, float))] if isinstance(measured[k], list) else [] for k in _LISTS if k in measured}
            kept[table][day] = {k: v for k, v in {**measured, **numbers, **lists}.items() if k not in _MEASURES or v is not None}
    if lost:
        flags.append(f"metrics.json: {lost} unreadable measurement(s) left out")
    return kept
