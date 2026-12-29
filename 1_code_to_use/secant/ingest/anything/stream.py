"""Files too large to hold: read once, line by line, under a fixed memory ceiling, keeping what an investigation needs.

What is kept, and how the rest is thinned, depends on what the lines are:
  requests (one span a line)    whole requests: a request is kept or dropped with all its spans, by a hash of its trace id
  readings (Prometheus text)    whole scrapes: every series at a kept moment, by a hash of the moment
  rows (CSV, TSV)               every 2nd, 4th, 8th ... row, so the series keeps its shape
  log lines and other records   by kind of line, warnings and errors apart: the kind that takes the most room is thinned first, so what is rare
                                (an alert, a change, a run among a million log lines) stays whole
When the kept lines pass the ceiling, the share kept of the largest kind is halved and what no longer fits that share is dropped; so the result is
the same as if the smaller share had been chosen from the start. Every line is still counted. An index of byte offsets, line numbers and times lets
a later step read any range of the file again without reading the rest. One JSON document over many lines, or on one, can't be thinned by lines and
is left to a person."""
from __future__ import annotations

import gzip
import io
import json
import re
import zlib
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import IO

from . import spans
from .times import STAMP, moment

MOST_READ, ORDINARY_TIMES = 1_000_000_000, 100  # auditor S1: of a packed file at most this much is read, or 200 MB when it unpacks to more than 100 times its size
KEPT_BYTES = 24_000_000  # the ceiling for kept lines; the reader's own memory comes on top
IMPORTANT_BYTES = 8_000_000  # of which warnings and errors may take this much before they are thinned too
INDEX_EVERY = 8_000_000  # bytes between two entries of the index
MOST_KINDS = 200  # kinds of line told apart in one file, and wordings of one kind
_FIELD = re.compile(rb'"([A-Za-z_][\w.-]*)"\s*:')
_TYPE = re.compile(rb'"(?:type|kind|event|event_?type|record_?type)"\s*:\s*"([^"]{1,80})"', re.I)
_COUNTED = b"0123456789abcdefABCDEF"  # left out of a line, so that numbers, times and ids make no difference between two lines
MOST_KNOWN = 10_000
_IMPORTANT = re.compile(rb"\b(ERROR|ERR|FATAL|CRIT(?:ICAL)?|WARN(?:ING)?|PANIC|EXCEPTION|Traceback|failed|failure|timed? ?out|refused|denied)\b|\"status\"\s*:\s*5\d\d|\b5\d\d\b", re.I)
_TRACE = re.compile(rb'"trace(?:_?id|Id|ID)?"\s*:\s*"([^"]+)"')
_PROM_TIME = re.compile(rb"\s(-?\d{10,})\s*$")


@dataclass
class Thinned:
    """Lines kept by kind, each kind at a share of its own: a line is kept while its key, hashed or counted, falls in the share."""
    ceiling: int
    level: dict[tuple, int] = field(default_factory=lambda: defaultdict(int))
    lines: dict[tuple, list[tuple[int, int, bytes]]] = field(default_factory=lambda: defaultdict(list))  # (line number, key, line)
    room: dict[tuple, int] = field(default_factory=lambda: defaultdict(int))
    wordings: dict[bytes, int] = field(default_factory=lambda: defaultdict(int))
    size: int = 0

    def add(self, number: int, key: int, line: bytes, shape: bytes = b"", wording: bytes = b"") -> None:
        kind = self._known(shape, wording)
        if key % (1 << self.level[kind]):
            return
        self.lines[kind].append((number, key, line))
        self.room[kind] += len(line)
        self.size += len(line)
        while self.size > self.ceiling:
            largest = max(self.room, key=self.room.__getitem__)
            self.level[largest] += 1
            self.lines[largest] = [x for x in self.lines[largest] if x[1] % (1 << self.level[largest]) == 0]
            self.size -= self.room[largest]
            self.room[largest] = sum(len(x[2]) for x in self.lines[largest])
            self.size += self.room[largest]

    def _known(self, shape: bytes, wording: bytes) -> tuple:
        """The kind of a line. Past MOST_KINDS, new wordings of one shape count as one kind, and so do new shapes, so the list of kinds stays short."""
        if (shape, wording) in self.level:
            return shape, wording
        if shape not in self.wordings and len(self.wordings) >= MOST_KINDS:
            shape, wording = b"other", b""
        elif self.wordings[shape] >= MOST_KINDS:
            wording = b"other"
        if (shape, wording) not in self.level:
            self.wordings[shape] += 1
        return shape, wording

    @property
    def one_in(self) -> int:
        """At least one in this many lines of every kind was kept."""
        return 1 << max(self.level.values(), default=0)

    def kept(self) -> list[tuple[int, int, bytes]]:
        return [x for lines in self.lines.values() for x in lines]


