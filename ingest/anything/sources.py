"""Open whatever an incident came in and hand out what it holds, as it was found. Nothing is written, run or fetched."""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

import yaml

from . import cloud, meaning
from .times import STAMP

LARGEST, MOST_FILES, DEEPEST = 50_000_000, 2_000, 12
_TEXT = {"", ".log", ".txt", ".out", ".err", ".md", ".rst"}
_CONFIG = {".toml", ".ini", ".cfg", ".conf", ".env", ".properties", ".tf", ".hcl"}
_NO_NEWS = {"readme", "license", "licence", "contributing", "changelog"}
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


def open_all(path: Path) -> Found:
    found = Found()
    for name, content, real in _files(path, found):
        _read(name, content, real, found)
    return found


def _files(path: Path, found: Found) -> Iterator[tuple[str, bytes, Path | None]]:
    """(name inside the bundle, content, the real file). A zip is read in memory, so nothing it holds can be put anywhere else."""
    if path.is_file() and path.suffix.lower() == ".zip":
        yield from _zipped(path.name, path.read_bytes(), found)
        return
    if path.is_file():
        yield from _one(path.name, path, found)
        return
    files = sorted(p for p in path.rglob("*") if p.is_file() and not _SKIP & set(p.relative_to(path).parts))
    found.repositories += [g.parent for g in (path / ".git", *path.glob("*/.git")) if g.exists()]
    if len(files) > MOST_FILES:
        found.not_read.append(f"{len(files) - MOST_FILES} of {len(files)} files: more than one incident needs")
    for file in files[:MOST_FILES]:
        yield from _one(file.relative_to(path).as_posix(), file, found)


def _one(name: str, file: Path, found: Found) -> Iterator[tuple[str, bytes, Path | None]]:
    if file.stat().st_size > LARGEST and file.suffix.lower() not in (".duckdb", ".parquet"):
        found.not_read.append(f"{name}: larger than {LARGEST // 1_000_000} MB")
    elif file.suffix.lower() == ".zip":
        yield from _zipped(name, file.read_bytes(), found)
    elif file.suffix.lower() in (".duckdb", ".parquet"):
        found.databases.append(file)
    else:
        yield name, file.read_bytes(), file


def _zipped(name: str, content: bytes, found: Found) -> Iterator[tuple[str, bytes, Path | None]]:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            entries = [i for i in z.infolist() if not i.is_dir() and not _SKIP & set(PurePosixPath(i.filename).parts)]
            if sum(i.file_size for i in entries) > 4 * LARGEST or len(entries) > MOST_FILES:
                found.not_read.append(f"{name}: too large once unpacked")
                return
            for i in entries:
                yield i.filename, z.read(i), None
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        found.not_read.append(f"{name}: {exc}")


def _read(name: str, content: bytes, real: Path | None, found: Found) -> None:
    place = PurePosixPath(name)
    if place.suffix.lower() == ".gz":
        try:
            content, place = gzip.decompress(content)[:LARGEST], place.with_suffix("")
        except (OSError, EOFError):
            found.not_read.append(f"{name}: damaged")
            return
    suffix, where = place.suffix.lower(), (*place.parent.parts, place.stem)
    if b"\0" in content[:4096] and not content.startswith((b"\xff\xfe", b"\xfe\xff")):
        found.not_read.append(f"{name}: not text")
        return
    text = content.decode("utf-16" if content.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig", "replace")
    if not text.strip():
        return
    if suffix in (".jsonl", ".ndjson") or (suffix in {".json", *_TEXT} and text.lstrip()[:1] in "{["):
        if not _json(text, where, found):
            found.texts.append((text, where)) if suffix in _TEXT else found.not_read.append(f"{name}: not valid JSON")
    elif suffix in (".yaml", ".yml"):
        try:
            for part in yaml.safe_load_all(text):
                walk(part, where, found)
        except yaml.YAMLError:
            found.not_read.append(f"{name}: not valid YAML")
    elif suffix in (".csv", ".tsv", ".psv"):
        rows = table_rows(text)
        found.records += [Record({meaning.spelled(k): v for k, v in r.items() if k and v not in (None, "")}, where) for r in rows]
        found.tables["/".join(where)] = rows
    elif suffix == ".sql":
        found.queries[place.stem] = text
    elif suffix in (".diff", ".patch"):
        found.texts.append((text, (*where, "diff")))
    elif suffix in _CONFIG:
        found.settings[name] = text
    elif suffix in _TEXT:
        text = _fenced(_drawn_tables(text, where, found), where, found)
        if place.stem.lower() not in _NO_NEWS or meaning.place(where[:-1]) or STAMP.search(text):
            found.texts.append((text, where))
    elif suffix not in (".py", ".js", ".java", ".go", ".sh"):
        found.not_read.append(f"{name}: no reader for {suffix} files")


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


def _json(text: str, where: tuple[str, ...], found: Found) -> bool:
    try:
        walk(json.loads(text), where, found)
        return True
    except ValueError:
        pass
    lines, bad = [], 0
    for line in filter(str.strip, text.splitlines()):
        try:
            lines.append(json.loads(line))
        except ValueError:
            bad += 1
    if not lines or bad > len(lines):
        return False
    if bad:
        found.not_read.append(f"{'/'.join(where)}: {bad} broken line(s)")
    walk(lines, where, found)
    return True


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
