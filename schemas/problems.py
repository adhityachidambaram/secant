"""What is wrong with a file or a setting, in one line a person can act on."""
from __future__ import annotations

from collections.abc import Mapping

from pydantic import ValidationError

SHOWN = 4


def in_one_line(exc: ValidationError, names: Mapping[str, str] | None = None) -> str:
    """names: what the outside calls a field, where that differs from the code."""
    names = names or {}
    found = [f"{'.'.join(names.get(str(part), str(part)) for part in e['loc'])}: {e['msg']}" for e in exc.errors(include_url=False)]
    return "; ".join(found[:SHOWN]) + (f"; and {len(found) - SHOWN} more" if len(found) > SHOWN else "")
