"""Files too large to hold: read once, line by line, under a fixed memory ceiling, keeping what an investigation needs.

What is kept, and how the rest is thinned, depends on what the lines are:
  requests (one span a line)    whole requests: a request is kept or dropped with all its spans, by a hash of its trace id
  readings (Prometheus text)    whole scrapes: every series at a kept moment, by a hash of the moment
  rows (CSV, TSV)               every 2nd, 4th, 8th ... row, so the series keeps its shape
  log lines and other records   every warning and error, then every 2nd, 4th ... of the other lines
When the kept lines pass the ceiling, the share kept is halved and what no longer fits that share is dropped; so the result is the same as if
the smaller share had been chosen from the start. Every line is still counted. An index of byte offsets, line numbers and times lets a later
step read any range of the file again without reading the rest."""
from __future__ import annotations

import gzip
import re
import zlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO

from . import spans
from .times import STAMP, moment

KEPT_BYTES = 24_000_000  # the ceiling for kept lines; the reader's own memory comes on top
IMPORTANT_BYTES = 8_000_000  # of which warnings and errors may take this much before they are thinned too
INDEX_EVERY = 8_000_000  # bytes between two entries of the index
_IMPORTANT = re.compile(rb"\b(ERROR|ERR|FATAL|CRIT(?:ICAL)?|WARN(?:ING)?|PANIC|EXCEPTION|Traceback|failed|failure|timed? ?out|refused|denied)\b|\"status\"\s*:\s*5\d\d|\b5\d\d\b", re.I)
_TRACE = re.compile(rb'"trace(?:_?id|Id|ID)?"\s*:\s*"([^"]+)"')
_PROM_TIME = re.compile(rb"\s(-?\d{10,})\s*$")


@dataclass
class Thinned:
    """Lines kept at one share: a line is kept while its key, hashed or counted, falls in the share."""
    level: int = 0
    lines: list[tuple[int, int, bytes]] = field(default_factory=list)  # (line number, key, line)
    size: int = 0

    def keeps(self, key: int) -> bool:
        return key % (1 << self.level) == 0

    def add(self, number: int, key: int, line: bytes, ceiling: int) -> None:
        if not self.keeps(key):
            return
        self.lines.append((number, key, line))
        self.size += len(line)
        while self.size > ceiling and self.lines:
            self.level += 1
            self.lines = [x for x in self.lines if self.keeps(x[1])]
            self.size = sum(len(x[2]) for x in self.lines)


def _open(file: Path) -> IO[bytes]:
    with file.open("rb") as f:
        packed = f.read(2) == b"\x1f\x8b"
    return gzip.open(file, "rb") if packed else file.open("rb")


def _shape(head: bytes) -> str:
    text = head.decode("utf-8", "replace")
    first = next((x.strip() for x in text.splitlines() if x.strip()), "")
    if spans.is_prometheus_text(text):
        return "readings"
    if first.startswith("{"):
        return "requests" if _TRACE.search(head) else "records"
    if first.count(",") >= 2 or first.count("\t") >= 2:
        return "rows"
    return "lines"


_NUMBER_TIME = re.compile(rb'"(?:start|time|timestamp|ts|startTime|startTimeUnixNano)"\s*:\s*"?(\d{9,}(?:\.\d+)?)')


def _time_of(line: bytes) -> str | None:
    """The moment a line is about: written as text, as a number of a time field, or as a Prometheus sample's milliseconds."""
    if found := STAMP.search(line[:200].decode("utf-8", "replace")):
        return moment(found.group(0))
    if found := _NUMBER_TIME.search(line) or _PROM_TIME.search(line):
        return moment(float(found.group(1)))
    return None


def read_large(file: Path) -> tuple[bytes, dict]:
    """(the kept lines in their order, what was done). Memory stays near KEPT_BYTES whatever the size of the file."""
    with _open(file) as f:
        head = f.read(1 << 16)
    shape = _shape(head)
    plain, important = Thinned(), Thinned()
    header, number, offset, next_index, index = b"", 0, 0, 0, []
    with _open(file) as f:
        for number, line in enumerate(f):
            if offset >= next_index and len(index) < 2_000:
                index.append(dict(offset=offset, line=number, time=_time_of(line)))
                next_index = offset + INDEX_EVERY
            offset += len(line)
            if shape == "rows" and number == 0:
                header = line
                continue
            if shape == "requests":
                trace = _TRACE.search(line)
                plain.add(number, zlib.crc32(trace.group(1)) if trace else number, line, KEPT_BYTES)
            elif shape == "readings":
                if line.startswith(b"#"):
                    if len(header) < 1_000_000:
                        header += line
                    continue
                at = _PROM_TIME.search(line)
                plain.add(number, zlib.crc32(at.group(1)) if at else number, line, KEPT_BYTES)
            elif shape == "rows":
                plain.add(number, number, line, KEPT_BYTES)
            elif _IMPORTANT.search(line):
                important.add(number, number, line, IMPORTANT_BYTES)
            else:
                plain.add(number, number, line, KEPT_BYTES - IMPORTANT_BYTES)
    kept = sorted(plain.lines + important.lines)
    body = header + b"".join(x[2] if x[2].endswith(b"\n") else x[2] + b"\n" for x in kept)
    what = dict(shape=shape, lines_read=number + 1, lines_kept=len(kept) + (shape == "rows"), bytes_read=offset, kept_one_in=1 << plain.level, index=index)
    if important.lines or important.level:
        what["warnings_and_errors_kept_one_in"] = 1 << important.level
    return body, what


def read_range(file: Path, index: list[dict], start: str, end: str) -> bytes:
    """The lines between two moments, read again from the file with the index: only the part between two index entries around them is read."""
    first = max((e["offset"] for e in index if e["time"] and e["time"] <= start), default=0)
    after = min((e["offset"] for e in index if e["time"] and e["time"] > end), default=None)
    out = []
    with _open(file) as f:
        f.seek(first)  # a packed file seeks by reading up to there
        for line in f:
            if after is not None and f.tell() > after + INDEX_EVERY:
                break
            at = _time_of(line)
            if at and start <= at <= end:
                out.append(line)
    return b"".join(out)


MOST_RECORDS = 200_000


def plain(value):
    """An Avro value as JSON would hold it: times as ISO text, bytes and fixed values left out."""
    from datetime import date, datetime
    from decimal import Decimal
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items() if not isinstance(v, (bytes, bytearray))}
    if isinstance(value, list):
        return [plain(v) for v in value if not isinstance(v, (bytes, bytearray))]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def read_avro(file: Path) -> tuple[list[dict] | None, dict]:
    """The records of an Avro file too large to hold, every 2nd, 4th ... once there are more than MOST_RECORDS, as read_large thins lines."""
    try:
        import fastavro
    except ImportError:
        return None, dict(missing=True, note="Avro needs the fastavro package, which is not installed")
    kept, level, count = [], 0, 0
    try:
        with file.open("rb") as f:
            for count, record in enumerate(fastavro.reader(f), 1):
                if (count - 1) % (1 << level) == 0:
                    kept.append((count - 1, plain(record)))
                if len(kept) > MOST_RECORDS:
                    level += 1
                    kept = [x for x in kept if x[0] % (1 << level) == 0]
    except Exception as exc:  # noqa: BLE001
        if not kept:
            return None, dict(note=f"damaged Avro: {type(exc).__name__}")
    return [r for _, r in kept], dict(records_read=count, kept_one_in=1 << level)
