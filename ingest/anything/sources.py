"""Open whatever an incident came in and hand out what it holds, as it was found. Nothing is written, run or fetched."""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
import tarfile
import zipfile
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from . import cloud, documents, meaning, spans, stream, wide
from .times import STAMP, moment, one_way_round

LARGEST, MOST_FILES, DEEPEST = 50_000_000, 2_000, 12
MOST_UNPACKED = 4 * LARGEST  # bytes that all archives of a bundle together may unpack to
MOST_NODES = 1_000_000  # values a YAML file may come to once every *name in it is written out
NESTED = 3  # archives inside archives, at most this deep
# What became of each file. A file is never dropped without one of these.
PROCESSED, PARTIAL, CORRUPTED, UNSUPPORTED, IRRELEVANT, MANUAL = "processed", "partially processed", "corrupted", "unsupported", "irrelevant", "needs a person"
_TEXT = {"", ".log", ".txt", ".out", ".err", ".md", ".rst"}
_CONFIG = {".toml", ".ini", ".cfg", ".conf", ".env", ".properties", ".tf", ".hcl"}
_NO_NEWS = {"readme", "license", "licence", "contributing", "changelog"}
_CODE = {".py", ".js", ".ts", ".java", ".go", ".sh", ".ps1", ".bat", ".rb", ".pl"}
_SKIP = {".git", "__pycache__", "node_modules", ".venv", ".idea", ".vscode"}


@dataclass(frozen=True)
class Record:
    """One thing that was written down. Field names are in one spelling, and the parts of a nested field are joined by a dot."""

    value: dict[str, Any]
    where: tuple[str, ...]
    named: str | None = None  # the key it stood under, when that key is a name and not a word for a kind of record


@dataclass
class Found:
    records: list[Record] = field(default_factory=list)
    texts: list[tuple[str, tuple[str, ...]]] = field(default_factory=list)
    queries: dict[str, str] = field(default_factory=dict)
    tables: dict[str, list[dict]] = field(default_factory=dict)
    databases: list[Path] = field(default_factory=list)
    repositories: list[Path] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=dict)
    not_read: list[str] = field(default_factory=list)
    notes: set[str] = field(default_factory=set)  # names of files a person wrote; they are no job
    spans: list[dict] = field(default_factory=list)  # requests, in the shape secant_court/paths.py reads
    samples: list[tuple[float, str, float]] = field(default_factory=list)  # readings: (time, <service>_<measure>, value)
    sample_files: dict[str, set[str]] = field(default_factory=dict)  # review R2: for each reading's name, the files it came from
    files: dict[str, dict] = field(default_factory=dict)  # the ingestion manifest: one entry per file, with what became of it
    assumed: list[str] = field(default_factory=list)  # what had to be decided while reading
    seen: dict[str, str] = field(default_factory=dict)  # checksum of content: the first file that held it
    unpacked: int = 0  # bytes that came out of archives so far
    repeated_spans: int = 0  # requests found more than once and kept once
    streamed: dict[str, dict] = field(default_factory=dict)  # files too large to hold: what was read, what was kept, and an index for ranges

    def mark(self, name: str, status: str, kind: str = "", note: str = "", **more: Any) -> None:
        entry = self.files.setdefault(name, dict(file=name))
        entry.update({k: v for k, v in dict(status=status, kind=kind or entry.get("kind", ""), note=note, **more).items() if v not in (None, "")})
        if status in (CORRUPTED, UNSUPPORTED, MANUAL) or status == PARTIAL:
            self.not_read.append(f"{name}: {note or status}")


def open_all(path: Path) -> Found:
    found = Found()
    for name, content, real in _files(path, found):
        _read(name, content, real, found)
    kept: dict[tuple, dict] = {}
    for one in found.spans:  # the same request exported twice, in one format or in two, counts once
        kept.setdefault((one["trace"], one["service"], round(one["start"], 4), round(one["seconds"], 4)), one)
    found.repeated_spans, found.spans = len(found.spans) - len(kept), list(kept.values())
    return found


def manifest(found: Found) -> dict[str, Any]:
    """Every file that was found, what it was taken for and what became of it, with a count of each outcome."""
    files = sorted(found.files.values(), key=lambda f: f["file"])
    counts = Counter(f.get("status", PROCESSED) for f in files)
    return dict(statuses={k: counts.get(k, 0) for k in (PROCESSED, PARTIAL, CORRUPTED, UNSUPPORTED, IRRELEVANT, MANUAL)},
                spans=len(found.spans), repeated_spans_dropped=found.repeated_spans, readings=len(found.samples), files=files)


def _inner(name: str) -> str:
    """The name a file has inside the archive that held it, which is the name it is read by: a//b.json is b.json. The manifest keeps the whole path."""
    return name.rpartition("//")[2]


