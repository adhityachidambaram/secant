"""What Secant took from the evidence, before anything is judged: every file and what became of it, the parts of the platform, what happened
when, the readings that left their usual range, what was assumed and what is missing.

This module only retells what the reader and the engine's own measures say. It names no cause, and an investigation never waits for it or fails
because of it. The result is one small file per run, so a page can show it while the run goes on, and also when no incident could be made."""
from __future__ import annotations

import io
import json
import logging
import re
import zipfile
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timezone
from pathlib import Path

from guardrails.injection_guard import shown_all
from guardrails.redactor import SemanticRedactor
from ingest.anything.sources import manifest, open_all
from secant_court.bundle import Bundle
from secant_court.files import read_json
from secant_court.paths import moment as seconds
from secant_court.telemetry import LEAD_SECONDS, Move, Telemetry, levels

from .picture import graph

log = logging.getLogger("secant.service")
MOST_FILES, MOST_MOMENTS, MOST_READINGS, POINTS = 400, 200, 24, 60
SEARCHED_BYTES, SEARCHED_FILE = 40_000_000, 10_000_000
_OWN = {"alert.json": "alert", "jobs.json": "pipeline map", "runs.json": "runs", "changes.json": "changes", "logs.jsonl": "log lines", "ledger.json": "ledger", "metrics.json": "table measurements",
        "sql.json": "queries", "past_incidents.json": "past incidents", "snapshot.duckdb": "copy of the data", "telemetry.csv": "readings", "traces.jsonl": "requests"}


def _file(data: Path, run_id: int) -> Path:
    return data / "breakdowns" / f"run-{run_id}.json"


def read(data: Path, run_id: int) -> dict | None:
    return read_json(_file(data, run_id), {})[0] or None


def keep(data: Path, run_id: int, make: Callable[[], dict]) -> dict | None:
    """Never in the way: whatever goes wrong here goes to the log, and the run goes on."""
    try:
        found, file = make(), _file(data, run_id)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(found, default=str), encoding="utf-8")
        return found
    except Exception:
        log.exception("no breakdown for this run", extra=dict(run=run_id))
        return None


def of_evidence(folder: Path, given: Path | None, source: str) -> dict:
    """`folder` holds the evidence as the engine reads it, `given` the files as somebody handed them in, if anybody did."""
    told, listed = read_json(folder / "source.json", {})[0], read_json(folder / "manifest.json", {})[0]
    files = _named(listed["files"]) if listed.get("files") else _own_files(folder)
    with Bundle(folder) as b:
        node = b.alert["node"]
        drawn = graph(b, {}, b.ancestors(node) | {node})
        began = seconds(str(b.alert.get("started_at") or b.alert["fired_at"])) - (0 if b.alert.get("started_at") else LEAD_SECONDS)
        moves = levels(b.telemetry, began) if b.telemetry else {}
        odd = sorted(((part, m) for part, found in moves.items() for m in found if m.out), key=lambda x: -max(abs(x[1].rise), min(x[1].spreads, 50) / 50))
        services, ran = _services(b, moves), {r["job"] for r in b.runs if r["day"] == b.alert["day"]}
        moments = _moments(b, odd, _Search(given if given else None))
        counts = {k: n for k, n in (told.get("understood") or dict(change=len(b.changes), run=len(b.runs), **{"log lines": len(b.logs)})).items() if n}
        return shown_all(dict(
            source=source, refused=None, files=files[:MOST_FILES], more_files=max(0, len(files) - MOST_FILES), understood=counts,
            moments=moments[:MOST_MOMENTS], more_moments=max(0, len(moments) - MOST_MOMENTS),
            parts=[_part(n, node, ran) for n in drawn["nodes"] if n["id"] not in services]
            + [dict(id=s, kind="service", state="abnormal" if why or s == node else "ok", why=why or ("the alert is about it" if s == node else None), layer=0) for s, why in services.items()],
            links=sorted({*map(tuple, drawn["edges"]), *_calls(b)}), links_are=b.alert.get("lineage") if b.alert.get("lineage") in ("stated", "assumed") else "stated" if source == "project" else "unknown",
            readings=[_reading(part, m, b.telemetry) for part, m in odd[:MOST_READINGS]], readings_seen=len(b.telemetry.series) if b.telemetry else 0,
            assumed=told.get("assumed") or [], not_used=told.get("not_used") or [], missing=told.get("not_available") or []))


