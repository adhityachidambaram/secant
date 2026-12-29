"""Files that arrive one by one and may be large: each is written to disk while it comes in, and nothing is held in memory.

An intake is a folder that belongs to one person until they start the investigation or a day has passed. What a file is, is told from its first
bytes and said at once, before anybody waits for a run. Nothing that arrives is ever opened by a program, unpacked to disk or run."""
from __future__ import annotations

import hashlib
import json
import secrets
import shutil
import threading
import time
from collections.abc import AsyncIterator
from pathlib import Path

from fastapi.concurrency import run_in_threadpool

from ingest.anything.sources import kind_of

from .handed_in import MOST_FILES, safe_path
from .review import Refused
from .security import Person

LARGEST_FILE, MOST_BYTES = 200_000_000, 500_000_000
OPEN_AT_ONCE, KEPT_SECONDS = 3, 24 * 3600
DESCRIPTION = "incident_description.txt"  # the reader takes a text of this name for what a person says about the incident
_PIECE, _HEAD = 1 << 20, 4096
# what Secant can't read, by the first bytes; the words say what helps instead
_UNREADABLE = (
    (b"\x89PNG", "picture", "Secant can't read pictures yet. Type what it shows into the description"),
    (b"\xff\xd8\xff", "picture", "Secant can't read pictures yet. Type what it shows into the description"),
    (b"GIF8", "picture", "Secant can't read pictures yet. Type what it shows into the description"),
    (b"%PDF", "PDF", "Secant can't read PDFs yet. Hand in the text of it"),
    (b"\xd4\xc3\xb2\xa1", "network capture", "Secant can't read network captures. Export the connections as CSV or JSON"),
    (b"\xa1\xb2\xc3\xd4", "network capture", "Secant can't read network captures. Export the connections as CSV or JSON"),
    (b"\x0a\x0d\x0d\x0a", "network capture", "Secant can't read network captures. Export the connections as CSV or JSON"),
    (b"\xd0\xcf\x11\xe0", "old Office file", "Save it as CSV or text"),
    (b"SQLite format 3", "SQLite database", "Export the tables as CSV"),
    (b"7z\xbc\xaf", "7z archive", "Pack it as ZIP or TAR"),
    (b"Rar!", "RAR archive", "Pack it as ZIP or TAR"),
    (b"MZ", "program", "Programs are no evidence and are never run"),
    (b"\x7fELF", "program", "Programs are no evidence and are never run"),
)


def look(name: str, head: bytes) -> tuple[str, bool, str]:
    """(what the file is, whether the reader can open it, what to know about it), from its first bytes before its name."""
    suffix = Path(name).suffix.lower()
    if not head:
        return "empty", False, "The file is empty"
    if head.startswith(b"%PDF") and suffix == ".pdf":
        return "PDF", True, "Text only. Scanned images require a text export."
    for start, kind, note in _UNREADABLE:
        if head.startswith(start) and not (start == b"MZ" and b"\0" not in head):
            return kind, False, note
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "picture", False, _UNREADABLE[0][2]
    if packed := kind_of(name, head):
        if packed == "zip" and suffix in (".xlsx", ".docx") and (b"[Content_Types].xml" in head or b"xl/" in head or b"word/" in head):
            return "Office file", True, "Visible text and cached values only"
        if packed == "zip" and suffix in (".xlsx", ".docx", ".pptx"):
            return "Office file", False, "Save it as CSV or text"
        return {"gz": "compressed file"}.get(packed, f"{packed.upper()} archive"), True, "The files inside are listed after the investigation starts"
    if head.startswith(b"PAR1"):
        return "Parquet table", suffix == ".parquet", "" if suffix == ".parquet" else "Name it .parquet to have it read"
    if suffix == ".duckdb":
        return "DuckDB database", True, ""
    if head.startswith(b"Obj\x01"):
        return "Avro records", True, ""
    if b"\0" in head and not head.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "unknown binary file", False, "It holds no text and no format that Secant knows"
    return {".csv": "table", ".tsv": "table", ".json": "JSON", ".jsonl": "JSON lines", ".yaml": "YAML", ".yml": "YAML", ".sql": "SQL", ".log": "log"}.get(suffix, "text"), True, ""


