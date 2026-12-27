"""Draws a new small system for every run, breaks one thing in it and records what is measured. No two runs share names, connections or wording.

What may be learned from and what is kept for the test is decided by the seed and the kind before anything is recorded:
  seeds below 1000        kinds of LEARN only, for learning and choosing
  seeds 1000 to 1999      every kind of KINDS; the first final test, opened on 26 December 2026, and learned from since then
  seeds 2000 to 2999      every kind and the four of NEW, for the second final test, opened on 26 December 2026
  seeds 3000 to 3999      the four of THIRD, the four of NEW, eight known kinds and healthy systems, for the third final test, opened on 27 December 2026
  seeds 4000 to 4999      the four of FOURTH, hanging requests, eight known kinds and healthy systems, for the fourth final test, opened on 27 December 2026
  seeds 5000 to 5999      the four of FIFTH, eight known kinds and healthy systems, for the fifth final test
  seeds 6000 to 6999      the four of SIXTH, the four of FOURTH, eight known kinds and healthy systems, for the sixth final test, opened on 27 December 2026
  seeds 7000 to 7999      the four of SEVENTH, the four of FOURTH, eight known kinds and healthy systems, for the seventh final test, opened on 27 December 2026
  seeds 8000 to 8999      the four of EIGHTH, the four of SEVENTH, eight known kinds and healthy systems, for the eighth final test, opened on 27 December 2026
  seeds 17000 to 17999    the cloud session's seventh test: the four of SEVENTH, the four of FOURTH, eight known kinds and healthy systems, opened on 27 December 2026
  seeds 18000 to 18999    the cloud session's eighth test: the four of CLOUD_EIGHTH, four kinds missed by earlier tests, eight known kinds and healthy systems, opened on 27 December 2026
  seeds 19000 to 19999    the cloud session's ninth test: the four of CLOUD_NINTH, the same four missed kinds, eight known kinds and healthy systems, opened on 27 December 2026
  (the cloud session recorded its three tests as seeds 7000 to 9139 before this machine's seventh and eighth tests took those numbers; they are kept here as 17000 to 19139)

python SECANT_RESEARCH/reconstructed_incidents/testbed/many.py --seeds 1-150 [--together 6]"""
from __future__ import annotations

import argparse
import csv
import json
import queue
import random
import shutil
import sqlite3
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection, HTTPException
from pathlib import Path

import psutil

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "systems"
sys.path.insert(0, str(HERE))

from run import ask, watch  # noqa: E402
from service import TOP  # noqa: E402

WARM, BEFORE, DURING = 3, 20, 16
WORDS = ("search basket ledger mailer pricing tax profile session ranking feed media shipping returns coupons audit notify geo inventory billing invoice reports tokens rates partner archive index stream loyalty identity tickets "
         "reviews wishlist fraud settlement customs warehouse courier planner calendar documents translate currency suggestions seats fares luggage checkin meters readings tariffs claims policies").split()
