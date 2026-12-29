"""Plain text: log lines of any layout, the output of git log, a diff, a dependency drawn with arrows, or a few sentences."""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from secant_court.said import shape

from . import meaning
from .times import STAMP, moment

_LEVEL = re.compile(r"(?<![\w./-])(TRACE|DEBUG|INFO|INFORMATION|NOTICE|WARN(?:ING)?|ERROR|ERR|SEVERE|CRITICAL|CRIT|FATAL|EMERGENCY|ALERT)(?![\w/-])")
_PAIRS = re.compile(r"""([A-Za-z_][\w.\-]*)=("(?:[^"\\]|\\.)*"|'[^']*'|\S+)""")
_NAME = r"[A-Za-z][\w./\-]{1,80}"
_SPEAKER = re.compile(rf"^\s*(?:\[(?P<a>{_NAME})(?:\[\d+\])?(?::\d+)?\]|(?P<b>{_NAME})(?:\[\d+\])?:(?=\s)|\((?P<c>{_NAME})\)|(?P<d>{_NAME})\s+[-|]\s)\s*[-:|]?\s*")
_BRACES = re.compile(r"^\s*\{[^}]*\}\s*")
_COMMIT = re.compile(r"^commit\s+([0-9a-f]{7,40})\b.*$", re.M)
_SHORT_COMMIT = re.compile(r"^\s*[*|\s]*([0-9a-f]{7,40})\s+(?:\(([^)]*)\)\s+)?(\S.*)$")
_DIFF_FILE = re.compile(r"^(?:diff --git a/(\S+) b/\S+|\+\+\+ (?:b/)?(\S+)|Index: (\S+))", re.M)
_ARROW = re.compile(r"\s*(?:-+>|=+>|→|⟶|>>)\s*")
_NODE = re.compile(r"^[\w.\-:/ ]{1,120}$")
LONGEST = 2_000


@dataclass
class Line:
    ts: str
    level: str
    msg: str
    node: str = ""
    where: tuple[str, ...] = ()


@dataclass
class Commit:
    id: str
    at: str | None
    summary: str
    files: list[str] = field(default_factory=list)
    diff: str = ""
    source: str = "the Git log"


def log_lines(text: str, where: tuple[str, ...]) -> list[Line]:
    """Every line that starts with a time. A line without one belongs to the line before it, as in a stack trace."""
    found: list[Line] = []
    for raw in text.splitlines():
        line = raw.strip()
        stamp = STAMP.search(line[:60])
        pairs = dict(_PAIRS.findall(line)) if line.count("=") >= 2 else {}
        at = moment(stamp.group(0)) if stamp else next((m for k, v in pairs.items() if "time" in meaning.roles(meaning.spelled(k)) and (m := moment(v.strip("\"'")))), None)
        if not at:
            if found and line and len(found[-1].msg) < LONGEST:
                found[-1].msg += f"\n{line}"
            continue
        found.append(_from_pairs(at, pairs, where) or _from_text(at, line[:stamp.start()] + line[stamp.end():] if stamp else line, where))
    return found


def _from_pairs(at: str, pairs: dict[str, str], where: tuple[str, ...]) -> Line | None:
    """time=... level=error component=loader msg="..." """
    said = {role: v.strip("\"'") for k, v in pairs.items() for role in meaning.roles(meaning.spelled(k))}
    if "message" not in said:
        return None
    return Line(at, meaning.level(said.get("level", "info")) or "INFO", said["message"], said.get("job") or said.get("table") or said.get("service") or "", where)


def _from_text(at: str, rest: str, where: tuple[str, ...]) -> Line:
    rest = rest.strip(" \t[]|,;-")
    level, speaker = "", ""
    for _ in range(4):  # the level, the speaker and a source position come in any order
        if (m := _LEVEL.match(rest.lstrip("[<("))) and not level:
            level, rest = meaning.level(m.group(1)) or "INFO", rest.lstrip("[<(")[m.end():].lstrip(" ]>):|-\t")
        elif m := _BRACES.match(rest):
            rest = rest[m.end():]
        elif (m := _SPEAKER.match(rest)) and not speaker and not meaning.level(next(filter(None, m.groups()))):
            speaker, rest = next(filter(None, m.groups())), rest[m.end():]
        else:
            break
    if not level and (m := _LEVEL.search(rest[:60])):
        level = meaning.level(m.group(1)) or "INFO"
    return Line(at, level or "INFO", rest.strip(" -:|\t") or rest, speaker, where)


