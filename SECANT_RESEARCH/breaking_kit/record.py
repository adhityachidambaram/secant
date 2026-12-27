"""Record the breaking kit's live scenarios on the testbed: real services, real requests, faults switched on and off on a timeline.

Each scenario says which services take part (by their place in a drawn system), what happens to them and when, and what a correct
investigation should conclude. The expected answer is written here, before Secant has seen any of the recordings.

python SECANT_RESEARCH/breaking_kit/record.py [--only name] [--together 4]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import shutil
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "reconstructed_incidents/testbed"))
import many  # noqa: E402
from many import Lab, ask, crowd, draw, sample  # noqa: E402

OUT = HERE / "recordings"
WARM = 3

GH = "GitHub availability report, November 2026 (blog.github.com, published 9 December 2026)"
AZ = "Azure Storage post-incident review YG6T-SK8, 13 to 14 December 2026 (azure.status.microsoft)"


def roles(about: dict) -> dict:
    """Named places in a drawn system: the store and a service that asks it, the front door, and bystanders."""
    names, calls, kind = about["names"], about["calls"], about["roles"]
    stores = [n for n in names if kind[n] == "store"]
    store = stores[0]
    askers = [n for n in names if any(c[0] == store for c in calls[n])]
    middle = [n for n in names[1:] if calls[n]]
    leaves = [n for n in names if kind[n] in ("store", "partner")]
    others = [n for n in names[1:] if n != store and n not in askers]
    return dict(front=names[0], store=store, asker=askers[0] if askers else names[0], askers=askers, middle=middle[0] if middle else names[1],
                middle2=middle[-1] if len(middle) > 1 else names[-1], partner=next((n for n in leaves if kind[n] == "partner"), leaves[-1]),
                bystander=others[0] if others else names[-1], leaf2=leaves[-1] if leaves[-1] != store else leaves[0])


# timeline entries: (seconds after the fault starts, place, action). An action is a fault to set (replacing any before),
# "clear", "stop" (killed and kept down), "kill" (killed, the supervisor starts it again) or ("surge", factor).
SCENARIOS = {
    # --- shapes of real incidents, rebuilt from public write-ups ---
    "gh_retry_storm": dict(source=GH + ", 9 November", gap="retry storm",
        story="Limits at one store set too low after a move: it turns away part of its requests with 429. Every service that asks it retries at once, with no pause, adding load.",
        timeline=[(0, "store", dict(refuse=0.45)), (0, "askers", dict(tries=6, pause=0.0))], expect=dict(name=["store"]),
        why="The store's refusals come first and are the cause; the askers' retries only add load. Naming an asker is wrong."),
    "gh_background_job_at_peak": dict(source=GH + ", 10 November", gap="cause outside the bundle",
        story="A background job, not traced, runs far too often and loads the repository store during peak traffic: the store is slow, everything above it is slow.",
        timeline=[(0, "store", dict(slow=0.25, spin=0.004)), (0, "_", ("surge", 1.4))], expect=dict(name=["store"]),
        why="The store's own work is what slowed; the job that loads it is outside the bundle, so the store is the deepest visible cause."),
    "gh_regional_db_timeouts": dict(source=GH + ", 11 November", gap="dependency outage",
        story="The store's region fails: most of its requests hang until the caller's timeout.",
        timeline=[(0, "store", dict(hang=0.7))], expect=dict(name=["store"]), why="Every failure starts at calls into the store."),
    "gh_crash_loop_at_start": dict(source=GH + ", 25 November 00:08", gap="cause outside the bundle",
        story="A setting changed at an outside provider makes one service crash right after every start: a crash loop.",
        timeline=[(0, "middle", "crash_loop")], expect=dict(name=["middle"]),
        why="The service that keeps dying is the place to act; the provider's setting is outside the bundle."),
    "gh_write_pause_proxy_pool": dict(source=GH + ", 25 November 15:55", gap="cause ended before its symptoms",
        story="The store pauses writes for a few seconds; connections pile up; the service in front of it holds requests in line and stays overloaded after the store is fine again.",
        timeline=[(0, "store", dict(slow_writes=1.5, hold=0.6)), (2, "asker", dict(one_conn=True, spin=0.003)), (7, "store", "clear")],
        expect=dict(name=["store", "asker"]),
        why="The store's write pause started it and the asker's held pool kept it going after the store recovered: either is a right first place to look."),
    "az_scan_then_offline": dict(source=AZ, gap="cause ended before its symptoms",
        story="A short outside scan leaves the store's host agent unstable; a few seconds later the store goes offline and is kept offline by a safety rule; every service that needs it fails.",
        timeline=[(0, "store", dict(spin=0.01)), (5, "store", "stop")], expect=dict(name=["store"]),
        why="The store stops answering and stays down; the scan that started it is outside the bundle."),
    # --- invented ---
    "two_faults_at_once": dict(source="invented", gap="several faults at once",
        story="Two unrelated faults start together: one service slows down, a partner refuses part of its requests.",
        timeline=[(0, "middle", dict(slow=0.4)), (0, "partner", dict(refuse=0.6))], expect=dict(name=["middle", "partner"], both=True),
        why="Both are real causes; naming either is right, and the answer should mention the second."),
    "second_fault_later": dict(source="invented", gap="several faults at once",
        story="One fault starts; ten seconds later an unrelated second one starts somewhere else.",
        timeline=[(0, "store", dict(lock=0.6)), (10, "middle2", dict(bug=0.6, which=1))], expect=dict(name=["store", "middle2"], both=True),
        why="Both are real causes."),
    "slow_creep": dict(source="invented", gap="slow creep", during=60,
        story="A service gets a little slower every second for a minute: no step, no error.",
        timeline=[(0, "middle", dict(creep=0.004))], expect=dict(name=["middle"]), why="Its own work grows steadily; nothing else changes on its own."),
    "rare_failures": dict(source="invented", gap="gray failure",
        story="One request in thirty fails at one service; nothing else changes.",
        timeline=[(0, "middle2", dict(bug=0.033, which=2))], expect=dict(name=["middle2"]), why="Every failure starts there, even though there are few."),
    "noisy_bystander": dict(source="invented", gap="healthy but odd",
        story="A healthy service has always failed a fifth of its requests to a partner; then a real fault starts at the store.",
        timeline=[(-999, "partner", dict(refuse=0.2)), (0, "store", dict(lock=0.6))], expect=dict(name=["store"]),
        why="The partner's errors were the same before; only the store changed."),
    "traffic_surge_only": dict(source="invented", gap="healthy but odd",
        story="Twice the usual traffic and nothing broken: everything is a little busier.",
        timeline=[(0, "_", ("surge", 2.0))], expect=dict(cant_tell=True), why="No service is at fault; naming one is wrong."),
    "healthy_restart": dict(source="invented", gap="healthy but odd",
        story="A healthy service is restarted once (a deploy) and is back within a second.",
        timeline=[(0, "middle", "kill")], expect=dict(cant_tell=True, also_ok=["middle"]),
        why="There is no lasting fault; naming the restarted service without certainty is acceptable, naming another is wrong."),
    "fault_before_the_data": dict(source="invented", gap="missing baseline",
        story="The fault was already there when the data begins: no healthy minute to compare with.",
        timeline=[(-999, "middle", dict(bug=0.5, which=3))], expect=dict(name=["middle"]),
        why="Failures start at that service in every request, before and after the alert."),
    "flapping_partner": dict(source="invented", gap="intermittent",
        story="A partner fails for three seconds, works for three seconds, again and again.",
        timeline=[(0, "partner", dict(flap=3.0))], expect=dict(name=["partner"]), why="Every failure starts there."),
    "retry_storm_from_front": dict(source="invented", gap="retry storm",
        story="A partner refuses a third of its requests; the service that asks it retries ten times with no pause.",
        timeline=[(0, "partner", dict(refuse=0.35)), (0, "askers_of_partner", dict(tries=10, pause=0.0))], expect=dict(name=["partner"]),
        why="The refusals start at the partner; the retries make the asker busy but are not the cause."),
}


def places(about: dict, key: str) -> list[str]:
    r = roles(about)
    if key == "askers":
        return r["askers"]
    if key == "askers_of_partner":
        return [n for n in about["names"] if any(c[0] == r["partner"] for c in about["calls"][n])]
    return [r[key]] if key in r else []


def record(name: str, seed: int, base: int) -> str:
    s = SCENARIOS[name]
    rng = random.Random(f"kit {seed} {name}")
    about = draw(rng)
    before, during = s.get("before", 25), s.get("during", 30)
    folder, out = Path(tempfile.mkdtemp(prefix="kit_")), OUT / f"k{seed}_{name}"
    lab = Lab(base, folder, seed, about)
    rows, logs, spans, seen, on, done = [], [], [], {}, None, set()
    events = sorted(enumerate(s["timeline"]), key=lambda e: e[1][0])
    try:
        rate = [rng.uniform(10, 18)]
        usual, began = rate[0], time.time()
        at, stop = began + WARM + before, began + WARM + before + during

        def act(when, key, what):
            for n in places(about, key) if key != "_" else [None]:
                if isinstance(what, tuple) and what[0] == "surge":
                    rate[0] = usual * what[1]
                elif what == "clear":
                    lab.after_start.pop(n, None)
                    ask(lab.port(n), "/_fault", {}, 10)
                elif what == "stop":
                    lab.stopped.add(n)
                    lab.jobs[n].kill()
                elif what == "kill":
                    lab.jobs[n].kill()
                elif what == "crash_loop":
                    lab.after_start[n] = dict(crash=0.5)
                    ask(lab.port(n), "/_fault", dict(crash=0.5), 10)
                else:
                    ask(lab.port(n), "/_fault", dict(what), 10)
        for i, (when, key, what) in events:  # faults that were there before the data begins
            if when < 0:
                act(when, key, what)
                done.add(i)
        with ThreadPoolExecutor(100) as people, ThreadPoolExecutor(len(about["names"])) as eyes:
            sender = threading.Thread(target=crowd, args=(lab, rate, stop, rng, people), daemon=True)
            sender.start()
            time.sleep(WARM)
            list(eyes.map(lambda n: sample(lab, n, seen), about["names"]))
            tick = time.time() + 1
            while tick < stop:
                time.sleep(max(tick - time.time(), 0))
                now = time.time()
                if now >= at:
                    on = on or now
                    for i, (when, key, what) in events:
                        if i not in done and now >= on + when:
                            act(when, key, what)
                            done.add(i)
                row = {"time": round(now, 3)}
                for n, (found, got) in zip(about["names"], eyes.map(lambda n: sample(lab, n, seen), about["names"])):
                    row |= {f"{n}_{k}": v for k, v in found.items()}
                    for text, count in got.get("events", {}).items():
                        level, _, rest = text.partition(" ")
                        logs.append(dict(time=round(now, 3), service=n, level=level if level in ("INFO", "WARN") else "ERROR", message=rest if level in ("INFO", "WARN") else text, count=count))
                    spans += [dict(trace=t, service=n, start=st, seconds=d, status=c) for t, st, d, c in got.get("spans", [])]
                rows.append(row)
                tick += 1
            sender.join()
            people.shutdown(wait=False, cancel_futures=True)
    finally:
        lab.close()
        time.sleep(0.3)
        shutil.rmtree(folder, ignore_errors=True)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    columns = ["time"] + sorted({c for row in rows for c in row} - {"time"})
    with (out / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        table = csv.DictWriter(f, columns)
        table.writeheader()
        table.writerows(rows)
    for file, found in (("logs.jsonl", logs), ("traces.jsonl", spans)):
        (out / file).write_text("".join(json.dumps(x) + "\n" for x in found), encoding="utf-8", newline="\n")
    expect = dict(s["expect"])
    expect["services"] = sorted({n for k in s["expect"].get("name", []) for n in places(about, k)})
    expect["also_ok_services"] = sorted({n for k in s["expect"].get("also_ok", []) for n in places(about, k)})
    truth = dict(run=out.name, scenario=name, seed=seed, source=s["source"], gap=s["gap"], story=s["story"], timeline=[[w, k, w2 if not isinstance(w2, tuple) else list(w2)] for w, k, w2 in s["timeline"]],
                 places={k: places(about, k) for k in sorted({e[1] for e in s["timeline"]}) if k != "_"}, expect=expect, why=s["why"],
                 system={k: about[k] for k in ("names", "calls", "roles", "says")}, requests_per_second=round(usual, 2), fault_on=round(on, 3), fault_off=rows[-1]["time"] + 1,
                 restarts=lab.restarts, samples=len(rows), node=None, also=[], kind=name)
    (out / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8", newline="\n")
    return out.name


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--only")
    a.add_argument("--seeds", default="30001-30002")
    a.add_argument("--together", type=int, default=4)
    a.add_argument("--out", default="recordings")
    x = a.parse_args()
    global OUT
    OUT = HERE / x.out
    first, last = map(int, x.seeds.split("-"))
    jobs = [(n, s) for n in SCENARIOS if not x.only or n == x.only for s in range(first, last + 1)]
    bases = __import__("queue").Queue()
    for i in range(x.together):
        bases.put(42000 + 40 * i)

    def run(job):
        base = bases.get()
        try:
            return record(job[0], job[1], base)
        finally:
            bases.put(base)
    with ThreadPoolExecutor(x.together) as pool:
        for got in pool.map(run, jobs):
            print(got, flush=True)

if __name__ == "__main__":
    main()