def _files(path: Path, found: Found) -> Iterator[tuple[str, bytes, Path | None]]:
    """(name inside the bundle, content, the real file). Archives are read in memory, so nothing they hold can be put anywhere else."""
    if path.is_file():
        yield from _one(path.name, path, found)
        return
    files = sorted(p for p in path.rglob("*") if p.is_file() and not p.is_symlink() and not _SKIP & set(p.relative_to(path).parts))
    found.repositories += [g.parent for g in (path / ".git", *path.glob("*/.git")) if g.exists()]
    for link in (p for p in path.rglob("*") if p.is_symlink()):
        found.mark(link.relative_to(path).as_posix(), MANUAL, "link", "a symbolic link is not followed")
    if len(files) > MOST_FILES:
        files = _the_few_of_every_kind_first(files)
        left = Counter(f"{file.parent.relative_to(path).as_posix()}/*{file.suffix}".removeprefix("./") for file in files[MOST_FILES:])
        found.not_read.append(f"{len(files) - MOST_FILES} of {len(files)} files: more than one incident needs. Left out: " + ", ".join(f"{n} of {kind}" for kind, n in left.most_common(5)))
        for file in files[MOST_FILES:]:
            found.files[file.relative_to(path).as_posix()] = dict(file=file.relative_to(path).as_posix(), status=MANUAL, note="beyond the number of files read")
    for file in files[:MOST_FILES]:
        yield from _one(file.relative_to(path).as_posix(), file, found)


def _the_few_of_every_kind_first(files: list[Path]) -> list[Path]:
    """Auditor S4: when there are more files than are read, a folder with thousands of alike files must not push out the one list of runs or the one query.
    The first file of every kind in every folder comes first, then the second of each, and so on."""
    met: Counter[tuple[Path, str]] = Counter()
    ranked = []
    for file in files:
        kind = file.parent, file.suffix.lower()
        met[kind] += 1
        ranked.append((met[kind], file))
    return [file for _, file in sorted(ranked, key=lambda x: x[0])]


def _one(name: str, file: Path, found: Found) -> Iterator[tuple[str, bytes, Path | None]]:
    size = file.stat().st_size
    if file.suffix.lower() in (".duckdb", ".parquet"):
        found.databases.append(file)
        found.mark(name, PROCESSED, "database", bytes=size)
    elif size > 4 * LARGEST and (kind := kind_of(name, _head(file))) in ("zip", "tar", "tar.gz"):  # an archive may be as large as what it may unpack to
        found.mark(name, MANUAL, kind, f"an archive larger than {4 * LARGEST // 1_000_000} MB", bytes=size)
    elif size > LARGEST and _head(file).startswith(b"Obj\x01"):  # Avro too large to hold: its records are read one by one, and thinned
        records, what = stream.read_avro(file)
        if records is None:
            found.mark(name, UNSUPPORTED if what.get("missing") else CORRUPTED, "avro", what["note"], bytes=size)
            return
        found.mark(name, PARTIAL, "avro", f"too large to hold: {what['records_read']:,} records read, {len(records):,} kept (1 in {what['kept_one_in']})", bytes=size, **what)
        _parsed(records, (*PurePosixPath(name).parent.parts, PurePosixPath(name).stem), found)
    elif size > LARGEST and not kind_of(name, _head(file)) in ("zip", "tar", "tar.gz"):
        if b"\0" in _head(file)[:4096] and not _head(file).startswith(b"\x1f\x8b"):
            found.mark(name, UNSUPPORTED, "binary", "not text", bytes=size)
            return
        body, what = stream.read_large(file)
        if body is None:
            found.mark(name, MANUAL, "json", what["note"], bytes=size)
            return
        found.streamed[name] = what
        yield name, body, file
    else:
        yield from _unpacked_archive(name, file.read_bytes(), found, 0, file)


def _head(file: Path) -> bytes:
    with file.open("rb") as f:
        return f.read(512)


def kind_of(name: str, content: bytes) -> str:
    """What a file is, by its first bytes before its name: a misleading name changes nothing."""
    lower = name.lower()
    if content[:4] == b"PK\x03\x04":
        return "zip"
    if content[:2] == b"\x1f\x8b":
        return "tar.gz" if lower.endswith((".tar.gz", ".tgz")) or _gz_holds_tar(content) else "gz"
    if len(content) > 262 and content[257:262] == b"ustar":
        return "tar"
    return ""


def _gz_holds_tar(content: bytes) -> bool:
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(content)) as g:
            head = g.read(512)
        return len(head) > 262 and head[257:262] == b"ustar"
    except (OSError, EOFError):
        return False


def _unpacked_archive(name: str, content: bytes, found: Found, depth: int, real: Path | None) -> Iterator[tuple[str, bytes, Path | None]]:
    kind = kind_of(name, content)
    if kind == "zip" and name.lower().endswith((".docx", ".xlsx")):
        yield name, content, real
        return
    if not kind:
        if len(content) > LARGEST and real is None and b"\0" not in content[:4096]:  # auditor S3: a member too large to hold is thinned like a file of its own
            body, what = stream.read_large(content)
            if body is None:
                found.mark(name, MANUAL, "json", what["note"], bytes=len(content))
                return
            found.streamed[name], content = what, body
        yield name, content, real
        return
    if depth >= NESTED:
        found.mark(name, MANUAL, kind, f"an archive nested more than {NESTED} deep is not opened", bytes=len(content))
        return
    if kind == "gz":
        yield name, content, real  # one compressed file: _read opens it
        return
    entries = _zip_entries(name, content, found) if kind == "zip" else _tar_entries(name, content, found, kind)
    if entries is None:
        return
    found.mark(name, PROCESSED, kind, bytes=len(content), holds=len(entries))
    for inner, data in entries:
        yield from _unpacked_archive(f"{name}//{inner}", data, found, depth + 1, None)