def _open(file: Path | bytes) -> IO[bytes]:
    if isinstance(file, bytes):  # a member of an archive, already in memory
        return io.BytesIO(file)
    return gzip.open(file, "rb") if _packed(file) else file.open("rb")


def _packed(file: Path) -> bool:
    with file.open("rb") as f:
        return f.read(2) == b"\x1f\x8b"


def _pieces(f: IO[bytes]) -> Iterator[bytes]:
    """The lines of a file. A line longer than all that may be kept comes in pieces, so it can't fill the memory."""
    while line := f.readline(KEPT_BYTES):
        yield line


def _fields(line: bytes) -> bytes:
    """What a record is made of: the names of its fields and the type it gives itself."""
    if line.lstrip()[:1] != b"{":
        return b"text"
    named = _TYPE.search(line)
    return b" ".join([*_FIELD.findall(line), named.group(1) if named else b""])


def _one_document(file: Path | bytes) -> bool:
    """Is this one JSON value written over many lines, or on a single one, and not one record a line?"""
    with _open(file) as f:
        first = next((x for x in _pieces(f) if x.strip()), b"").strip().removeprefix(b"\xef\xbb\xbf")
    if not re.match(rb'\{|\[\s*(?:[\[{"]|$)', first):
        return False
    try:
        return not isinstance(json.loads(first), dict)
    except ValueError:
        return True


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


def _most_of(file: Path | bytes) -> float:
    if isinstance(file, bytes) or not _packed(file):
        return float("inf")
    return max(200_000_000, min(MOST_READ, ORDINARY_TIMES * file.stat().st_size))


def read_large(file: Path | bytes) -> tuple[bytes | None, dict]:
    """(the kept lines in their order, what was done), or None for the lines when the file can't be read line by line. Memory stays near KEPT_BYTES
    whatever the size of the file."""
    if _one_document(file):
        return None, dict(note="one JSON document too large to hold; export it with one record a line")
    with _open(file) as f:
        head = f.read(1 << 16)
    shape = _shape(head)
    mixed = shape in ("records", "lines")
    plain, important = Thinned(KEPT_BYTES - IMPORTANT_BYTES if mixed else KEPT_BYTES), Thinned(IMPORTANT_BYTES)
    header, number, offset, next_index, index = b"", 0, 0, 0, []
    shapes: dict[bytes, bytes] = {}
    most, stopped = _most_of(file), False
    with _open(file) as f:
        for number, line in enumerate(_pieces(f), 1):
            if offset >= most:
                stopped, number = True, number - 1
                break
            if offset >= next_index and len(index) < 2_000:
                index.append(dict(offset=offset, line=number - 1, time=_time_of(line)))
                next_index = offset + INDEX_EVERY
            offset += len(line)
            if shape == "rows" and number == 1:
                header = line
            elif shape == "rows":
                plain.add(number, number, line)
            elif shape == "readings" and line.startswith(b"#"):
                if len(header) < 1_000_000:
                    header += line
            elif shape == "readings":
                at = _PROM_TIME.search(line)
                plain.add(number, zlib.crc32(at.group(1)) if at else number, line)
            elif shape == "requests" and (trace := _TRACE.search(line)):
                plain.add(number, zlib.crc32(trace.group(1)), line)
            else:
                wording = line[:600].translate(None, _COUNTED)
                if (fields := shapes.get(wording)) is None:
                    fields = _fields(line)
                    if len(shapes) < MOST_KNOWN:
                        shapes[wording] = fields
                (important if mixed and _IMPORTANT.search(line) else plain).add(number, number, line, fields, wording)
    kept = sorted(plain.kept() + important.kept())
    body = header + b"".join(x[2] if x[2].endswith(b"\n") else x[2] + b"\n" for x in kept)
    what = dict(shape=shape, lines_read=number, lines_kept=len(kept) + (shape == "rows"), bytes_read=offset, kept_one_in=plain.one_in, index=index)
    if stopped:
        what["stopped_after_bytes"] = offset
    if important.lines:
        what["warnings_and_errors_kept_one_in"] = important.one_in
    return body, what


def read_range(file: Path, index: list[dict], start: str, end: str) -> bytes:
    """The lines between two moments, read again from the file with the index: only the part between two index entries around them is read."""
    first = max((e["offset"] for e in index if e["time"] and e["time"] <= start), default=0)
    after = min((e["offset"] for e in index if e["time"] and e["time"] > end), default=None)
    out = []
    with _open(file) as f:
        f.seek(first)  # a packed file seeks by reading up to there
        for line in _pieces(f):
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
