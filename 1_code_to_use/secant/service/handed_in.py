"""Incidents handed in as files, and the practice incidents that come with Secant. Both are investigated like any other bundle.

Names and contents of handed-in files are untrusted: every name is rebuilt from safe characters below the service's own data folder."""
from __future__ import annotations

import base64
import binascii
import re
import secrets
from pathlib import Path, PurePosixPath

from .database import Database, now
from .review import Refused
from .security import AuditLog

EXAMPLES = Path(__file__).resolve().parent.parent / "bundles"
_TITLES = {"sql_error": "SQL error", "data_quality": "Bad data", "access": "Access denied"}
MOST_BYTES, MOST_FILES, DEEPEST = 10_000_000, 200, 4
_UNSAFE = re.compile(r"[^A-Za-z0-9._ -]+")
_DEVICES = {"con", "prn", "aux", "nul", *(f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10))}


def examples() -> list[dict]:
    """The practice incidents on disk: one folder each, named `full_<number>_<kind of failure>`."""
    found = []
    for folder in sorted(EXAMPLES.glob("full_*")) if EXAMPLES.is_dir() else []:
        kind = folder.name.split("_", 2)[-1]
        found.append(dict(name=folder.name, title=_TITLES.get(kind, kind.replace("_", " ").capitalize())))
    return found


def example(name: str) -> tuple[str, Path]:
    """Looked up in the list, never joined to a path as typed."""
    if name not in {e["name"] for e in examples()}:
        raise Refused(404, "no such practice incident")
    return f"practice-{name.split('_', 2)[-1].replace('_', '-')}", EXAMPLES / name


def safe_path(path: str) -> Path:
    """A relative path inside the upload's folder, or a refusal. Folders are kept because the reader uses their names."""
    parts = PurePosixPath(path.replace("\\", "/")).parts
    if not parts or len(parts) > DEEPEST or any(p in ("..", "/") or ":" in p for p in parts):
        raise Refused(422, "a file name may not point outside the upload")
    cleaned = []
    for part in parts:
        part = _UNSAFE.sub("_", part).strip(" .")[:100] or "file"
        cleaned.append(f"_{part}" if part.split(".")[0].lower() in _DEVICES else part)
    return Path(*cleaned)


def save(data: Path, files: list[tuple[str, str]]) -> Path:
    """(name, content in base64) written under a new folder of its own. Nothing outside it is touched."""
    if len(files) > MOST_FILES:
        raise Refused(422, f"at most {MOST_FILES} files make one incident")
    decoded, total = [], 0
    for name, content in files:
        try:
            blob = base64.b64decode(content, validate=True)
        except (binascii.Error, ValueError) as exc:
            raise Refused(422, "a file did not arrive whole; try again") from exc
        total += len(blob)
        if total > MOST_BYTES:
            raise Refused(413, f"the files together may be {MOST_BYTES // 1_000_000} MB at most")
        decoded.append((safe_path(name), blob))
    home = data / "handed_in" / secrets.token_hex(6)
    for name, blob in decoded:
        (home / name).parent.mkdir(parents=True, exist_ok=True)
        (home / name).write_bytes(blob)
    return home


def project_for(db: Database, audit: AuditLog, name: str, folder: Path, by: str) -> int:
    """One entry per practice incident or upload, so it can be looked at again."""
    with db.write() as con:
        row = con.execute("SELECT id FROM projects WHERE name = ?", [name]).fetchone()
        if row:
            con.execute("UPDATE projects SET file = ? WHERE id = ?", [str(folder), row["id"]])
            return row["id"]
        con.execute("INSERT INTO projects (name, file, added_by, added_at) VALUES (?, ?, (SELECT id FROM users WHERE name = ?), ?)", [name, str(folder), by, now()])
        audit.add(con, by, "files handed in", name)
        return con.execute("SELECT id FROM projects WHERE name = ?", [name]).fetchone()["id"]


def is_live(file: str) -> bool:
    """A live project can be read again tomorrow; files that were handed in are what they are."""
    return Path(file).name == "secant.yaml"