_TOGETHER = f"too large: with the archives before it, more than {MOST_UNPACKED // 1_000_000} MB once unpacked"


def _safe(inner: str) -> bool:
    """A name that stays inside the bundle: no absolute path, no step up, no drive letter."""
    part = PurePosixPath(inner.replace("\\", "/"))
    return bool(inner) and not part.is_absolute() and ".." not in part.parts and not re.match(r"^[A-Za-z]:", inner)


def _zip_entries(name: str, content: bytes, found: Found) -> list[tuple[str, bytes]] | None:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            entries = [i for i in z.infolist() if not i.is_dir() and not _SKIP & set(PurePosixPath(i.filename).parts)]
            unsafe = [i.filename for i in entries if not _safe(i.filename)]
            for bad in unsafe:
                found.mark(f"{name}//{bad}", MANUAL, "", "a path that leaves the archive is not read")
            entries = [i for i in entries if _safe(i.filename)]
            size = sum(i.file_size for i in entries)
            if size > MOST_UNPACKED or len(entries) > MOST_FILES:
                found.mark(name, MANUAL, "zip", "too large once unpacked", bytes=len(content))
                return None
            if found.unpacked + size > MOST_UNPACKED:
                found.mark(name, MANUAL, "zip", _TOGETHER, bytes=len(content))
                return None
            found.unpacked += size
            return [(i.filename, z.read(i)) for i in entries]
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, OSError) as exc:
        found.mark(name, CORRUPTED, "zip", f"damaged archive: {exc}"[:160], bytes=len(content))
        return None


def _tar_entries(name: str, content: bytes, found: Found, kind: str) -> list[tuple[str, bytes]] | None:
    try:
        with tarfile.open(fileobj=io.BytesIO(content), mode="r:*") as t:
            members, out, total = t.getmembers(), [], 0
            for m in members:
                if m.isdir():
                    continue
                if not m.isfile():
                    found.mark(f"{name}//{m.name}", MANUAL, "", "links and devices in an archive are not followed")
                    continue
                if not _safe(m.name) or _SKIP & set(PurePosixPath(m.name).parts):
                    found.mark(f"{name}//{m.name}", MANUAL, "", "a path that leaves the archive is not read") if not _safe(m.name) else None
                    continue
                total += m.size
                if total > MOST_UNPACKED or len(out) >= MOST_FILES:
                    found.mark(name, MANUAL, kind, "too large once unpacked", bytes=len(content))
                    return None
                if found.unpacked + total > MOST_UNPACKED:
                    found.mark(name, MANUAL, kind, _TOGETHER, bytes=len(content))
                    return None
                data = t.extractfile(m)
                out.append((m.name, data.read() if data else b""))
            found.unpacked += total
            return out
    except (tarfile.TarError, OSError, EOFError) as exc:
        found.mark(name, CORRUPTED, kind, f"damaged archive: {exc}"[:160], bytes=len(content))
        return None


_ANSWER = re.compile(r"^(expected|answers?|answer[_-]?key|ground[_-]?truth|truth|labels?|solution|.*\.key)(\.[a-z0-9]+)*\.(json|ya?ml|csv|txt|md)$", re.I)


_ANSWER_KEYS = {"expect", "expected", "answer", "answers", "root_cause", "ground_truth", "truth", "correct", "solution", "verdict", "label", "labels", "cause", "services", "fault"}


def _answers(content: bytes) -> bool:
    """Review F6: a name is not enough. The file is an answer key only when it is one small document whose top level is mostly answer words
    (expected, answer, root_cause...), with no list of timed records in it. A change list, an alert or a log saved under such a name is read."""
    if len(content) > 200_000:
        return False
    try:
        doc = json.loads(content)
    except ValueError:
        try:
            doc = yaml.safe_load(content)
        except yaml.YAMLError:
            return False
    if not isinstance(doc, dict) or not doc:
        return False
    keys = {str(k).lower() for k in doc}
    timed = any(isinstance(v, list) and v and isinstance(v[0], dict) and any(str(k).lower() in ("at", "time", "ts", "timestamp", "start", "fired_at") for k in v[0]) for v in doc.values())
    strong = {"expect", "expected", "ground_truth", "root_cause", "answer", "answers", "correct", "truth"}
    return not timed and (bool(keys & strong) or (bool(keys & _ANSWER_KEYS) and len(keys & _ANSWER_KEYS) * 3 >= len(keys)))


WIDEST = 2_000  # columns


