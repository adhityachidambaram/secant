"""What a field, a file or a word means, whatever it is called. The words themselves are in names.yaml."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from .times import is_day

NAMES = yaml.safe_load((Path(__file__).parent / "names.yaml").read_text(encoding="utf-8"))
_ROLES: dict[str, set[str]] = {}
for _role, _names in NAMES["fields"].items():
    for _name in _names:
        _ROLES.setdefault(_name, set()).add(_role)
_PLACES = {word: kind for kind, words in NAMES["places"].items() for word in words}
_MEASURES = {name: measure for measure, names in NAMES["measures"].items() for name in names}
_ZONE = re.compile(r"_(?:utc|gmt|ist|iso|iso8601|local)$")  # time_utc is a time
_FAILED = re.compile(r"\b(?:fail(?:ed|ure|s)?|errors?|exception|crash(?:ed)?|denied|timed out|aborted|killed)\b", re.I)
_CHANGED = re.compile(r"\b(?:merged|deploy(?:ed|ment)?|released|rolled out|upgraded?|bump(?:ed)?|changed|updated|removed|revoked|rotated|migrated|renamed|added|enabled|disabled|edited|applied|switched|patched|reverted|raised|lowered)\b", re.I)
_MANY = {"nodes", "items", "list", "names", "ids", "refs", "tables", "jobs", "tasks", "models", "datasets", "assets", "entries", "elements"}
_NUMBER = re.compile(r"^\s*[-+]?[$€£₹]?\s*([-+]?\d[\d,_ ]*(?:\.\d+)?|\.\d+)(?:e[-+]?\d+)?\s*(%|[A-Za-z]{0,4})\s*$")


@lru_cache(maxsize=4096)
def spelled(key: str) -> str:
    """startTime, start-time, "Start Time" and @start_time are one name. A day stays as it is."""
    if is_day(str(key)):
        return str(key).strip()
    key = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", "_", str(key).strip())
    return re.sub(r"[^a-z0-9.]+", "_", key.lower()).strip("_.")


@lru_cache(maxsize=4096)
def roles(name: str) -> frozenset[str]:
    owner, _, last = name.rpartition(".")
    last = _ZONE.sub("", last)
    if last in _MANY and (neighbours := _ROLES.get(owner.rpartition(".")[2], set()) & {"upstream", "downstream", "outputs", "reaches"}):  # depends_on: {nodes: [...]}
        return frozenset(neighbours)
    return frozenset(_ROLES.get(last, ()))


@lru_cache(maxsize=4096)
def loose_roles(name: str) -> frozenset[str]:
    """alert_severity is a severity and pipeline_status a status: the end of a name says what it is."""
    words = name.rpartition(".")[2].split("_")
    return next((frozenset(_ROLES[end]) for i in range(1, len(words)) if (end := "_".join(words[i:])) in _ROLES), frozenset())


@lru_cache(maxsize=4096)
def place(where: tuple[str, ...]) -> str | None:
    """What kind of record stands here, by the word nearest to it."""
    for part in reversed(where):
        name = spelled(part)
        if name in _PLACES:
            return _PLACES[name]
        words = [w for w in re.split(r"[_.]", name) if w]
        pairs = ["_".join(p) for p in zip(words, words[1:])]
        named = [_PLACES[w] for w in (*pairs, *reversed(words)) if w in _PLACES]
        if found := next((k for k in named if k != "log" or len(set(named)) == 1), None):  # a change log lists changes, a run log runs
            return "past" if {"past", "previous", "prior", "similar", "historical", "resolved", "closed"} & set(words) and found in ("alert", "past", "log") else found
    return None


def is_part(name: str) -> bool:
    return any(name in NAMES["fields"].get(role, ()) or name == role for role in NAMES["parts"])


def measure(name: str) -> str | None:
    """rows for row_count, num_rows and so on."""
    name = spelled(name)
    return _MEASURES.get(name) or next((_MEASURES[end] for i in range(1, name.count("_") + 1) if (end := "_".join(name.split("_")[i:])) in _MEASURES), None)


# auditor A9: what a number is counted in. 3GB is more than 512MB, and 250ms less than 1.2s. "5m" and "5B" can mean two things and are left as they stand.
_COUNTED_IN = {"k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9, "T": 1e12, "bn": 1e9, "Bn": 1e9, "BN": 1e9, "mn": 1e6, "Mn": 1e6, "lakh": 1e5, "cr": 1e7, "Cr": 1e7,
               "kB": 1e3, "KB": 1e3, "kb": 1e3, "MB": 1e6, "mb": 1e6, "GB": 1e9, "gb": 1e9, "TB": 1e12, "tb": 1e12, "Ki": 2.0 ** 10, "Mi": 2.0 ** 20, "Gi": 2.0 ** 30, "Ti": 2.0 ** 40,
               "KiB": 2.0 ** 10, "MiB": 2.0 ** 20, "GiB": 2.0 ** 30, "TiB": 2.0 ** 40, "ns": 1e-9, "us": 1e-6, "ms": 1e-3, "min": 60.0, "mins": 60.0, "h": 3600.0, "hrs": 3600.0}
_BELOW = re.compile(r"^\s*\(\s*([$€£₹]?\s*[\d,]+(?:\.\d+)?)\s*\)\s*$")  # (500), as accounts write 500 less
_COMMA = re.compile(r"^(\s*[-+]?\s*[$€£₹]?\s*)(\d{1,3}(?:\.\d{3})+|\d+),(\d{1,2})(\s*(?:%|[A-Za-z]{0,4})\s*)$")  # 1.234,56 and 12,5


def number(value: Any) -> float | None:
    """1234.5, "1,234.5", "$1,234.50", "12%" (as 0.12), "(500)" (as -500), "12,5" (as 12.5), "1.5M" and "512MB"."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return float(value) if value == value and abs(value) != float("inf") else None
    if isinstance(value, str) and (m := _BELOW.match(value)):
        return None if (found := number(m.group(1))) is None else -found
    if isinstance(value, str) and (m := _COMMA.match(value)):
        value = f"{m.group(1)}{m.group(2).replace('.', '')}.{m.group(3)}{m.group(4)}"
    if not isinstance(value, str) or not (m := _NUMBER.match(value)) or is_day(value):
        return None
    try:
        found = float(re.sub(r"[^\d.eE+-]", "", value.replace("%", "").rstrip("abcdfghijklmnopqrstuvwxyzABCDFGHIJKLMNOPQRSTUVWXYZ ")))
    except ValueError:
        return None
    return found / 100 if m.group(2) == "%" else found * _COUNTED_IN.get(m.group(2), 1)