ERRORS = ("{other} answered {status}: {what}", "call to {other} failed with status {status}: {what}", "GET http://{other}:8080/ask returned {status} ({what})", "upstream error from {other}: {what}", "rpc error: code = {status} desc = {what}, target {other}")
LEAF, CALLER, ANY, STORE = "leaf", "caller", "any", "store"
KINDS = {
    "cpu_burn": (ANY, 9, lambda r: dict(pattern=r"(a+)+$", length=r.choice([18, 19]))),
    "memory_leak": (ANY, 9, lambda r: dict(leak=r.choice([300, 500, 800]))),
    "slow": (ANY, 7, lambda r: dict(slow=r.uniform(0.15, 0.6))),
    "refuses": (LEAF, 7, lambda r: dict(refuse=r.uniform(0.4, 0.9))),
    "bug": (ANY, 9, lambda r: dict(bug=r.uniform(0.3, 1), which=r.randrange(5))),
    "wrong_key": (CALLER, 5, lambda r: dict(key="rotated")),
    "stopped": (ANY, 6, lambda r: {}),
    "slow_wire": (ANY, 6, lambda r: dict(wire=r.uniform(0.1, 0.4), lost=r.uniform(0, 0.2))),
    "lock": (STORE, 6, lambda r: dict(lock=r.uniform(0.3, 0.7))),
    "dropped_column": (STORE, 2, lambda r: dict(run=["ALTER TABLE items RENAME COLUMN left_over TO remaining"])),
    "expired": (ANY, 5, lambda r: dict(expires_in=0)),
    "crashes": (ANY, 9, lambda r: dict(crash=r.uniform(0.05, 0.3))),
    "wrong_address": (CALLER, 6, lambda r: {}),
    "impatient": (CALLER, 6, lambda r: {}),
    "number_limit": (STORE, 9, lambda r: dict(run=[f"INSERT INTO orders (id, item) VALUES ({TOP}, 0)"])),
    "slots_held": (STORE, 9, lambda r: dict(hold=r.uniform(0.9, 1.4))),
    "bad_release": (ANY, 9, lambda r: dict(bug=r.uniform(0.4, 1), which=r.randrange(5))),
    "busy": (None, None, lambda r: {}),
    "nothing": (None, None, lambda r: {}),
}
NEW = {  # recorded from seed 2000 on, and learned from by nothing
    "disk_full": (STORE, 9, lambda r: dict(full=True)),
    "one_at_a_time": (ANY, 9, lambda r: dict(one_at_a_time=r.uniform(0.04, 0.12))),
    "storm": (CALLER, 9, lambda r: dict(repeat=r.randint(8, 20))),
    "wrong_reply": (LEAF, 9, lambda r: dict(empty=True)),
}
THIRD = {  # recorded from seed 3000 on for the third final test. Written down on 27 December 2026, before any of them was recorded; no step of Secant was changed after
    "hangs_some": (ANY, 9, lambda r: dict(hang=r.uniform(0.1, 0.3))),  # some requests hang past the callers' patience
    "big_reply": (LEAF, 9, lambda r: dict(pad=r.choice([1, 2, 4]) * 1_000_000)),  # every answer carries megabytes nobody needs
    "slow_writes": (STORE, 9, lambda r: dict(slow_writes=r.uniform(0.15, 0.5))),  # writing is slow, reading is not
    "flapping": (ANY, 9, lambda r: dict(flap=r.choice([1.5, 2.0, 3.0]))),  # down and up again, by turns
}
FOURTH = {  # recorded from seed 4000 on for the fourth final test, as SECANT_RESEARCH/fourth_test_plan.md wrote them down on 27 December 2026
    "gc_pauses": (ANY, 9, lambda r: dict(pause=r.uniform(0.3, 0.8), every=r.choice([2.0, 3.0]))),
    "creeping_delay": (ANY, 9, lambda r: dict(creep=r.uniform(0.01, 0.03))),
    "fan_out": (CALLER, 9, lambda r: dict(fan_out=2)),
    "connection_churn": (CALLER, 9, lambda r: dict(churn=True)),
}
FIFTH = {  # recorded from seed 5000 on for the fifth final test, as SECANT_RESEARCH/fifth_test_plan.md wrote them down on 27 December 2026
    "warm_up": (ANY, 9, lambda r: dict(warm=r.uniform(0.3, 0.8), warm_for=r.choice([8.0, 12.0]))),  # slow at first, then faster each second
    "slow_lookup": (CALLER, 9, lambda r: dict(lookup=r.uniform(0.1, 0.4))),  # waits before every call to a callee
    "bad_rows": (STORE, 9, lambda r: dict(bad_rows=r.uniform(0.3, 0.8))),  # some reads answered with no rows; the askers fail on them
    "thread_leak": (ANY, 9, lambda r: dict(threads=r.choice([1, 2]))),  # a thread left behind on every request
}
SIXTH = {  # recorded from seed 6000 on for the sixth final test, as SECANT_RESEARCH/sixth_test_plan.md wrote them down on 27 December 2026
    "cpu_steal": (ANY, 9, lambda r: dict(spin=r.uniform(0.02, 0.06))),  # the processor kept busy on every request
    "pool_shrink": (CALLER, 9, lambda r: dict(one_conn=True)),  # one call at a time to each callee
    "tail_spikes": (ANY, 9, lambda r: dict(spike=r.uniform(0.4, 0.9), spike_share=r.uniform(0.08, 0.15))),  # about one request in ten is very slow
    "log_spam": (ANY, 9, lambda r: dict(spam=r.randint(30, 80))),  # dozens of warning lines on every request
}
SEVENTH = {  # recorded from seed 7000 on for the seventh final test, as SECANT_RESEARCH/seventh_test_plan.md wrote them down on 27 December 2026
    "poison_item": (ANY, 9, lambda r: dict(poison=r.randrange(50))),  # one item in fifty always fails
    "memory_spike": (ANY, 9, lambda r: dict(spike_mb=r.randint(20, 50))),  # tens of megabytes taken and given back on every request
    "disk_slow": (STORE, 9, lambda r: dict(disk=r.uniform(0.05, 0.2))),  # every query waits on the disk
    "cache_stampede": (CALLER, 9, lambda r: dict(stampede=r.choice([3.0, 4.0]))),  # every few seconds, a second of asking twice
}
EIGHTH = {  # recorded from seed 8000 on for the eighth final test, as SECANT_RESEARCH/eighth_test_plan.md wrote them down on 27 December 2026
    "slow_replica": (ANY, 9, lambda r: dict(replica=r.uniform(0.1, 0.4), copies=r.choice([3, 4]))),  # one of several copies behind the same name is slow
    "growing_scan": (ANY, 9, lambda r: dict(scan=r.randint(2000, 6000))),  # a list that is never cleaned is walked on every request
    "deadlocks": (STORE, 9, lambda r: dict(deadlock=r.uniform(0.2, 0.5), held=r.uniform(0.2, 0.5))),  # some writes block each other, wait and fail
    "cut_answers": (ANY, 9, lambda r: dict(cut=r.uniform(0.15, 0.4))),  # some answers break off before the content
}
CLOUD_EIGHTH = {  # the cloud session's eighth test, as SECANT_RESEARCH/cloud_eighth_test_plan.md wrote them down on 27 December 2026
    "hot_key": (STORE, 9, lambda r: dict(hot=r.randrange(10), hold=r.uniform(0.2, 0.5))),  # one item in ten waits on a held row
    "bloated_request": (CALLER, 9, lambda r: dict(bloat=r.choice([1, 2, 4]) * 1_000_000)),  # megabytes of request built for every call
    "oom_restart": (ANY, 9, lambda r: dict(grow=r.choice([2, 3, 4]), limit=r.choice([60, 90]))),  # memory climbs until the service is killed, again and again
    "write_errors": (STORE, 9, lambda r: dict(write_errors=r.uniform(0.3, 0.7))),  # some writes fail, reads work
}
CLOUD_NINTH = {  # the cloud session's ninth test, as SECANT_RESEARCH/cloud_ninth_test_plan.md wrote them down on 27 December 2026
    "lock_convoy": (ANY, 9, lambda r: dict(convoy=r.uniform(0.3, 0.6), convoy_hold=r.uniform(0.02, 0.05))),  # requests queue on one shared lock
    "stale_config": (ANY, 9, lambda r: dict(reparse=r.choice([20000, 40000, 60000]))),  # a large settings file parsed again on every request
    "cert_errors": (ANY, 9, lambda r: dict(cert=r.uniform(0.2, 0.5))),  # some requests fail on an expired certificate
    "queue_overflow": (ANY, 9, lambda r: dict(queue=2)),  # requests turned away when more than two are in progress
}
MISSED_EARLIER = ("fan_out", "connection_churn", "bad_rows", "cache_stampede")  # studied after the fourth, fifth and seventh tests opened
SEEN_IN_TEST_3 = ("hangs_some",)
SEEN_IN_TEST_2 = ("disk_full", "one_at_a_time", "storm", "wrong_reply")  # studied after the second test opened: on the third they are not new to the design
KNOWN_IN_TEST_3 = ("slow", "refuses", "bug", "lock", "crashes", "stopped", "memory_leak", "wrong_key")
KEPT = ("expired", "crashes", "wrong_address", "impatient", "number_limit", "slots_held", "bad_release")
LEARN = tuple(k for k in KINDS if k not in KEPT)