def commits(text: str) -> list[Commit]:
    """What git log printed, long or on one line each."""
    marks = list(_COMMIT.finditer(text))
    found = []
    for mark, after in zip(marks, [*marks[1:], None]):
        block = text[mark.end():after.start() if after else None]
        head, _, diff = block.partition("\ndiff --git ")
        diff = f"diff --git {diff}" if diff else ""
        date = re.search(r"^(?:Commit)?Date:\s*(.+)$", head, re.M)
        body = [x.strip() for x in re.sub(r"^(Author|AuthorDate|Commit|CommitDate|Date|Merge):.*$", "", head, flags=re.M).splitlines() if x.strip()]
        listed = [x.split("|")[0].strip() for x in body if re.match(r"^[\w./\-]+\.\w+\s*\|\s*\d+", x)]
        said = [x for x in body if not re.match(r"^[\w./\-]+\.\w+\s*(\|.*)?$|^\d+ files? changed", x)]
        plain = [x for x in body if re.match(r"^[\w\-]+(/[\w.\-]+)*\.\w+$", x)]
        found.append(Commit(mark.group(1)[:10], moment(date.group(1)) if date else None, " ".join(said)[:LONGEST], list(dict.fromkeys([*listed, *plain, *files_in(diff)])), diff))
    if found:
        return found
    for line in text.splitlines():
        if m := _SHORT_COMMIT.match(line):
            stamp = STAMP.search(line)
            said = (m.group(3)[:stamp.start() - m.start(3)] + m.group(3)[stamp.end() - m.start(3):] if stamp and stamp.start() >= m.start(3) else m.group(3)).strip(" -|:")
            found.append(Commit(m.group(1)[:10], moment(stamp.group(0)) if stamp else None, re.sub(r"\s*[|]\s*", " ", said)))
    return found


def files_in(diff: str) -> list[str]:
    return list(dict.fromkeys(next(filter(None, m.groups())) for m in _DIFF_FILE.finditer(diff) if next(filter(None, m.groups())) != "/dev/null"))


def sides(diff: str) -> tuple[str, str]:
    """The lines a diff takes out, and the lines it puts in."""
    out = {"-": [], "+": []}
    for line in diff.splitlines():
        if line[:1] in out and not line.startswith(("---", "+++")):
            out[line[0]].append(line[1:].rstrip())
    return "\n".join(out["-"]), "\n".join(out["+"])


def undone(diff: str, now: str) -> str | None:
    """The file as it was before a diff, from the file as it is now. None when the diff does not end in this file."""
    old, new = [], []
    text = now.replace("\r\n", "\n").strip("\n").split("\n")
    blocks: list[tuple[list[str], list[str]]] = []
    for line in diff.splitlines():
        if line.startswith("@@"):
            old, new = [], []
            blocks.append((old, new))
        elif blocks and line[:1] in (" ", "-", "+", "") and not line.startswith(("--- ", "+++ ")):
            if line[:1] != "+":
                old.append(line[1:])
            if line[:1] != "-":
                new.append(line[1:])
    for old, new in blocks:
        while new and old and not new[-1] and not old[-1]:
            new.pop()
            old.pop()
        at = next((i for i in range(len(text) - len(new) + 1) if [x.rstrip() for x in text[i:i + len(new)]] == [x.rstrip() for x in new]), None)
        if at is None or not new:
            return None
        text[at:at + len(new)] = old
    return "\n".join(text) if blocks else None


def arrows(text: str) -> list[tuple[str, str]]:
    """a -> b -> c, or [a, b] >> c, as edges."""
    edges = []
    for line in text.splitlines():
        parts = [[x.strip(" \"'`*") for x in p.strip(" []()").split(",")] for p in _ARROW.split(line.strip(" \t-*•"))]
        if len(parts) > 1 and all(x and _NODE.match(x) and x.count(" ") <= 2 for p in parts for x in p):
            edges += [(a, b) for left, right in zip(parts, parts[1:]) for a in left for b in right]
    return edges


