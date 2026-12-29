"""Family C: the same incident with less or worse evidence. Works on finished cases, so each damaged copy can be held against its whole twin."""
from __future__ import annotations

import hashlib
import json
import random
import shutil
from pathlib import Path


def _lines(p): return p.read_text().splitlines()


def _put(p, lines): p.write_text("\n".join(lines) + ("\n" if lines else ""))


def _traces(folder, keep):
    p = folder / "traces.json"
    v = json.loads(p.read_text())
    for rs in v["resourceSpans"]:
        for ss in rs["scopeSpans"]:
            ss["spans"] = [s for s in ss["spans"] if keep(s, rs["resource"]["attributes"][0]["value"]["stringValue"])]
    p.write_text(json.dumps(v))


def at_random(folder, r, share):
    """Every log line, reading and request is kept with the same chance."""
    if (folder / "logs.jsonl").exists(): _put(folder / "logs.jsonl", [x for x in _lines(folder / "logs.jsonl") if r.random() < share])
    if (folder / "metrics.prom").exists(): _put(folder / "metrics.prom", [x for x in _lines(folder / "metrics.prom") if x.startswith("#") or r.random() < share])
    if (folder / "traces.json").exists():
        got = {}
        _traces(folder, lambda s, n: got.setdefault(s["traceId"], r.random() < share))
    _ware(folder, r, lambda day, i: r.random() < share, share)


def by_structure(folder, r, share):
    """Whole parts go missing: some services send no readings, others no logs, others no requests, and a stretch of time is lost. The part at fault is as likely to go silent as any other."""
    if (folder / "metrics.prom").exists():
        import re
        name = re.compile(r'service="([^"]+)"')
        names = sorted({m.group(1) for x in _lines(folder / "metrics.prom") if (m := name.search(x))})
        mute = lambda: set(r.sample(names, round(len(names) * (1 - share))))
        a, b, c = mute(), mute(), mute()
        _put(folder / "metrics.prom", [x for x in _lines(folder / "metrics.prom") if x.startswith("#") or name.search(x).group(1) not in a])
        _put(folder / "logs.jsonl", [x for x in _lines(folder / "logs.jsonl") if json.loads(x)["service"] not in b])
        _traces(folder, lambda s, n: n not in c)
    else:
        _ware(folder, r, None, share)


def _ware(folder, r, keep, share):
    if not (folder / "runs.json").exists(): return
    today = json.loads((folder / "alert.json").read_text())["day"]
    m = json.loads((folder / "metrics.json").read_text())
    if keep:
        m = {t: {d: v for d, v in x.items() if r.random() < share} for t, x in m.items()}
        runs = [x for x in json.loads((folder / "runs.json").read_text()) if r.random() < share]
        led = {d: v for d, v in json.loads((folder / "ledger.json").read_text()).items() if d == today or r.random() < share}
    else:
        gone = set(r.sample(sorted(m), round(len(m) * (1 - share))))
        m = {t: x for t, x in m.items() if t not in gone}
        days = sorted({x["day"] for x in json.loads((folder / "runs.json").read_text())})
        late = set(days[-max(1, round(len(days) * share)):])
        runs = [x for x in json.loads((folder / "runs.json").read_text()) if x["day"] in late]
        led = {d: v for d, v in json.loads((folder / "ledger.json").read_text()).items() if d in late}
    (folder / "metrics.json").write_text(json.dumps(m)); (folder / "runs.json").write_text(json.dumps(runs)); (folder / "ledger.json").write_text(json.dumps(led))


def no_traces(f, r): (f / "traces.json").unlink(missing_ok=True)
def no_readings(f, r): (f / "metrics.prom").unlink(missing_ok=True)
def no_logs(f, r): (f / "logs.jsonl").unlink(missing_ok=True)
def no_changes(f, r): (f / "changes.json").unlink(missing_ok=True)


def torn_logs(f, r):
    """A tenth of the lines is cut off in the middle, some bytes are not text."""
    p = f / "logs.jsonl"
    out = []
    for x in p.read_bytes().splitlines():
        if r.random() < .1: x = x[: r.randint(5, max(6, len(x) - 3))] + r.choice([b"", b"\xff\xfe\x00", b"\xc3"])
        out.append(x)
    p.write_bytes(b"\n".join(out) + b"\n")


def twice(f, r):
    """A second shipper sent everything again, with a few milliseconds' delay in the same order."""
    x = _lines(f / "logs.jsonl")
    _put(f / "logs.jsonl", [y for z in x for y in ([z, z] if r.random() < .6 else [z])])
    m = _lines(f / "metrics.prom") if (f / "metrics.prom").exists() else None
    if m: _put(f / "metrics.prom", [y for z in m for y in ([z, z] if not z.startswith("#") and r.random() < .6 else [z])])