def level(value: Any) -> str | None:
    said = spelled(str(value))
    return next((name for name, words in NAMES["levels"].items() if said in words), None)


def severity(value: Any) -> str | None:
    if value is None:
        return None
    said = spelled(str(value)).replace("_", "")
    return next((name for name, words in NAMES["severities"].items() if said in words), None)


def alert_kind(text: str) -> str:
    text = text.lower()
    return next((kind for kind, words in NAMES["alert_kinds"].items() if any(w in text for w in words)), "other")


def change_kind(said: str, files: list[str], text: str) -> str:
    """The kind a record states about itself, then its files, then its words."""
    if (own := spelled(said)) in (*NAMES["change_kinds"], "sql", "code"):
        return own
    if any(f.lower().endswith(".sql") for f in files):
        return "schema" if re.search(r"\balter\b|\bddl\b|migrat", " ".join([*files, text]).lower()) else "sql"
    for source in (said, " ".join(files), text):
        low = re.sub(r"[_\-/.]+", " ", source.lower())
        if found := next((kind for kind, words in NAMES["change_kinds"].items() if any(re.search(rf"\b{re.escape(w)}", low) for w in words)), None):
            return found
        if source is said and re.search(r"\bsql\b|\bquery\b|\bmodel\b", low):
            return "sql"
    return "code"


def tells_a_change(text: str) -> bool:
    """An entry of a timeline: "PR #812 merged" is a change, "the job failed" is not."""
    return bool(_CHANGED.search(text)) and not _FAILED.search(text)


def tells_a_failure(text: str) -> bool:
    return bool(_FAILED.search(text))


def is_sentence(value: Any) -> bool:
    return isinstance(value, str) and len(value) > 12 and value.count(" ") >= 2


def writes(call: str) -> bool:
    """Does the name of an administrative call say that something was changed? SetIamPolicy does, GetIamPolicy does not."""
    last = re.split(r"[./]", str(call))[-1]
    words = spelled(last).split("_")
    return bool(words) and words[0] in NAMES["writing_calls"]
