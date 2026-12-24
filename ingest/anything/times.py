"""Any way of writing a moment, as one: ISO text on the UTC clock, without an offset."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

_FORMATS = ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d", "%d/%b/%Y:%H:%M:%S %z", "%d/%b/%Y %H:%M:%S", "%d %b %Y %H:%M:%S", "%d %b %Y %H:%M", "%d %B %Y %H:%M:%S",
            "%d %B %Y %H:%M", "%d %B %Y", "%d %b %Y", "%b %d, %Y %H:%M:%S", "%b %d, %Y %H:%M", "%B %d, %Y %H:%M:%S", "%B %d, %Y %H:%M", "%B %d, %Y", "%b %d, %Y", "%b %d %Y %H:%M:%S",
            "%a %b %d %H:%M:%S %Y %z", "%a %b %d %H:%M:%S %Y", "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S", "%Y%m%dT%H%M%S", "%Y%m%d %H:%M:%S", "%Y%m%d%H%M%S",
            "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%m/%d/%Y", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y",
            "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %I:%M %p", "%Y-%m-%d %I:%M %p", "%Y-%m-%d %I:%M:%S %p")
_NAMED_ZONE = re.compile(r"\s*\(?\b(UTC|GMT|Z)\b\)?$", re.I)
_ISO = r"\d{4}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d(?:[.,]\d+)?)?(?:\s?(?:Z|UTC|[+-]\d\d:?\d\d))?)?"
STAMP = re.compile(rf"{_ISO}|\d{{4}}/\d\d/\d\d[ T]\d\d:\d\d(?::\d\d)?|\d\d/[A-Z][a-z]{{2}}/\d{{4}}:\d\d:\d\d:\d\d(?: [+-]\d{{4}})?|[A-Z][a-z]{{2}} [ \d]\d \d\d:\d\d:\d\d(?: \d{{4}})?")
DAY = re.compile(r"^\d{4}-?\d\d-?\d\d$")
_SECONDS = ((1e8, 1e11, 1.0), (1e11, 1e14, 1e3), (1e14, 1e17, 1e6), (1e17, 1e20, 1e9))  # seconds, milliseconds, microseconds, nanoseconds since 1970


def _of_number(value: float) -> datetime | None:
    unit = next((unit for low, high, unit in _SECONDS if low <= value < high), None)
    return datetime.fromtimestamp(value / unit, timezone.utc) if unit else None


def _of_text(text: str) -> datetime | None:
    text = _NAMED_ZONE.sub("+00:00", text.strip()).replace(",", ".") if re.match(r"\d{4}-\d\d-\d\d", text.strip()) else _NAMED_ZONE.sub(" +0000", text.strip())
    if re.fullmatch(r"\d{9,19}(\.\d+)?", text) and not re.fullmatch(r"(19|20)\d{6}(\d{6})?", text):
        return _of_number(float(text))
    try:
        return datetime.fromisoformat(re.sub(r"\s+([+-]\d\d:?\d\d)$", r"\1", text))
    except ValueError:
        pass
    squeezed = re.sub(r"\s+", " ", text)
    for form in _FORMATS:
        for said in (squeezed, squeezed.removesuffix(" +0000")):
            try:
                return datetime.strptime(said, form)
            except ValueError:
                continue
    return None


def moment(value: Any) -> str | None:
    """The moment a field names, or None when it names none."""
    if isinstance(value, dict):
        value = value.get("value", value.get("seconds"))
    if isinstance(value, bool) or value in (None, ""):
        return None
    try:
        found = value if isinstance(value, datetime) else _of_number(float(value)) if isinstance(value, (int, float)) else _of_text(str(value))
    except (ValueError, OverflowError, OSError):
        return None
    if found is None:
        return None
    if found.tzinfo:
        found = found.astimezone(timezone.utc).replace(tzinfo=None)
    return found.isoformat(timespec="seconds") if 1990 <= found.year <= 2100 else None


def day(value: Any) -> str | None:
    """The calendar day a field names. Only a value that is a day, not any moment."""
    found = moment(value) if isinstance(value, str) and len(value.strip()) <= 10 else moment(value)
    return found[:10] if found else None


def is_day(value: Any) -> bool:
    return isinstance(value, str) and bool(DAY.match(value.strip())) and moment(value) is not None