def of_refused(given: Path, why: str) -> dict:
    """No incident could be made of the files. What each of them was taken for is said all the same, so the next try can be a better one."""
    found = open_all(given)
    files = _named(manifest(found)["files"])
    return shown_all(dict(source="files", refused=why, files=files[:MOST_FILES], more_files=max(0, len(files) - MOST_FILES), understood={k: n for k, n in dict(records=len(found.records), texts=len(found.texts), spans=len(found.spans),
                          readings=len(found.samples)).items() if n}, moments=[], more_moments=0, parts=[], links=[], links_are="unknown", readings=[], readings_seen=len(found.samples), assumed=[], not_used=found.not_read, missing=[]))


# files ------------------------------------------------------------------------------------------------------------------------------------
def _named(files: list[dict]) -> list[dict]:
    mask = SemanticRedactor()
    return [dict(file=mask.redact_text(f["file"]), kind=f.get("kind") or "unknown", status=f.get("status", "processed"), note=mask.redact_text(str(f.get("note") or "")), bytes=f.get("bytes")) for f in files]


def _own_files(folder: Path) -> list[dict]:
    """An evidence folder that was already in Secant's own format, or copied from a project."""
    return [dict(file=f.name, kind=_OWN[f.name], status="processed", note="", bytes=f.stat().st_size) for f in sorted(folder.iterdir()) if f.name in _OWN]


class _Search:
    """Where the words of a finding stand in the files that were handed in. The engine keeps no line numbers, so the words are looked for again."""

    def __init__(self, given: Path | None) -> None:
        self.files = list(self._read(given)) if given else []

    @staticmethod
    def _read(given: Path) -> Iterator[tuple[str, list[str]]]:
        left = SEARCHED_BYTES
        for file in [given] if given.is_file() else sorted(p for p in given.rglob("*") if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(given).parts):
            name, size = file.name if given.is_file() else file.relative_to(given).as_posix(), file.stat().st_size
            if size > min(left, SEARCHED_FILE):
                continue
            blob = file.read_bytes()
            left -= size
            for inner, content in _inside(name, blob) if blob[:4] == b"PK\x03\x04" else [(name, blob)]:
                if b"\0" not in content[:4096]:
                    yield inner, content.decode("utf-8-sig", errors="replace").splitlines()

    def find(self, at: str, part: str, *words: str | None, near: str | None = None) -> dict | None:
        """The first line that holds one of these texts, best with the time of day and the part's name beside it. Short words stand everywhere and prove nothing;
        a mere name (`near`) counts only beside the time."""
        clock = at[11:16]
        for text in filter(None, [*words, near]):
            wanted = max(re.split(r"<[A-Z_]+\d*>|\n", str(text)), key=len, default="").strip()[:80]
            if len(wanted) < 6:
                continue
            forms = {wanted, json.dumps(wanted)[1:-1], json.dumps(wanted, ensure_ascii=False)[1:-1]}
            hits = [(clock not in line, part not in line, i, name, n) for i, (name, lines) in enumerate(self.files) for n, line in enumerate(lines, 1) if any(f in line for f in forms)]
            if hits and (text is not near or not min(hits)[0]):
                *_, name, line = min(hits)
                return dict(file=SemanticRedactor().redact_text(name), line=line)
        return None


def _inside(name: str, blob: bytes) -> Iterator[tuple[str, bytes]]:
    """The files of a ZIP, one level deep, read in memory only."""
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as z:
            for i in z.infolist():
                if not i.is_dir() and i.file_size <= SEARCHED_FILE:
                    yield f"{name}//{i.filename}", z.read(i)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError, OSError):
        return


