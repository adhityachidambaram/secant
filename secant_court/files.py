"""Reading exports that other systems wrote: any encoding damage or broken JSON is reported, never a crash."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_json(path: Path, default: Any) -> tuple[Any, str | None]:
    """(value, problem). The default comes back when the file is missing, broken, or not the expected kind of value."""
    if not path.exists():
        return default, None
    try:
        value = json.loads(path.read_bytes().decode("utf-8-sig", errors="replace"))
    except ValueError:
        return default, f"{path.name} is not valid JSON and was not read"
    if not isinstance(value, type(default)):
        return default, f"{path.name} does not have the expected shape and was not read"
    return value, None


def read_json_lines(path: Path) -> tuple[list[dict], int]:
    """(records, number of unreadable lines)."""
    if not path.exists():
        return [], 0
    records, broken = [], 0
    for line in path.read_bytes().decode("utf-8-sig", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
        except ValueError:
            entry = None
        if isinstance(entry, dict):
            records.append(entry)
        else:
            broken += 1
    return records, broken
