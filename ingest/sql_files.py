"""Stored queries as plain SQL. dbt models are read too: ref(), source() and config() are resolved, incremental blocks are left out as in a
full refresh. Any other macro stays in the text; the engine then says that the query cannot be replayed instead of guessing."""
from __future__ import annotations

import re
from pathlib import PurePosixPath

_CONFIG = re.compile(r"\{\{-?\s*config\s*\(.*?\)\s*-?\}\}", re.S)
_REF = re.compile(r"""\{\{-?\s*ref\s*\(\s*(?:['"][^'"]+['"]\s*,\s*)?['"]([^'"]+)['"]\s*\)\s*-?\}\}""")
_SOURCE = re.compile(r"""\{\{-?\s*source\s*\(\s*['"][^'"]+['"]\s*,\s*['"]([^'"]+)['"]\s*\)\s*-?\}\}""")
_INCREMENTAL = re.compile(r"\{%-?\s*if\s+is_incremental\(\)\s*-?%\}.*?\{%-?\s*endif\s*-?%\}", re.S)
_NOTE = re.compile(r"\{#.*?#\}", re.S)


def plain_sql(text: str | None) -> str:
    text = text or ""
    if "{" in text:
        for pattern, instead in ((_NOTE, ""), (_CONFIG, ""), (_INCREMENTAL, ""), (_REF, r"\1"), (_SOURCE, r"\1")):
            text = pattern.sub(instead, text)
    return text.strip()


def job_name(path: str) -> str:
    return PurePosixPath(path).stem