# what happened, and where ----------------------------------------------------------------------------------------------------------------
def _moments(b: Bundle, odd: list[tuple[str, Move]], search: _Search) -> list[dict]:
    """In the order it happened. Of the lines a part wrote again and again, the first one stands for all."""
    alert, out = b.alert, []

    def add(at: str, kind: str, part: str | None, what: str, *words: str | None, near: str | None = None) -> None:
        out.append(dict(at=str(at)[:19], kind=kind, part=str(part or ""), what=str(what)[:400], where=search.find(str(at), str(part or ""), *words, near=near)))
    summary = str(alert.get("summary") or alert.get("description") or _numbers(alert))
    add(alert["fired_at"], "alert", alert["node"], summary, summary, *str(alert.get("description") or "").split("\n"), str(alert.get("id")))
    for c in b.changes:
        add(c["at"], "change", c["target"], c["summary"], c["summary"], c.get("commit"), c["id"])
    failed = [r for r in b.runs if r["status"] in ("FAILED", "PARTIAL")]
    for r in failed:
        add(r.get("end") or r["start"], "failure", r["job"], r["error"] or "The run failed", r["error"], near=r["job"])
    said: dict[tuple[str, str], int] = {}
    for e in b.logs:
        key = (e["node"], re.sub(r"\d+", "#", e["msg"])[:120])
        said[key] = said.get(key, 0) + 1
        if e["level"] == "ERROR" and said[key] == 1 and not any(r["error"] and r["error"] in e["msg"] for r in failed):
            add(e["ts"], "error", e["node"], e["msg"], e["msg"])
    first: dict[str, tuple[float, Move]] = {}
    for part, m in odd:
        if m.since is not None and (part not in first or m.since < first[part][0]):
            first[part] = (m.since, m)
    for part, (since, m) in first.items():
        out.append(dict(at=_clock(since), kind="reading", part=part, what=_said(m), where=None))
    return sorted(out, key=lambda m: m["at"])


def _numbers(alert: dict) -> str:
    """An alert without words still has its figures."""
    if alert.get("observed") is None:
        return "No number for the day"
    return f"{alert['observed']:,.2f}" + (f" where {alert['expected']:,.2f} was expected" if alert.get("expected") is not None else " was reported")


def _said(m: Move) -> str:
    """The engine's words for a reading. A level that is the same before and after means that only short jumps left the usual range."""
    return m.text if f"{m.level:.3g}" != f"{m.usual:.3g}" else f"{m.measure} jumped for short moments"


def _clock(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")


def _part(n: dict, alerted: str, ran: set[str]) -> dict:
    """A box of the pipeline map as far as the evidence goes: a job that no run is known of is unknown, not well."""
    state, why = n["state"], n["why"]
    if n["id"] == alerted and n["id"] not in ran and state != "abnormal":
        state, why = "abnormal", "the alert is about it"
    elif n["kind"] == "job" and n["id"] not in ran and state == "ok":
        state = "unknown"
    return dict(id=n["id"], kind=n["kind"], state=state, why=why, layer=n["layer"])


def _services(b: Bundle, moves: dict[str, list[Move]]) -> dict[str, str | None]:
    """Everything that sent readings or served requests, with its clearest odd reading. Jobs of the pipeline map keep their own box."""
    names = {*moves, *(s.service for s in b.spans)} - (set(b.jobs) if len(b.jobs) > 1 else set())
    worst = {part: max((m for m in found if m.out), key=lambda m: (m.rise, m.spreads), default=None) for part, found in moves.items()}
    return {n: _said(worst[n]) if worst.get(n) else None for n in sorted(filter(None, names))}


def _calls(b: Bundle) -> set[tuple[str, str]]:
    """Which service asked which, from the recorded requests."""
    of = {(s.trace, s.id): s.service for s in b.spans if s.id}
    return {(asker, s.service) for s in b.spans if s.parent and (asker := of.get((s.trace, s.parent))) and asker != s.service}


def _reading(part: str, m: Move, t: Telemetry) -> dict:
    return dict(part=part, measure=m.measure, text=_said(m), usual=m.usual, since=_clock(m.since) if m.since is not None else None, points=_thinned(t.times, t.series.get(f"{part}_{m.measure}") or []))


def _thinned(times: list[float], values: Iterable[float | None]) -> list[tuple[float, float]]:
    """Averages of equal parts. A part keeps its highest value where that stands far above the rest, so a short spike is not smoothed away."""
    held = [(t, v) for t, v in zip(times, values) if v is not None]
    step = max(1, -(-len(held) // POINTS))
    out = []
    for i in range(0, len(held), step):
        some = [v for _, v in held[i:i + step]]
        mean, top = sum(some) / len(some), max(some)
        out.append((held[i][0], round(top if top > 3 * abs(mean) else mean, 6)))
    return out