def _keep(found: Found) -> tuple:
    return tuple(len(getattr(found, f)) if isinstance(getattr(found, f), list) else dict(getattr(found, f)) if isinstance(getattr(found, f), dict) else None
                 for f in ("records", "texts", "spans", "samples", "tables", "queries", "settings"))


def _restore(found: Found, saved: tuple) -> None:
    """Take back what a file that failed halfway had added."""
    for f, was in zip(("records", "texts", "spans", "samples", "tables", "queries", "settings"), saved):
        now = getattr(found, f)
        if isinstance(now, list) and isinstance(was, int):
            del now[was:]
        elif isinstance(now, dict) and isinstance(was, dict):
            for k in [k for k in now if k not in was]:
                del now[k]


def _read(name: str, content: bytes, real: Path | None, found: Found) -> None:
    """Read one file by what it holds, and say in the manifest what became of it."""
    place, size = PurePosixPath(_inner(name)), len(content)
    if _ANSWER.search(place.name) and _answers(content):  # a test's answer lying in the folder is what someone expects, not what happened
        found.mark(name, IRRELEVANT, "answer key", "its name says it holds an expected answer or labels, which are not evidence; it was not read", bytes=size)
        found.not_read.append(f"{name}: an answer or label file, not evidence")
        return
    found.mark(name, PROCESSED, bytes=size)
    sum_ = hashlib.sha256(content).hexdigest()
    if sum_ in found.seen:
        found.mark(name, IRRELEVANT, "duplicate", f"same content as {found.seen[sum_]}")
        return
    found.seen[sum_] = name
    if content[:2] == b"\x1f\x8b":  # compressed, whatever the name says
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(content)) as g:
                content = g.read(LARGEST + 1)
        except (OSError, EOFError) as exc:
            found.mark(name, CORRUPTED, "gz", f"damaged: {exc}"[:160])
            return
        if len(content) > LARGEST and real is not None:  # small when packed, too large to hold once unpacked: read it as a stream
            content, what = stream.read_large(real)
            if content is None:
                found.mark(name, MANUAL, "json", what["note"])
                return
            found.streamed[name] = what
        elif len(content) > LARGEST:
            content = content[:LARGEST]
            found.mark(name, PARTIAL, "gz", f"only the first {LARGEST // 1_000_000} MB once unpacked were read")
        place = place.with_suffix("") if place.suffix.lower() in (".gz", ".gzip") else place
    suffix, where = place.suffix.lower(), (*place.parent.parts, place.stem)
    if suffix in (".xlsx", ".docx", ".pdf", ".eml"):
        saved = _keep(found)
        try:
            sections = documents.extract(content, suffix)
            readable = False
            for label, body in sections:
                if body.strip():
                    fmt = ".csv" if suffix == ".xlsx" else ".txt"
                    readable |= bool(_read_text(name, body, fmt, place, (*where, label), found))
            if not readable:
                found.mark(name, MANUAL, "document", "No usable text. Supply a plain text or CSV export.")
            elif found.files[name]["status"] == PROCESSED:
                found.mark(name, PARTIAL, "document", "Only visible text or cached sheet values read. Check images, formulas and attachments separately.")
        except Exception:
            _restore(found, saved)
            found.mark(name, MANUAL, "document", "Unreadable or oversized document. Supply a plain text or CSV export.")
        return
    if content.startswith(b"Obj\x01"):
        _avro(name, content, where, found)
        return
    if content.startswith(b"PAR1"):
        found.mark(name, UNSUPPORTED, "parquet", "a Parquet file under another name; rename it .parquet to have it read")
        return
    if b"\0" in content[:4096] and not content.startswith((b"\xff\xfe", b"\xfe\xff")):
        found.mark(name, UNSUPPORTED, "binary", "not text")
        return
    text, damaged = _decoded(content)
    if not text.strip():
        found.mark(name, IRRELEVANT, "empty", "empty")
        return
    if suffix not in (".sql", ".diff", ".patch", *_CODE):
        text, doubt = one_way_round(text)
        if doubt:
            found.assumed.append(f"{name}: {doubt}")
    before = (len(found.records), len(found.texts), len(found.spans), len(found.samples), len(found.not_read))
    saved = _keep(found)
    try:
        kind = _read_text(name, text, suffix, place, where, found)
    except (RecursionError, MemoryError, Exception) as why:  # report 6: one file that can't be read is named and set aside; the rest is still judged
        _restore(found, saved)
        found.mark(name, CORRUPTED, suffix.lstrip(".") or "file", f"could not be read ({type(why).__name__}): set aside, the rest is judged without it")
        return
    if kind is None:
        return
    status = found.files[name]["status"]
    if (len(found.records), len(found.texts), len(found.spans), len(found.samples), len(found.queries), len(found.settings)) == (*before[:4], len(found.queries), len(found.settings)) and kind not in ("query", "settings", "note"):
        if status == PROCESSED:
            found.mark(name, IRRELEVANT, kind, "nothing in it bears on an incident")
        return
    if name in found.streamed:
        what = found.streamed[name]
        errors = f", 1 in {what['warnings_and_errors_kept_one_in']} of every kind of warning and error" if what.get("warnings_and_errors_kept_one_in", 1) > 1 else ""
        cut = f"; it unpacks to more than {what['stopped_after_bytes'] // 1_000_000:,} MB, and what comes after that was not read" if "stopped_after_bytes" in what else ""
        found.mark(name, PARTIAL, kind, f"too large to hold: {what['lines_read']:,} lines read, {what['lines_kept']:,} kept (at least 1 in {what['kept_one_in']} of every kind of ordinary line{errors}; rare kinds first); the index can read any time range again{cut}", **what)
        return
    broken = len(found.not_read) > before[4] and status == PROCESSED
    if damaged or broken:
        found.mark(name, PARTIAL, kind, "some of it could not be read" if broken else "some characters were not valid text and were replaced")
    else:
        found.mark(name, status, kind, found.files[name].get("note", ""))


