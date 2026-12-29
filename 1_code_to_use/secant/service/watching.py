"""Looks at the servers' readings all the time and says what is unusual. Four ways to notice, because no single one catches everything:

  limit          a reading stands where things break, whatever is usual here (a full disk)
  usual range    it left the range this very server has kept, by a change large enough to matter, and stayed out, or it doubled or halved beyond
                 all it did in six hours
  steady growth  something that can fill up grows all the time and would be full within a day
  silence        a server that sent readings has stopped

If this time of day has looked like that on earlier days, only the limit still counts. That needs three days of readings.

A signal is an observation, never a verdict. It names no cause. Somebody has to start the investigation, and that one works on a copy of the readings."""
from __future__ import annotations

import json
import logging
import secrets
import statistics
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .database import Database
from .handed_in import project_for
from .readings import HOUR, Readings, about, usual
from .review import Refused
from .runs import ITSELF, Runner
from .security import AuditLog, Person

log = logging.getLogger("secant.service")
LOOK_BACK, LATELY, GAP = 6 * HOUR, 180, 600  # compared with these six hours, without the newest ten minutes
ENOUGH, IN_A_ROW, SPREADS, NEAR = 30, 3, 6.0, 4.0
SILENT_AFTER, OVER_AFTER = 120, 300
GROWS_FOR, FULL_WITHIN = 2 * HOUR, 24 * HOUR
TOGETHER, ONE_CLOCK, NEW_USUAL = 0.8, 30, 24 * HOUR  # what has lasted a day is usual from then on


@dataclass(frozen=True)
class Finding:
    measure: str
    method: str
    severity: str
    text: str
    value: float | None
    usual: float | None