def draw(rng: random.Random) -> dict:
    """A front, one to three layers behind it, and at the end stores and outside partners. Everybody calls into deeper layers only."""
    names = rng.sample(WORDS, rng.randint(7, 11))
    front, *rest = names
    ends = rest[-rng.randint(2, 3):]
    middle = rest[:-len(ends)]
    depth = {n: rng.randint(1, 3) for n in middle} | {n: 9 for n in ends} | {front: 0}
    calls: dict[str, list] = {n: [] for n in names}
    for n in [front, *middle]:
        deeper = [m for m in rest if depth[m] > depth[n]]
        for other in rng.sample(deeper, min(len(deeper), rng.randint(1, 3))):
            calls[n].append([other, rng.choice([1, 1, 0.6]), rng.choice([1, 1, 2, 3])])
    for n in rest:
        if not any(n == c[0] for found in calls.values() for c in found):
            calls[rng.choice([m for m in [front, *middle] if depth[m] < depth[n]])].append([n, 1, 1])
    roles = {n: "front" if n == front else "middle" if n in middle else "store" if n == ends[0] or rng.random() < 0.3 else "partner" for n in names}
    wording = rng.choice(ERRORS)
    says = {n: dict(error=wording if rng.random() < 0.6 else rng.choice(ERRORS), quotes=rng.random() < 0.7, passes_on=n == front or rng.random() < 0.75, everyday=rng.choice([0, 0, 0.02, 0.1])) for n in names}
    return dict(names=names, calls=calls, roles=roles, kinds=roles, says=says)