def _avro(name: str, content: bytes, where: tuple[str, ...], found: Found) -> None:
    """An Avro container file: its schema travels with it, so its records come out as named fields."""
    try:
        import fastavro
    except ImportError:
        found.mark(name, UNSUPPORTED, "avro", "Avro needs the fastavro package, which is not installed")
        return
    try:
        records, size = [], 0
        for one in fastavro.reader(io.BytesIO(content)):
            size += sum(len(v) for v in one.values() if isinstance(v, (str, bytes))) if isinstance(one, dict) else 0
            if size > MOST_UNPACKED:
                found.mark(name, MANUAL, "avro", "too large once unpacked", bytes=len(content))
                return
            records.append(stream.plain(one))
    except Exception as exc:  # fastavro raises many kinds of error on a damaged file  # noqa: BLE001
        found.mark(name, CORRUPTED, "avro", f"damaged Avro: {type(exc).__name__}")
        return
    if not records:
        found.mark(name, IRRELEVANT, "avro", "an Avro file with no records")
        return
    found.mark(name, PROCESSED, f"avro, {_parsed(records, where, found)}")


def _decoded(content: bytes) -> tuple[str, bool]:
    if content.startswith((b"\xff\xfe", b"\xfe\xff")):
        return content.decode("utf-16", "replace"), False
    try:
        return content.decode("utf-8-sig"), False
    except UnicodeDecodeError:
        try:
            return content.decode("cp1252"), False  # Windows text, as old tools write it
        except UnicodeDecodeError:
            return content.decode("utf-8", "replace"), True


def _read_text(name: str, text: str, suffix: str, place: PurePosixPath, where: tuple[str, ...], found: Found) -> str | None:
    """Returns the kind of file it was, or None when the manifest already says why it was not read."""
    first = text.lstrip()[:1]
    if spans.is_prometheus_text(text) and suffix not in (".csv", ".tsv", ".psv", ".yaml", ".yml"):
        got = spans.prometheus_text(text, _scraped_at(text, place))
        found.samples += got
        _from(found, got, name)
        if not got:
            found.mark(name, MANUAL, "prometheus", "readings with no time and no service label")
            return None
        return "prometheus"
    if suffix in (".jsonl", ".ndjson", ".json") or (first in ("{", "[") and suffix not in {".yaml", ".yml", ".csv", ".tsv", ".psv", ".sql", ".diff", ".patch", *_CONFIG, *_CODE}):
        kind = _json(text, where, found)
        if kind:
            return kind
        if suffix in _TEXT:
            found.texts.append((text, where))
            return "log"
        found.mark(name, CORRUPTED, "json", "not valid JSON")
        return None
    if suffix in (".yaml", ".yml"):
        try:
            parts = []
            for part in yaml.safe_load_all(text):
                if _written_out(part) > MOST_NODES:
                    found.mark(name, MANUAL, "yaml", "its names point at each other so often that it comes to more than a million values: set aside, the rest is judged without it")
                    return None
                parts.append(part)
            for part in parts:
                walk(part, where, found)
            return "yaml"
        except yaml.YAMLError:
            found.mark(name, CORRUPTED, "yaml", "not valid YAML")
            return None
    if suffix in (".csv", ".tsv", ".psv"):
        head = text.split("\n", 1)[0]
        if head.count(",") + head.count("\t") + head.count("|") >= WIDEST:  # report 6: a table with tens of thousands of columns is set aside before it is read
            found.mark(name, MANUAL, "table", f"a table with more than {WIDEST:,} columns: set aside, the rest is judged without it")
            return None
        try:
            rows = table_rows(text)
        except csv.Error as exc:
            found.mark(name, CORRUPTED, "table", f"not a readable table: {exc}"[:160])
            return None
        if not rows:  # only a heading line: nothing in it
            found.mark(name, IRRELEVANT, "table", "only a heading line, no rows")
            return None
        if readings := wide.samples(rows):
            found.samples.extend(readings)
            _from(found, readings, name)
            return "service readings"
        found.records += [Record({meaning.spelled(k): v for k, v in r.items() if k and v not in (None, "")}, where) for r in rows]
        found.tables["/".join(where)] = rows
        return "table"
    if suffix == ".sql":
        found.queries[place.stem] = text
        return "query"
    if suffix in (".diff", ".patch"):
        found.texts.append((text, (*where, "diff")))
        return "change"
    if suffix in _CONFIG:
        found.settings[_inner(name)] = text
        return "settings"
    if suffix in _TEXT:
        text = _fenced(_drawn_tables(text, where, found), where, found)
        if place.stem.lower() not in _NO_NEWS or meaning.place(where[:-1]) or STAMP.search(text):
            found.texts.append((text, where))
            return "log"
        found.mark(name, IRRELEVANT, "note", "a project file with nothing dated in it")
        return None
    if suffix in _CODE:
        found.mark(name, MANUAL, "code", "code is never run; a person can read it")
        return None
    found.mark(name, UNSUPPORTED, suffix.lstrip(".") or "unknown", f"no reader for {suffix or 'files without an ending'}")
    return None