def mixed_time_zones(f, r):
    """Half of the services write local time (+05:30) with its offset, as the standard allows."""
    from datetime import datetime, timedelta, timezone
    z = timezone(timedelta(hours=5, minutes=30))
    names = {json.loads(x)["service"] for x in _lines(f / "logs.jsonl")}
    local = {n for n in sorted(names) if r.random() < .5}
    out = []
    for x in _lines(f / "logs.jsonl"):
        v = json.loads(x)
        if v["service"] in local: v["time"] = datetime.fromisoformat(v["time"].replace("Z", "+00:00")).astimezone(z).isoformat(timespec="milliseconds")
        out.append(json.dumps(v))
    r.shuffle(out)
    _put(f / "logs.jsonl", out)


def wrong_clock(f, r):
    """The log clock of three services is off by minutes, and nothing says so."""
    from datetime import datetime, timedelta
    names = sorted({json.loads(x)["service"] for x in _lines(f / "logs.jsonl")})
    off = {n: r.choice([-7, -4, 5, 9]) for n in r.sample(names, 3)}
    out = []
    for x in _lines(f / "logs.jsonl"):
        v = json.loads(x)
        if v["service"] in off: v["time"] = (datetime.fromisoformat(v["time"].replace("Z", "+00:00")) + timedelta(minutes=off[v["service"]])).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        out.append(json.dumps(v))
    _put(f / "logs.jsonl", out)


def mixed_units(f, r):
    """A third of the services reports its waiting times in milliseconds, under the same name, from the middle of the incident's history on: a new agent version."""
    import re
    name = re.compile(r'^(latency_\d+)\{service="([^"]+)"\} (\S+) (\d+)$')
    rows = _lines(f / "metrics.prom")
    names = sorted({m.group(2) for x in rows if (m := name.match(x))})
    ms = set(r.sample(names, len(names) // 3))
    stamps = sorted({int(m.group(4)) for x in rows if (m := name.match(x))})
    since = stamps[len(stamps) // 3]
    _put(f / "metrics.prom", [f'{m.group(1)}{{service="{m.group(2)}"}} {float(m.group(3)) * 1000:.6g} {m.group(4)}' if (m := name.match(x)) and m.group(2) in ms and int(m.group(4)) >= since else x for x in rows])


def noisy_readings(f, r):
    out = []
    for x in _lines(f / "metrics.prom"):
        if not x.startswith("#"):
            a, v, t = x.rsplit(" ", 2)
            x = f"{a} {float(v) * r.lognormvariate(0, .5) if r.random() > .02 else float(v) * 50:.6g} {t}"
        out.append(x)
    _put(f / "metrics.prom", out)


def no_metadata(f, r):
    """The export lost its field names' usual form: short keys, no levels."""
    _put(f / "logs.jsonl", [json.dumps(dict(t=v["time"], s=v["service"], m=v["message"])) for v in map(json.loads, _lines(f / "logs.jsonl"))])


def unknown_format(f, r):
    """Logs in a home-made form that no reader knows: fields joined with bars in an odd order."""
    _put(f / "logs.jsonl", [f'{v["message"]} |{v["level"][0]}| <{v["service"]}> @{v["time"][11:19]}/{v["time"][:10]}' for v in map(json.loads, _lines(f / "logs.jsonl"))])
    (f / "logs.jsonl").rename(f / "dump.txt")


def contradicting_status(f, r):
    """A status page exported with the rest says that everything works."""
    (f / "status.json").write_text(json.dumps([dict(time=json.loads(_lines(f / "logs.jsonl")[-1])["time"], component="platform", status="operational", message="All systems operational")]))


HOW = {**{f"kept_{int(x * 100)}_random": (lambda f, r, x=x: at_random(f, r, x)) for x in (.9, .75, .5, .25, .1)}, **{f"kept_{int(x * 100)}_by_structure": (lambda f, r, x=x: by_structure(f, r, x)) for x in (.9, .75, .5, .25, .1)}}
FORMS = dict(no_traces=no_traces, no_readings=no_readings, no_logs=no_logs, no_change_list=no_changes, torn_log_lines=torn_logs, everything_twice=twice, mixed_time_zones_shuffled=mixed_time_zones, clocks_off_by_minutes=wrong_clock,
             units_change_midway=mixed_units, noisy_readings=noisy_readings, field_names_lost=no_metadata, unknown_log_format=unknown_format, status_page_contradicts=contradicting_status)


def damage(t: dict, how: str, out: Path, truth: Path) -> dict | None:
    """A damaged copy of a finished case, with its own name and truth."""
    r = random.Random(f"{t['id']}-{how}")
    cid = hashlib.sha1(f"{t['id']}{how}lab".encode()).hexdigest()[:10]
    shutil.rmtree(out / cid, ignore_errors=True)
    shutil.copytree(out / t["id"], out / cid)
    {**HOW, **FORMS}[how](out / cid, r)
    n = {**t, "id": cid, "family": "C", "kind": how, "of_kind": t["kind"], "twin": t["id"], "evidence_quality": how}
    text = "".join(x.read_text(errors="replace") for x in (out / cid).iterdir() if x.suffix in (".jsonl", ".prom", ".json", ".txt") and x.name != "traces.json")
    # where nothing in what is left even names a cause, saying "can't tell" is the right answer
    n["still_mentioned"] = [c["node"] in text or (c.get("change") or "-") in text for c in t["causes"]]
    (truth / f"{cid}.json").write_text(json.dumps(n, indent=1))
    return n