def iso(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds")


def said(value: float, unit: str) -> str:
    """A number as people write it, with its unit."""
    if unit == "B/s":
        for size, word in ((1e9, "GB/s"), (1e6, "MB/s"), (1e3, "KB/s")):
            if abs(value) >= size:
                return f"{value / size:.1f} {word}"
    number = f"{value:,.0f}" if abs(value) >= 100 or value == int(value) else f"{value:.1f}" if abs(value) >= 1 else f"{value:.2f}"
    return f"{number}{unit}" if unit in ("%", "/s") else f"{number} {unit}".strip()


def judge(measure: str, points: list[tuple[float, float]], now: float, earlier_days: list[tuple[float, float]] = (), opened: float | None = None) -> Finding | None:
    """One measure of one server, at this moment, the oldest point first. While a signal is open the comparison stays with the time before it `opened`: a fault
    that lasts must not become what is usual."""
    kind = about(measure)
    lately = [v for t, v in points if t > now - LATELY]
    if len(lately) < IN_A_ROW:
        return None
    level, held = statistics.median(lately), [(t, v) for t, v in points if (opened or now) - LOOK_BACK < t < (opened or now) - GAP]
    before = [v for _, v in held]
    if kind.limit is not None and min(lately) >= kind.limit:
        return Finding(measure, "limit", "HIGH", f"{kind.words} is at {said(level, kind.unit)}. Above {said(kind.limit, kind.unit)} things start to fail.", level, statistics.median(before) if before else None)
    learned = len(earlier_days) >= 3
    if learned:
        low, high = min(low for low, _ in earlier_days), max(high for _, high in earlier_days)
        slack = kind.matters / 4 if kind.unit == "%" else 0.15 * high
        if low - min(slack, 0.15 * low) <= level <= high + slack:
            return None
    if len(before) >= ENOUGH:
        middle, spread = usual(before, kind.matters)
        side = 1 if level > middle else -1
        far = abs(level - middle) > max(SPREADS * spread, kind.matters) and all((v - middle) * side > NEAR * spread for v in lately)
        # In the first days nobody knows yet that every morning looks like this. Until then only what came suddenly counts, not what crept up.
        just_before = [v for t, v in held if t > held[-1][0] - 1200]
        sudden = learned or opened or abs(level - statistics.median(just_before)) > abs(level - middle) / 2
        if sudden and (far or (kind.unit != "%" and _another_size(before, lately, kind.matters / 5, earlier_days if learned else ()))):
            return Finding(measure, "usual range", "MEDIUM", f"{kind.words} went {'up' if side > 0 else 'down'} from about {said(middle, kind.unit)} to {said(level, kind.unit)}.", level, middle)
    return _fills_up(measure, points, now, level)


def _another_size(before: list[float], lately: list[float], least: float, earlier_days: list[tuple[float, float]]) -> bool:
    """A measure that swings all day has a wide usual range, and traffic that stops stays inside it. So also: every newest reading is more than twice what
    nine in ten were below, or less than half of what nine in ten were above, in these six hours or at this time on every earlier day. Not for shares, where from 2 to 5 percent is nothing."""
    tenths = statistics.quantiles(before, n=10)
    ranges = [(tenths[0], tenths[-1]), *([(min(low for low, _ in earlier_days), max(high for _, high in earlier_days))] if earlier_days else [])]
    return any((min(lately) > 2 * high and min(lately) - high > least) or (max(lately) < low / 2 and low - max(lately) > least) for low, high in ranges)


def _fills_up(measure: str, points: list[tuple[float, float]], now: float, level: float) -> Finding | None:
    kind = about(measure)
    grown = [(t, v) for t, v in points if t > now - GROWS_FOR]
    if not kind.fills or kind.limit is None or len(grown) < ENOUGH or grown[-1][0] - grown[0][0] < GROWS_FOR * 0.8:
        return None
    size = len(grown) // 8
    steps = [statistics.median(v for _, v in grown[i * size:(i + 1) * size]) for i in range(8)]
    rise = steps[-1] - steps[0]
    if rise < kind.matters / 5 or any(b < a for a, b in zip(steps, steps[1:])) or sum(b > a for a, b in zip(steps, steps[1:])) < 6:
        return None
    left = (kind.limit - level) / rise * GROWS_FOR * 7 / 8
    if left > FULL_WITHIN:
        return None
    return Finding(measure, "steady growth", "LOW", f"{kind.words} has grown for two hours without a pause and is at {said(level, kind.unit)}. At this pace it reaches {said(kind.limit, kind.unit)} in about "
                   f"{'an hour' if left < 1.5 * HOUR else f'{left / HOUR:.0f} hours'}.", level, steps[0])


def on_one_clock(points: list[tuple[float, float]], step: int = ONE_CLOCK) -> dict[int, float]:
    """The average of every half minute, so that measures and servers can be set side by side."""
    held: dict[int, list[float]] = {}
    for t, v in points:
        held.setdefault(int(t // step), []).append(v)
    return {k: statistics.fmean(v) for k, v in held.items()}


def moved_with(measure: str, series: dict[str, list[tuple[float, float]]], now: float) -> list[str]:
    """The other measures that went up and down with it in the last half hour. That they moved together says nothing about which came first."""
    lately = {m: on_one_clock([p for p in points if p[0] > now - 1800]) for m, points in series.items()}
    mine, out = lately.get(measure, {}), []
    for other, theirs in lately.items():
        both = sorted(mine.keys() & theirs.keys())
        a, b = [mine[k] for k in both], [theirs[k] for k in both]
        if other != measure and len(both) >= 20 and max(a) > min(a) and max(b) > min(b) and max(b) - min(b) >= about(other).matters and abs(r := statistics.correlation(a, b)) >= TOGETHER:
            out.append((abs(r), other))
    return [m for _, m in sorted(out, reverse=True)[:4]]


class Watch:
    """Keeps the list of signals up to date. One measure of one server has one open signal at most."""

    def __init__(self, db: Database, readings: Readings, runner: Runner, audit: AuditLog, data: Path, clock: Callable[[], float] = time.time) -> None:
        self.db, self.readings, self.runner, self.audit, self.data, self.clock = db, readings, runner, audit, data, clock
        self._stopping, self._thread, self._tidied, self._since = threading.Event(), None, 0.0, None

    def start(self, every: float) -> None:
        if every:
            self._thread = threading.Thread(target=self._go, args=[every], name="secant-signals", daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stopping.set()
        if self._thread:
            self._thread.join(timeout=10)

    def _go(self, every: float) -> None:
        while not self._stopping.wait(every):
            try:
                self.look()
            except Exception:  # the next look comes all the same
                log.exception("could not look at the readings")

    def look(self) -> None:
        now = self.clock()
        self._since = self._since or now
        if now - self._tidied > HOUR / 4:
            self.readings.tidy(now)
            self._tidied = now
        with self.db.read() as con:
            assets = con.execute("SELECT id, name FROM assets WHERE retired_at IS NULL").fetchall()
        for a in assets:
            self._keep(a["id"], a["name"], *self._found(a["id"], now), now)

    def _found(self, asset: int, now: float) -> tuple[list[Finding], dict]:
        last = self.readings.last(asset)
        if last is None:
            return [], {}
        with self.db.read() as con:
            opened = {r["measure"]: datetime.fromisoformat(r["opened_at"]).timestamp() for r in con.execute("SELECT measure, opened_at FROM signals WHERE asset_id = ? AND closed_at IS NULL", [asset])}
        opened = {m: t for m, t in opened.items() if now - t < NEW_USUAL}
        if now - last > SILENT_AFTER:
            if now - self._since <= SILENT_AFTER:  # Secant itself has only just started: the collectors get the time to come back
                return [], {}
            return [Finding("readings", "silence", "HIGH", f"No reading has arrived since {iso(last)[11:16]} UTC. The server, its network or its collector may have stopped.", None, None)], {}
        series = self.readings.since(asset, min([now, *opened.values()]) - LOOK_BACK, now)
        found = [f for m, points in series.items() if (f := judge(m, points, now, self.readings.same_hour(asset, m, now), opened.get(m)))]
        return found, series

    def _keep(self, asset: int, name: str, found: list[Finding], series: dict, now: float) -> None:
        by = {f.measure: f for f in found}
        with self.db.read() as con:
            opened = {r["measure"]: dict(r) for r in con.execute("SELECT * FROM signals WHERE asset_id = ? AND closed_at IS NULL", [asset])}
        if not by and not opened:
            return
        with self.db.write() as con:
            for m, f in by.items():
                about_it = dict(method=f.method, severity="HIGH" if len(by) >= 3 else f.severity, text=f.text, value=f.value, usual=f.usual, together=json.dumps(moved_with(m, series, now)), last_at=iso(now))
                if m in opened:
                    con.execute(f"UPDATE signals SET {', '.join(f'{k} = ?' for k in about_it)} WHERE id = ?", [*about_it.values(), opened[m]["id"]])
                else:
                    about_it |= dict(asset_id=asset, measure=m, opened_at=iso(now))
                    con.execute(f"INSERT INTO signals ({', '.join(about_it)}) VALUES ({', '.join('?' * len(about_it))})", list(about_it.values()))
                    self.audit.add(con, ITSELF, "signal opened", name, measure=m, method=f.method)
            for m, s in opened.items():
                # Silence is over with the first reading. Anything else has to stay away for a while, or a signal would open and close all the time.
                if m not in by and series and (s["method"] == "silence" or now - datetime.fromisoformat(s["last_at"]).timestamp() > OVER_AFTER):
                    con.execute("UPDATE signals SET closed_at = ? WHERE id = ?", [iso(now), s["id"]])
                    self.audit.add(con, ITSELF, "signal closed", name, measure=m)

    # from a signal to an incident ------------------------------------------------------------------------------------------------------
    def investigate(self, signal_id: int, who: Person) -> int:
        """The readings around the signal, written as the files a Prometheus and an Alertmanager would hand over, then investigated like anything handed in."""
        with self.db.read() as con:
            s = con.execute("SELECT s.*, a.name FROM signals s JOIN assets a ON a.id = s.asset_id WHERE s.id = ?", [signal_id]).fetchone()
            if s is None:
                raise Refused(404, "no such signal")
            assets = {r["id"]: r["name"] for r in con.execute("SELECT id, name FROM assets")}
            links = [(r["asset_id"], r["uses_id"]) for r in con.execute("SELECT asset_id, uses_id FROM asset_links")]
        opened, near = datetime.fromisoformat(s["opened_at"]).timestamp(), {s["asset_id"]}
        while more := {b if a in near else a for a, b in links if (a in near) != (b in near)}:
            near |= more
        end = min(self.clock(), datetime.fromisoformat(s["last_at"]).timestamp() + 1800)
        series = {assets[i]: self.readings.since(i, opened - LOOK_BACK, end) for i in sorted(near)}
        if not any(points[0][0] < opened - 2400 for points in series.get(s["name"], {}).values()):
            raise Refused(409, "there have to be 40 minutes of readings from before the signal to compare with")
        folder = self.data / "handed_in" / secrets.token_hex(6)
        folder.mkdir(parents=True)
        (folder / "readings.prom").write_text(_as_prometheus(series), encoding="utf-8")
        (folder / "alert.json").write_text(json.dumps(dict(receiver="secant", status="firing", version="4", alerts=[dict(
            status="firing", labels=dict(alertname=f"Signal: {s['method']}", service=s["name"], severity=s["severity"].lower()), annotations=dict(summary=f"{s['name']}: {s['text']}"),
            startsAt=_whole(began(series[s["name"]].get(s["measure"], []), opened, s["value"], s["usual"])), endsAt="0001-01-01T00:00:00Z")]), indent=1), encoding="utf-8")
        if used := {a for a, _ in links} & near:
            (folder / "services.json").write_text(json.dumps(dict(services=[dict(name=assets[a], depends_on=[assets[b] for x, b in links if x == a]) for a in sorted(used)]), indent=1), encoding="utf-8")
        run = self.runner.check(project_for(self.db, self.audit, f"server-{s['name']}", folder, who.name), None, who)
        with self.db.write() as con:
            con.execute("UPDATE signals SET run_id = ? WHERE id = ?", [run, signal_id])
        return run


def began(points: list[tuple[float, float]], opened: float, level: float | None, middle: float | None) -> float:
    """When the change set in: a signal is only opened once it has lasted. Back from there as long as the readings are nearer to the new level than to the usual one."""
    start = opened - 2 * LATELY
    if level is None or middle is None or level == middle:
        return start
    for t, v in reversed([p for p in points if p[0] <= opened]):
        if abs(v - middle) < abs(v - level):
            return min(t, start) if opened - t < 2 * HOUR else start
    return start


def _whole(t: float) -> str:
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _as_prometheus(series: dict[str, dict[str, list[tuple[float, float]]]]) -> str:
    names = sorted({m for measures in series.values() for m in measures})
    out = [f"# TYPE {m.replace('-', '_')} gauge" for m in names]
    rows = [(k, node, m, v) for node, measures in series.items() for m, points in measures.items() for k, v in on_one_clock(points).items()]
    out += [f'{m.replace("-", "_")}{{service="{node}"}} {v:.6g} {k * ONE_CLOCK * 1000}' for k, node, m, v in sorted(rows)]
    return "\n".join(out) + "\n"