def _written_out(value: Any, known: dict[int, float] | None = None) -> float:
    """Auditor S2: how many values a YAML document holds once every *name is written out. Each value is counted once, so this is quick however large it gets."""
    known = {} if known is None else known
    if not isinstance(value, (dict, list)):
        return 1
    if id(value) not in known:
        known[id(value)] = float("inf")  # a value that holds itself has no end
        known[id(value)] = 1 + sum(_written_out(v, known) for v in (value.values() if isinstance(value, dict) else value))
    return known[id(value)]


def _scraped_at(text: str, place: PurePosixPath) -> float | None:
    """A scrape saved without timestamps: the time in a comment at the top, or in the file's name."""
    for said in (*re.findall(r"^#.*?(" + STAMP.pattern + ")", text[:2000], re.M), *STAMP.findall(place.name.replace("_", " "))):
        if at := moment(said if isinstance(said, str) else said[0]):
            from datetime import datetime, timezone
            return datetime.fromisoformat(at).replace(tzinfo=timezone.utc).timestamp()
    return None


def _fenced(text: str, where: tuple[str, ...], found: Found) -> str:
    """Logs, data and code quoted between ``` in a note stand alone under the heading before them; the rest of the note is returned."""
    def one(m: re.Match[str]) -> str:
        heading = re.findall(r"^#+\s*(.+?)\s*$", text[:m.start()], re.M)
        found.notes.update(where[-1:])
        place, inside = (*where, heading[-1]) if heading else where, m.group(2).strip("\n")
        if not (inside.lstrip()[:1] in ("{", "[") and _json(inside, place, found)):
            found.texts.append((inside, place))
        return ""
    return re.sub(r"^```([\w-]*)[ \t]*\n(.*?)^```[ \t]*$", one, text, flags=re.M | re.S)


def _drawn_tables(text: str, where: tuple[str, ...], found: Found) -> str:
    """Tables drawn with | in a note become records; the rest of the note is returned."""
    kept: list[str] = []
    lines, i = text.splitlines(), 0
    while i < len(lines):
        if lines[i].count("|") >= 2 and i + 1 < len(lines) and re.fullmatch(r"\s*\|?[\s:|-]*-[\s:|-]*\|?\s*", lines[i + 1]) and "|" in lines[i + 1]:
            cells = lambda x: [c.strip().strip("`") for c in x.strip().strip("|").split("|")]
            head, i = [meaning.spelled(c) for c in cells(lines[i])], i + 2
            title = next((x.strip("# :*") for x in reversed(kept) if x.strip()), "")
            while i < len(lines) and lines[i].count("|") >= 2:
                found.records.append(Record({k: v for k, v in zip(head, cells(lines[i])) if k and v}, (*where, title) if title else where))
                i += 1
        else:
            kept.append(lines[i])
            i += 1
    return "\n".join(kept)


def table_rows(text: str) -> list[dict[str, str]]:
    head = text.lstrip().splitlines()[0]
    mark = max(",\t;|", key=head.count)
    return [dict(r) for r in csv.DictReader(io.StringIO(text.lstrip()), delimiter=mark)]


def _json(text: str, where: tuple[str, ...], found: Found) -> str | None:
    try:
        return _parsed(json.loads(text), where, found)
    except ValueError:
        pass
    lines, bad = [], 0
    for line in filter(str.strip, text.splitlines()):
        try:
            lines.append(json.loads(line))
        except ValueError:
            bad += 1
    if not lines or bad > len(lines):
        return None
    if bad:
        found.not_read.append(f"{'/'.join(where)}: {bad} broken line(s)")
    return _parsed(lines, where, found)


def _from(found: Found, readings: list, file: str) -> None:
    for _, name, _ in readings:
        found.sample_files.setdefault(name, set()).add(str(file))


def _parsed(value: Any, where: tuple[str, ...], found: Found) -> str:
    if got := spans.spans_in(value):
        kind, requests = got
        found.spans += requests
        return kind
    if (readings := spans.prometheus_json(value)) is not None:
        found.samples += readings
        _from(found, readings, where[0] if where else "")
        return "prometheus"
    walk(value, where, found)
    return "json"