class Lab:
    def __init__(self, base: int, folder: Path, seed: int, about: dict):
        self.base, self.folder, self.seed, self.names, self.alive = base, folder, seed, about["names"], True
        self.stopped, self.restarts, self.after_start = set(), 0, {}
        (folder / "system.json").write_text(json.dumps(about), encoding="utf-8")
        for n in (n for n in self.names if about["roles"][n] == "store"):
            (folder / n).mkdir()
            con = sqlite3.connect(folder / n / "shop.db")
            con.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, price REAL, left_over INTEGER)")
            con.executemany("INSERT INTO items VALUES (?, ?, 1000)", [(i, i * 1.5) for i in range(200)])
            con.execute(f"CREATE TABLE orders (id INTEGER PRIMARY KEY CHECK (id <= {TOP}), item INTEGER)")
            con.commit()
            con.close()
        self.lines = {n: HTTPConnection("127.0.0.1", self.port(n), timeout=1.0) for n in self.names}
        self.doors: queue.LifoQueue = queue.LifoQueue()
        self.jobs = {n: self.start(n) for n in self.names}
        for n in self.names:
            while ask(self.port(n), "/_stats") is None:
                time.sleep(0.1)
        threading.Thread(target=self.watch, daemon=True).start()

    def port(self, name: str) -> int:
        return self.base + self.names.index(name)

    def start(self, name: str) -> psutil.Popen:
        return psutil.Popen([getattr(sys, "_base_executable", sys.executable), "-B", str(HERE / "node.py"), name, str(self.base), str(self.folder), str(self.seed)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def watch(self) -> None:
        """A supervisor starts an ended process again. What was wrong with it is still wrong afterwards."""
        while self.alive:
            for n, job in list(self.jobs.items()):
                if self.alive and job.poll() is not None and n not in self.stopped:
                    self.restarts += 1
                    self.jobs[n] = self.start(n)
                    if n in self.after_start:
                        for _ in range(60):
                            if ask(self.port(n), "/_fault", self.after_start[n]) is not None:
                                break
                            time.sleep(0.05)
            time.sleep(0.2)

    def close(self) -> None:
        self.alive = False
        for job in self.jobs.values():
            try:
                job.kill()
            except psutil.Error:
                pass


def send(lab: Lab, item: int, trace: str) -> None:
    try:
        line = lab.doors.get_nowait()
    except queue.Empty:
        line = HTTPConnection("127.0.0.1", lab.base, timeout=6)
    try:
        line.request("GET", f"/ask/{item}", headers={"X-Trace": trace})
        line.getresponse().read()
    except (OSError, HTTPException):
        line.close()
    lab.doors.put(line)


def crowd(lab: Lab, rate: list[float], until: float, rng: random.Random, pool: ThreadPoolExecutor) -> None:
    count = 0
    while time.time() < until:
        count += 1
        pool.submit(send, lab, rng.randrange(10_000), f"t{count}")
        time.sleep(rng.expovariate(rate[0]))


def sample(lab: Lab, name: str, seen: dict) -> tuple[dict, dict]:
    got = watch(lab.lines[name])
    if got is None:
        return {}, {}
    job = lab.jobs[name]
    try:
        cpu, mem = sum(job.cpu_times()[:2]), job.memory_info().rss
    except psutil.Error:
        return {}, got
    now, (last, before, pid) = time.time(), seen.get(name, (0, 0, None))
    seen[name] = (now, cpu, job.pid)
    row, times = {"mem": mem, "connection": got["busy"], "error": got["errors"], "workload": len(got["times"]), "pool": got["taken"]}, sorted(got["times"])
    if pid == job.pid:
        row["cpu"] = round((cpu - before) / (now - last), 5)
    if times:
        row["latency-50"], row["latency-90"] = round(statistics.median(times), 6), round(times[min(int(len(times) * 0.9), len(times) - 1)], 6)
    return row, got


def one(kind: str, seed: int, base: int) -> str:
    rng = random.Random(f"system {seed} {kind}")
    about, (where, klass, make) = draw(rng), (KINDS | NEW | THIRD | FOURTH | FIFTH | SIXTH | SEVENTH | EIGHTH | CLOUD_EIGHTH | CLOUD_NINTH)[kind]
    names, roles, calls = about["names"], about["roles"], about["calls"]
    stores = [n for n in names if roles[n] == "store"]
    callers = [n for n in names if any(c[0] in stores for c in calls[n])] if kind == "wrong_key" else [n for n in names[1:] if calls[n]] or [names[0]]
    fits = {LEAF: [n for n in names if roles[n] in ("store", "partner")], CALLER: callers or [names[0]], ANY: names[1:], STORE: stores, None: [None]}[where]
    node, fault = rng.choice(fits), make(rng)
    if kind in ("wrong_address", "impatient"):
        other = max(calls[node], key=lambda c: c[1])[0]
        fault = dict(wrong_address=other) if kind == "wrong_address" else dict(impatient=[other])
    folder, out = Path(tempfile.mkdtemp(prefix="testbed_")), OUT / f"s{seed:04d}_{kind}"
    lab = Lab(base, folder, seed, about)
    shown, rows, logs, spans, seen, on = json.loads(json.dumps(fault)), [], [], [], {}, None
    try:
        rate = [rng.uniform(10, 18)]
        usual, began = rate[0], time.time()
        at, stop = began + WARM + BEFORE, began + WARM + BEFORE + DURING
        with ThreadPoolExecutor(100) as people, ThreadPoolExecutor(len(names)) as eyes:
            sender = threading.Thread(target=crowd, args=(lab, rate, stop, rng, people), daemon=True)
            sender.start()
            time.sleep(WARM)
            list(eyes.map(lambda n: sample(lab, n, seen), names))
            tick = time.time() + 1
            while tick < stop:
                time.sleep(max(tick - time.time(), 0))
                now = time.time()
                if on is None and now >= at:
                    on, rate[0] = now, usual * (1.3 if kind == "busy" else 1)
                    if kind == "stopped":
                        lab.stopped.add(node)
                        lab.jobs[node].kill()
                    elif kind == "bad_release":
                        lab.after_start[node] = fault
                        lab.jobs[node].kill()
                    elif node:
                        if kind == "crashes":
                            lab.after_start[node] = fault
                        ask(lab.port(node), "/_fault", fault, 10)
                row = {"time": round(now, 3)}
                for name, (found, got) in zip(names, eyes.map(lambda n: sample(lab, n, seen), names)):
                    row |= {f"{name}_{k}": v for k, v in found.items()}
                    for text, n in got.get("events", {}).items():
                        level, _, rest = text.partition(" ")
                        logs.append(dict(time=round(now, 3), service=name, level=level if level in ("INFO", "WARN") else "ERROR", message=rest if level in ("INFO", "WARN") else text, count=n))
                    spans += [dict(trace=t, service=name, start=s, seconds=d, status=c) for t, s, d, c in got.get("spans", [])]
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
    columns = ["time"] + sorted({c for r in rows for c in r} - {"time"})
    with (out / "telemetry.csv").open("w", newline="", encoding="utf-8") as f:
        table = csv.DictWriter(f, columns)
        table.writeheader()
        table.writerows(rows)
    for file, found in (("logs.jsonl", logs), ("traces.jsonl", spans)):
        (out / file).write_text("".join(json.dumps(x) + "\n" for x in found), encoding="utf-8", newline="\n")
    truth = dict(run=out.name, kind=kind, seed=seed, part="cloud test 9" if seed >= 19000 else "cloud test 8" if seed >= 18000 else "cloud test 7" if seed >= 17000 else "test 8" if seed >= 8000 else "test 7" if seed >= 7000 else "test 6" if seed >= 6000 else "test 5" if seed >= 5000 else "test 4" if seed >= 4000 else "test 3" if seed >= 3000 else "test" if seed >= 2000 else "learn", node=node, role=roles.get(node), also=[], failure_class=klass, fault=shown, system={k: about[k] for k in ("names", "calls", "roles", "says")}, requests_per_second=round(usual, 2), fault_on=round(on, 3), fault_off=rows[-1]["time"] + 1,
                 surge=1.3 if kind == "busy" else 1, restarts=lab.restarts, samples=len(rows), measured=True, telemetry_provenance="measured on a drawn test system", evidence_level=5)
    (out / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8", newline="\n")
    return out.name


def main() -> None:
    ask_for = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask_for.add_argument("--seeds", required=True, help="first-last")
    ask_for.add_argument("--together", type=int, default=6)
    ask_for.add_argument("--one", nargs=3, help=argparse.SUPPRESS)
    a = ask_for.parse_args()
    if a.one:
        print(one(a.one[0], int(a.one[1]), int(a.one[2])), flush=True)
        return
    first, last = map(int, a.seeds.split("-"))
    jobs: queue.Queue = queue.Queue()
    for s in range(first, last + 1):
        kinds = (*CLOUD_NINTH, *MISSED_EARLIER, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy", "nothing") if s >= 19000 else (*CLOUD_EIGHTH, *MISSED_EARLIER, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy", "nothing") if s >= 18000 else (*SEVENTH, *FOURTH, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy", "nothing") if s >= 17000 else (*EIGHTH, *SEVENTH, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy", "nothing") if s >= 8000 else (*SEVENTH, *FOURTH, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy", "nothing") if s >= 7000 else (*SIXTH, *FOURTH, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy", "nothing") if s >= 6000 else (*FIFTH, *KNOWN_IN_TEST_3, "nothing", "nothing", "busy") if s >= 5000 else (*FOURTH, *SEEN_IN_TEST_3, *KNOWN_IN_TEST_3, "nothing", "nothing") if s >= 4000 else (*THIRD, *SEEN_IN_TEST_2, *KNOWN_IN_TEST_3, "nothing", "nothing") if s >= 3000 else (*KINDS, *NEW) if s >= 2000 else tuple(KINDS) if s >= 1000 else LEARN
        if not (OUT / f"s{s:04d}_{kinds[s % len(kinds)]}" / "truth.json").exists():
            jobs.put((kinds[s % len(kinds)], s))

    def lane(i: int) -> None:
        while True:
            try:
                kind, s = jobs.get_nowait()
            except queue.Empty:
                return
            done = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), "--seeds", a.seeds, "--one", kind, str(s), str(21000 + 20 * i)], capture_output=True, text=True, timeout=180)
            print(done.stdout.strip() or f"s{s} {kind} FAILED {done.stderr[-300:]}", flush=True)
    with ThreadPoolExecutor(a.together) as pool:
        list(pool.map(lane, range(a.together)))


if __name__ == "__main__":
    main()