def is_log(text: str) -> bool:
    """Most lines, or several of them, begin with a time. A sentence that mentions one is no log."""
    said = [x.strip().lstrip("[({<\"' ") for x in text.splitlines() if x.strip()]
    begin = sum(bool((m := STAMP.search(x[:40])) and m.start() < 12) or bool(re.match(r"(?:ts|time|timestamp|at)=", x)) for x in said)
    return begin > 0 and (begin >= 3 or begin * 2 >= len(said))


def is_git_log(text: str) -> bool:
    lines = [x for x in text.splitlines() if x.strip()]
    return bool(_COMMIT.search(text)) or (bool(lines) and sum(bool(_SHORT_COMMIT.match(x) and re.search(r"\d", x[:10])) for x in lines) > 0.7 * len(lines))


def is_diff(text: str) -> bool:
    return bool(re.search(r"^diff --git |^--- .+\n\+\+\+ ", text, re.M))


def a_share_of_every_kind(entries: list[dict[str, Any]], most: int, began: str) -> list[dict[str, Any]]:
    """Auditor B8: when there are more lines than are kept, a noisy one must not push out the rare ones or the time before the start. Lines of one kind (the same
    service, level and wording, on the same side of the start) are kept at even steps, as many of each kind as fit, and each counts for the ones after it."""
    if len(entries) <= most:
        return entries
    kinds: dict[tuple, list[int]] = defaultdict(list)
    for i, e in sorted(enumerate(entries), key=lambda x: x[1]["ts"]):
        kinds[e.get("node"), e.get("level"), shape(str(e.get("msg") or "")), e["ts"] >= began].append(i)
    room, left, kept = most, len(kinds), {}
    for alike in sorted(kinds.values(), key=lambda x: (len(x), x[0])):  # the rarest kinds first: what they don't need goes to the others
        if not room:
            break
        few = min(len(alike), max(room // left, 1))
        room, left = room - few, left - 1
        for k in range(few):
            part = alike[k * len(alike) // few:(k + 1) * len(alike) // few]
            count = sum(c if isinstance(c := entries[i].get("count"), int) and c > 0 else 1 for i in part)
            kept[part[0]] = entries[part[0]] if count == 1 else {**entries[part[0]], "count": count}
    return [kept[i] for i in sorted(kept)]


_DATED = re.compile(r"\b\d{4}-\d\d-\d\d\b")
_TIMED = re.compile(r"^\s*(\d\d:\d\d(?::\d\d)?)(Z| UTC)?\s+(.+)$")
_RELEASE = re.compile(r"([\w.-]+)\s+(deployed|released|rolled out|changed)\s*[:—-]\s*(.+)", re.I)
_ENTRY = re.compile(r"([\w.-]+)\s+logs?\s*:\s*(.+)", re.I)


def report_events(text: str, where: tuple[str, ...]) -> tuple[list[Line], list[Commit]]:
    """Extract explicit UTC events on one dated day. Ignore retrospective verdicts."""
    dates = set(_DATED.findall(text))
    if len(dates) != 1:
        return [], []
    day = dates.pop()
    events, releases = [], []
    for raw in text.splitlines():
        match = _TIMED.match(raw)
        if not match or not (match[2] or "UTC" in text[:160]):
            continue
        at = moment(day + "T" + match[1] + "Z")
        if not at:
            continue
        if change := _RELEASE.fullmatch(match[3]):
            releases.append(Commit(change[1], at, change[3][:LONGEST], source="/".join(where)))
        elif tagged := re.fullmatch(r"([A-Za-z][\w.-]*-\d+):\s+(.+)", match[3]):
            events.append(Line(at, "INFO", tagged[0][:LONGEST], where=where))
        elif entry := _ENTRY.fullmatch(match[3]):
            line = _from_text(at, entry[2], where)
            line.node = entry[1]
            events.append(line)
    return events, releases