def walk(value: Any, where: tuple[str, ...], found: Found, named: str | None = None) -> None:
    """Take a nested value apart into records. A small group of fields stays with its owner; a list of things, or a group whose key says what it holds, stands alone."""
    if len(where) > DEEPEST:
        return
    if isinstance(value, list):
        _walk_list(value, where, found, named)
    elif isinstance(value, dict):
        _walk_dict(value, where, found, named)
    elif isinstance(value, str) and value.strip():
        found.texts.append((value, (*where, named) if named else where))


def _walk_list(items: list, where: tuple[str, ...], found: Found, named: str | None) -> None:
    if items and all(isinstance(x, str) for x in items):
        found.texts.append(("\n".join(items), (*where, named) if named else where))
    elif items and all(isinstance(x, list) for x in items):
        head = items[0]
        if len(head) == 2 and meaning.place(where) == "lineage" and all(len(x) == 2 and all(isinstance(y, str) for y in x) for x in items):
            found.records += [Record({"from": a, "to": b}, where) for a, b in items]
        elif all(isinstance(x, str) for x in head):
            for row in items[1:]:
                _walk_dict(dict(zip(head, row)), where, found, named)
    elif items and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in items):
        found.records.append(Record({"series": items}, where, named))
    else:
        for x in items:
            walk(x, where, found, named)


def _walk_dict(value: dict, where: tuple[str, ...], found: Found, named: str | None) -> None:
    if known := cloud.plain(value):
        kind, fields = known
        found.records.append(Record({k: v for k, v in fields.items() if v not in (None, "", [], {})}, (*where, kind), named))
        return
    value = {str(k): _unpacked(v) for k, v in value.items()}
    if opened := _opened(value):
        about, value = opened
        where = (*where, about)
    if _is_table_of_names(value, where):
        for key, item in value.items():
            if meaning.place((key,)):
                walk(item, (*where, key), found, named)
            elif isinstance(item, dict) and not _only_days(item):
                _walk_dict(item, where, found, key)
            else:
                walk(item, (*where, key) if isinstance(item, dict) else where, found, key)
        return
    if len(value) == 1 and isinstance(inner := next(iter(value.values())), dict) and len(inner) > 1 and not meaning.is_day(next(iter(value))):  # {"event": {...}}: a wrapper says nothing itself
        _walk_dict(inner, (*where, *value) if meaning.place(tuple(value)) else where, found, named)
        return
    own: dict[str, Any] = {}
    alone: list[tuple[str, Any]] = []
    said = {role for key, item in value.items() if not isinstance(item, (dict, list)) for role in meaning.roles(meaning.spelled(key))}
    for key, item in value.items():
        name = meaning.spelled(key)
        if isinstance(item, dict) and item and _stands_alone(name, item) and not _describes(name, item, said, where, named):
            alone.append((key, item))
        elif isinstance(item, dict):
            own.update(_flat(name, item))
        elif isinstance(item, list) and (span := _span(item)):
            own.update({f"{name}.{k}": v for k, v in span.items()})
        elif isinstance(item, list) and any(isinstance(x, (dict, list)) for x in item) and (not meaning.is_part(name) or _are_edges(item)):
            alone.append((key, item))
        elif isinstance(item, list) and len(item) > 1 and meaning.place((key,)) in ("log", "alert") and all(isinstance(x, str) for x in item):
            alone.append((key, item))
        elif isinstance(item, str) and "\n" in item.strip() and meaning.place((key,)) in ("log", "change") and not meaning.roles(name) & {"message", "diff"}:
            alone.append((key, item))
        elif item not in (None, "", [], {}):
            own[name] = item
    if any(not meaning.is_part(name.partition(".")[0]) or meaning.roles(name) & {"upstream", "downstream", "outputs", "diff"} for name in own):  # metadata alone is no record
        found.records.append(Record(own, where, named))
    owner = named or next((v for role in ("job", "table", "service", "name") for k, v in own.items() if role in meaning.roles(k) and isinstance(v, str)), None) if where and len(where) > 1 else named
    at = next((v for role in ("start", "time", "end") for k, v in own.items() if role in meaning.roles(k)), None) or next((v for k, v in own.items() if k.rpartition(".")[2] == "generated_at"), None)
    for key, item in alone:
        if at and isinstance(item, list) and meaning.place((key,)) not in ("change", "alert", "past"):  # the results listed in a run belong to the time of that run
            item = [{**x, "time": at} if isinstance(x, dict) and _untimed_result(x) else x for x in item]
        walk(item, (*where, key), found, owner)


_TIMES = {"start", "end", "time", "day", "fired"}
_TELLS = _TIMES | {"message", "title", "error", "status", "before", "after", "diff", "files", "change_id", "sql", "edge_from", "edge_to"}


def _roles_in(value: dict) -> set[str]:
    return {role for k in value for role in meaning.roles(meaning.spelled(str(k)))}


