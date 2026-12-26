"""Polite downloads that can be stopped and resumed: retries, checksums, and one manifest row per address.

A file that is already there with the recorded checksum is not fetched again. A partial file (.part) is continued. An answer that asks for a
sign-in, a licence click or a payment is recorded as refused and never worked around."""
from __future__ import annotations

import csv
import hashlib
import threading
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, fields
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

import httpx

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "download_manifest.csv"
AGENT = "secant-research/1.0 (read-only incident research)"
REFUSED = {401: "sign-in required", 402: "payment required", 403: "the site refuses automated access", 451: "not available for legal reasons"}
RETRY = {408, 425, 429, 500, 502, 503, 504}


@dataclass
class Item:
    id: str
    url: str
    path: str
    kind: str = "page"
    licence: str = "not stated"
    expected: str = ""  # md5:... or sha256:...


@dataclass
class Row:
    id: str
    kind: str
    url: str
    path: str
    status: str
    reason: str
    bytes: int
    sha256: str
    expected: str
    checksum_ok: str
    licence: str
    retrieved_at: str


_gates: dict[str, threading.Semaphore] = {}
_lock = threading.Lock()


def _gate(url: str, room: int) -> threading.Semaphore:
    """A limit on the connections to one site at the same time."""
    with _lock:
        return _gates.setdefault(urlsplit(url).netloc, threading.Semaphore(room))


def digest(path: Path, name: str = "sha256") -> str:
    h = hashlib.new(name)
    with path.open("rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


def _checked(item: Item, path: Path) -> str:
    if not item.expected:
        return "no published checksum"
    name, _, value = item.expected.partition(":")
    return "yes" if digest(path, name) == value else "no"


def _get(client: httpx.Client, item: Item, target: Path) -> tuple[str, str]:
    part = target.with_name(target.name + ".part")
    why = ""
    for attempt in range(4):
        have = part.stat().st_size if part.exists() else 0
        try:
            with client.stream("GET", item.url, headers={"Range": f"bytes={have}-"} if have else {}) as r:
                if r.status_code == 416:
                    part.unlink()
                    continue
                if r.status_code in RETRY:
                    why = f"HTTP {r.status_code}"
                    wait = r.headers.get("retry-after", "")
                    time.sleep(min(int(wait) if wait.isdigit() else 2 ** attempt, 20))
                    continue
                if r.status_code >= 400:
                    return ("refused" if r.status_code in REFUSED else "failed"), REFUSED.get(r.status_code, f"HTTP {r.status_code}")
                with part.open("ab" if r.status_code == 206 else "wb") as f:
                    for block in r.iter_bytes(1 << 18):
                        f.write(block)
            part.replace(target)
            return "acquired", ""
        except httpx.HTTPError as exc:
            why = f"{type(exc).__name__}: {str(exc)[:80]}"
            time.sleep(2 ** attempt / 2)
    return "failed", why or "gave up after four attempts"


def known() -> dict[str, Row]:
    if not MANIFEST.exists():
        return {}
    with MANIFEST.open(encoding="utf-8", newline="") as f:
        return {r["id"]: Row(**{**r, "bytes": int(r["bytes"] or 0)}) for r in csv.DictReader(f)}


def _keep(done: list[Row]) -> None:
    """The manifest is read again before it is written, so two downloads can run at the same time."""
    with _lock:
        rows = known() | {r.id: r for r in done}
        with MANIFEST.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, [x.name for x in fields(Row)], lineterminator="\n")
            writer.writeheader()
            writer.writerows(asdict(rows[k]) for k in sorted(rows))


def fetch(items: Iterable[Item], workers: int = 16, timeout: float = 25, retry_failed: bool = False, keep_each: bool = False, per_site: int = 2) -> dict[str, Row]:
    rows, items = known(), list(items)

    def one(item: Item) -> Row:
        target, old = ROOT / item.path, rows.get(item.id)
        if old and old.url == item.url and (old.status != "acquired" and not retry_failed or old.status == "acquired" and target.exists() and target.stat().st_size == old.bytes):
            return old
        target.parent.mkdir(parents=True, exist_ok=True)
        have = target.exists() and item.expected and _checked(item, target) == "yes"
        with _gate(item.url, per_site):
            status, why = ("acquired", "") if have else _get(client, item, target)
        good = status == "acquired"
        checked = _checked(item, target) if good else ""
        if checked == "no":
            status, why = "quarantined", "the checksum differs from the published one"
        row = Row(item.id, item.kind, item.url, item.path if good else "", status, why, target.stat().st_size if good else 0, digest(target) if good else "", item.expected, checked, item.licence, datetime.now(UTC).isoformat(timespec="seconds"))
        if keep_each:
            _keep([row])
        return row

    with httpx.Client(headers={"User-Agent": AGENT}, follow_redirects=True, timeout=timeout) as client, ThreadPoolExecutor(workers) as pool:
        done = list(pool.map(one, items))
    _keep(done)
    return {r.id: r for r in done}
