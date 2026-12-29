"""Any way of writing a moment, as one: ISO text on the UTC clock, without an offset."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

_FORMATS = ("%Y/%m/%d %H:%M:%S", "%Y/%m/%d %H:%M", "%Y/%m/%d", "%d/%b/%Y:%H:%M:%S %z", "%d/%b/%Y %H:%M:%S", "%d %b %Y %H:%M:%S", "%d %b %Y %H:%M", "%d %B %Y %H:%M:%S",
            "%d %B %Y %H:%M", "%d %B %Y", "%d %b %Y", "%b %d, %Y %H:%M:%S", "%b %d, %Y %H:%M", "%B %d, %Y %H:%M:%S", "%B %d, %Y %H:%M", "%B %d, %Y", "%b %d, %Y", "%b %d %Y %H:%M:%S",
            "%b %d %H:%M:%S %Y", "%a %b %d %H:%M:%S %Y %z", "%a %b %d %H:%M:%S %Y", "%a, %d %b %Y %H:%M:%S %z", "%a, %d %b %Y %H:%M:%S", "%Y%m%dT%H%M%S", "%Y%m%d %H:%M:%S", "%Y%m%d%H%M%S",
            "%m/%d/%Y %H:%M:%S", "%m/%d/%Y %H:%M", "%d/%m/%Y %H:%M:%S", "%d/%m/%Y %H:%M", "%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M", "%m/%d/%Y", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y",
            "%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y %I:%M %p", "%Y-%m-%d %I:%M %p", "%Y-%m-%d %I:%M:%S %p")
_NAMED_ZONE = re.compile(r"\s*\(?\b(UTC|GMT|Z)\b\)?$", re.I)
# auditor A8: clocks named by their letters, hours ahead of UTC. IST is India's here, CST the American one and BST the British summer: their most common use in logs.
_ZONES = {"IST": 5.5, "PST": -8, "PDT": -7, "MST": -7, "MDT": -6, "CST": -6, "CDT": -5, "EST": -5, "EDT": -4, "BST": 1, "WET": 0, "WEST": 1, "CET": 1, "CEST": 2, "EET": 2, "EEST": 3, "MSK": 3,
          "GST": 4, "PKT": 5, "SGT": 8, "HKT": 8, "AWST": 8, "JST": 9, "KST": 9, "AEST": 10, "AEDT": 11, "NZST": 12, "NZDT": 13}
_LETTERS = "|".join(sorted(_ZONES, key=len, reverse=True))
_CLOCK_NAME = re.compile(rf"(?<=\d)\s*\(?\b({_LETTERS}|UTC|GMT)\b\)?(?=$| \d{{4}}$)")
_ISO = rf"\d{{4}}-\d\d-\d\d(?:[T ]\d\d:\d\d(?::\d\d(?:[.,]\d+)?)?(?:\s?(?:Z|UTC|[+-]\d\d:?\d\d|(?:{_LETTERS})\b)|[+-]\d\d(?![\d:-]))?)?"
STAMP = re.compile(rf"{_ISO}|\d{{4}}/\d\d/\d\d[ T]\d\d:\d\d(?::\d\d)?(?:\s(?:{_LETTERS})\b)?|\d\d/[A-Z][a-z]{{2}}/\d{{4}}:\d\d:\d\d:\d\d(?: [+-]\d{{4}})?|[A-Z][a-z]{{2}} [ \d]\d \d\d:\d\d:\d\d(?: (?:UTC|GMT|{_LETTERS})(?= \d{{4}}\b))?(?: \d{{4}})?")
DAY = re.compile(r"^\d{4}-?\d\d-?\d\d$")
_SECONDS = ((1e8, 1e11, 1.0), (1e11, 1e14, 1e3), (1e14, 1e17, 1e6), (1e17, 1e20, 1e9))  # seconds, milliseconds, microseconds, nanoseconds since 1970


def _of_number(value: float) -> datetime | None:
    unit = next((unit for low, high, unit in _SECONDS if low <= value < high), None)
    return datetime.fromtimestamp(value / unit, timezone.utc) if unit else None


def _with_offset(m: re.Match[str]) -> str:
    hours = _ZONES.get(m.group(1), 0)
    return f" {'-' if hours < 0 else '+'}{int(abs(hours)):02d}{'30' if hours % 1 else '00'}"


def _of_text(text: str) -> datetime | None:
    if named := _CLOCK_NAME.search(text.strip()):  # "Mon Dec 21 10:00:00 IST 2026", as date writes it, and "2026-12-21 10:00:00 IST"
        text, at = text.strip(), _with_offset(named)
        bare = _of_text(f"{text[:named.start()]}{text[named.end():]}")
        return bare.replace(tzinfo=datetime.strptime(at.strip(), "%z").tzinfo) if bare and not bare.tzinfo else bare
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


_SLASHED = re.compile(r"(?<![\d/.-])(\d{1,2})([/.-])(\d{1,2})\2(20\d\d)(?![\d/-])")


def one_way_round(text: str) -> tuple[str, str | None]:
    """Auditor A8: 03/04/2026 is the 3rd of April or the 4th of March, and a file writes all its dates the same way. A 13th or later in it shows which. Then every
    such date of the file is written out as year, month, day. Returns the text and, when no date of the file shows which, a word about how they are read."""
    found = [(int(a), mark, int(b)) for a, mark, b, _ in _SLASHED.findall(text) if 0 < int(a) <= 31 and 0 < int(b) <= 31]
    if not found:
        return text, None
    day_first, month_first = any(a > 12 for a, _, _ in found), any(b > 12 for _, _, b in found)
    if day_first and month_first:
        return text, "dates of both kinds, day first and month first"
    if not (day_first or month_first):
        if any(mark == "/" and a != b for a, mark, b in found):
            return text, "no date after the 12th shows whether the day or the month comes first; 03/04/2026 is read as March 4"
        return text, None

    def written(m: re.Match[str]) -> str:
        first, second = int(m.group(1)), int(m.group(3))
        month, of_month = (second, first) if day_first else (first, second)
        return f"{m.group(4)}-{month:02d}-{of_month:02d}" if 0 < month <= 12 and 0 < of_month <= 31 else m.group(0)
    return _SLASHED.sub(written, text), None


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