def _are_edges(items: list) -> bool:
    """Every item names both of its ends, so the list is about the whole platform and not about the record it stands in."""
    return all(isinstance(x, dict) and {"edge_from", "edge_to"} <= _roles_in(x) or isinstance(x, list) and len(x) == 2 and all(isinstance(y, str) for y in x) for x in items)


def _describes(name: str, item: dict, said: set[str], where: tuple[str, ...], named: str | None) -> bool:
    """Whether a group is part of the record it stands in. log: {level: error} says neither when nor what happened; the commit inside a list of commits is that commit; settings belong to their job."""
    kind, around = meaning.place((name,)), meaning.place(where)
    if kind == around and said and any(not isinstance(v, (dict, list)) for v in item.values()):
        return True
    if any(isinstance(v, (dict, list)) for v in item.values()):
        return False
    if kind == "config":
        return bool(named) or around == "lineage"
    return bool(said & {"job", "table", "service", "name", "message", "id", "change_id", *_TIMES}) and not _roles_in(item) & _TELLS


def _span(items: list) -> dict[str, Any] | None:
    """The steps of one run, each with nothing but a name and its times. The run began with the first and ended with the last."""
    if not items or not all(isinstance(x, dict) and _roles_in(x) & {"start", "end"} and not _roles_in(x) & (_TELLS - _TIMES) for x in items):
        return None
    times = {role: sorted(str(v) for x in items for k, v in x.items() if v and role in meaning.roles(meaning.spelled(str(k)))) for role in ("start", "end")}
    return {role: found[0 if role == "start" else -1] for role, found in times.items() if found}


def _untimed_result(value: dict) -> bool:
    return bool(_roles_in(value) & {"status", "exit_code"}) and not _roles_in(value) & _TIMES and not any(isinstance(v, list) and _span(v) for v in value.values())


_CONTENT = {"data", "payload", "body", "detail", "event_data", "attributes", "value", "record"}
_ABOUT = {"type", "event_type", "detail_type", "event", "event_name", "kind", "action", "topic"}
_WHEN = {"time", "timestamp", "ts", "event_time", "occurred_at", "publish_time", "created_at"}


def _opened(value: dict) -> tuple[str, dict] | None:
    """An event in an envelope: one field holds the content, the others say what kind of event it is and when it was sent.
    Returns what it is about and the content, together with whatever the envelope says and the content doesn't."""
    spelled = {meaning.spelled(k): k for k in value}
    inside = [k for name, k in spelled.items() if name in _CONTENT and isinstance(value[k], dict) and len(value[k]) > 1]
    about = next((str(value[k]) for name, k in spelled.items() if name in _ABOUT and isinstance(value[k], str)), "")
    sent = next((value[k] for name, k in spelled.items() if name in _WHEN and not isinstance(value[k], (dict, list))), None)
    if len(inside) != 1 or not about or sent is None or any(isinstance(x, (dict, list)) for k, v in value.items() if k != inside[0] and isinstance(v, (dict, list)) for x in (v.values() if isinstance(v, dict) else v)):
        return None
    content = value[inside[0]]
    roles = _roles_in(content)
    subject = next((value[k] for name, k in spelled.items() if name in ("subject", "key", "entity") and isinstance(value[k], str)), None)
    said = {k: value[k] for name, k in spelled.items() if name not in _ABOUT | _WHEN | {"subject", "key", "entity"} and not isinstance(value[k], (dict, list)) and (own := meaning.roles(name)) and not own & roles}
    said |= dict(time=sent if not roles & {"time", "start", "fired"} else None, name=subject if not roles & {"job", "table", "service", "name", "change_id"} else None)
    return re.sub(r"[^A-Za-z0-9]+", "_", about), {**{k: v for k, v in said.items() if v is not None}, **content}


def _unpacked(value: Any) -> Any:
    """A JSON text inside a field, as message queues send it."""
    if isinstance(value, str) and re.match(r"\s*[{\[]", value) and len(value) > 20:
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _is_table_of_names(value: dict, where: tuple[str, ...]) -> bool:
    """{"orders": {...}, "customers": {...}}: the keys are names of things and the values say something about each."""
    if not value or not all(isinstance(v, (dict, list)) for v in value.values()):
        return False
    known = sum(bool(meaning.place((k,)) or meaning.roles(meaning.spelled(k)) or meaning.is_part(meaning.spelled(k))) for k in value)
    return known <= len(value) / 2 if meaning.place(where) else known == 0 and len(value) > 1


def _only_days(value: dict) -> bool:
    return bool(value) and all(meaning.is_day(k) for k in value)


def _stands_alone(name: str, item: dict) -> bool:
    if meaning.place((name,)) and not meaning.is_part(name):
        return True
    return _only_days(item) or any(isinstance(v, list) and any(isinstance(x, dict) for x in v) for v in item.values()) or (len(item) > 1 and all(isinstance(v, dict) for v in item.values()))


def _flat(name: str, item: dict) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, v in item.items():
        inner = f"{name}.{meaning.spelled(str(key))}"
        if isinstance(v, dict):
            out.update(_flat(inner, v))
        elif v not in (None, "", []):
            out[inner] = v
    return out