class Intakes:
    """The open intakes of everybody. What is on its way counts towards the limit as well, so many files at once can't pass it together."""

    def __init__(self, data: Path) -> None:
        self.home, self.ready = data / "intake", data / "handed_in"
        self._coming: dict[tuple[str, str], int] = {}
        self._lock = threading.Lock()

    def open(self, who: Person) -> str:
        """A new intake. Those nobody came back to for a day are removed, and beyond a few per person the oldest gives way."""
        mine = []
        for folder in self.home.glob("*/"):
            about = self._about(folder)
            if about is None or time.time() - about["at"] > KEPT_SECONDS:
                shutil.rmtree(folder, ignore_errors=True)
            elif about["owner"] == who.id:
                mine.append((about["at"], folder))
        for _, folder in sorted(mine)[:max(0, len(mine) - OPEN_AT_ONCE + 1)]:
            shutil.rmtree(folder, ignore_errors=True)
        intake = secrets.token_hex(12)
        (self.home / intake / "files").mkdir(parents=True)
        (self.home / intake / "about.json").write_text(json.dumps(dict(owner=who.id, at=time.time(), files={})), encoding="utf-8")
        return intake

    async def take(self, who: Person, intake: str, path: str, length: int, pieces: AsyncIterator[bytes]) -> dict:
        """One file, written as it comes. It counts only when all of it arrived; until then it has another name."""
        folder, name = self._mine(who, intake), safe_path(path)
        key = (intake, name.as_posix())
        self._reserve(folder, key, length)
        part, target = folder / f"{secrets.token_hex(6)}.part", folder / "files" / name
        try:
            seen, got, head = hashlib.sha256(), 0, b""
            with part.open("wb") as file:
                async for piece in _gathered(pieces):
                    got += len(piece)
                    if got > length:
                        raise Refused(413, "more arrived than was announced; try again")
                    head = head or piece[:_HEAD]
                    await run_in_threadpool(lambda p=piece: (file.write(p), seen.update(p)))
            if got != length:
                raise Refused(422, "the file did not arrive whole; try again")
            kind, readable, note = look(name.name, head)
            entry = dict(path=name.as_posix(), bytes=got, sha256=seen.hexdigest(), kind=kind, readable=readable, note=note)
            with self._lock:
                about = self._about(folder)
                if about is None:
                    raise Refused(404, "this intake was closed meanwhile")
                try:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    part.replace(target)
                except OSError as exc:
                    raise Refused(422, f"{name.as_posix()} can't stand beside a file or folder of the same name") from exc
                same = next((k for k, f in about["files"].items() if f["sha256"] == entry["sha256"] and k != key[1]), None)
                about["files"][key[1]] = entry
                self._note(folder, about)
            return entry | dict(same_as=same)
        finally:
            self._coming.pop(key, None)
            part.unlink(missing_ok=True)

    def drop(self, who: Person, intake: str, path: str) -> None:
        folder, name = self._mine(who, intake), safe_path(path).as_posix()
        with self._lock:
            about = self._about(folder)
            if about is None or about["files"].pop(name, None) is None:
                raise Refused(404, "no such file in this intake")
            (folder / "files" / name).unlink(missing_ok=True)
            self._note(folder, about)

    def close(self, who: Person, intake: str, description: str) -> Path:
        """The folder to investigate. From here on the files are those of a run and are not changed any more."""
        folder = self._mine(who, intake)
        with self._lock:
            about = self._about(folder)
            if about is None or any(k[0] == intake for k in self._coming):
                raise Refused(409, "a file is still arriving; wait for it to end")
            if not about["files"] and not description:
                raise Refused(422, "hand in at least one file, or describe what happened")
            if description:
                name = DESCRIPTION if DESCRIPTION not in about["files"] else f"{secrets.token_hex(3)}_{DESCRIPTION}"
                (folder / "files" / name).write_text(description, encoding="utf-8")
            target = self.ready / intake[:12]
            target.parent.mkdir(parents=True, exist_ok=True)
            (folder / "files").replace(target)
        shutil.rmtree(folder, ignore_errors=True)
        return target

    # small things ----------------------------------------------------------------------------------------------------------------------
    def _mine(self, who: Person, intake: str) -> Path:
        """Another person's intake looks like none at all. The name is only ever compared with what is there, never joined as typed."""
        folder = next((f for f in self.home.glob("*/") if f.name == intake), None)
        about = self._about(folder) if folder else None
        if folder is None or about is None or about["owner"] != who.id:
            raise Refused(404, "this intake is closed or was never opened")
        return folder

    def _reserve(self, folder: Path, key: tuple[str, str], length: int) -> None:
        if length > LARGEST_FILE:
            raise Refused(413, f"one file may be {LARGEST_FILE // 1_000_000} MB at most")
        with self._lock:
            about = self._about(folder) or dict(files={})
            others = {k: f["bytes"] for k, f in about["files"].items() if k != key[1]} | {k: n for (i, k), n in self._coming.items() if i == key[0] and k != key[1]}
            if key in self._coming:
                raise Refused(409, "this file is already arriving")
            if len(others) >= MOST_FILES:
                raise Refused(422, f"at most {MOST_FILES} files make one incident")
            if sum(others.values()) + length > MOST_BYTES:
                raise Refused(413, f"the files together may be {MOST_BYTES // 1_000_000} MB at most")
            self._coming[key] = length

    @staticmethod
    def _about(folder: Path) -> dict | None:
        try:
            return json.loads((folder / "about.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    @staticmethod
    def _note(folder: Path, about: dict) -> None:
        fresh = folder / "about.new"
        fresh.write_text(json.dumps(about), encoding="utf-8")
        fresh.replace(folder / "about.json")


async def _gathered(pieces: AsyncIterator[bytes]) -> AsyncIterator[bytes]:
    """The network hands over small pieces; the disk gets one megabyte at a time."""
    kept, size = [], 0
    async for piece in pieces:
        kept.append(piece)
        size += len(piece)
        if size >= _PIECE:
            yield b"".join(kept)
            kept, size = [], 0
    if size:
        yield b"".join(kept)
