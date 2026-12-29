"""Records round 2's own outages: practice (seeds 60001 on) and the final test (seeds 70001 to 70240), which is opened once, when the candidate is frozen.

New against final_live.py: a service that comes back too small or keeps being killed, stores that only their callers see, a registry that is asked when a call
gets no answer, a service held back by its share of the processor (really stopped for most of every tenth of a second), and six faults nothing before holds.
python live2.py --seeds 70001-70240 --out <folder> [--together 6]"""
from __future__ import annotations

import argparse
import csv
import json
import os
import queue
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in (HERE.parent / "reconstructed_incidents/testbed", HERE.parent / "repo/SECANT_RESEARCH/reconstructed_incidents/testbed") if p.exists())))
import many  # noqa: E402
import psutil  # noqa: E402
from many import ERRORS, KINDS, Lab, ask, crowd, sample  # noqa: E402

FIRST = "acct cart quote ledgerd relay vault beacon harbor kiosk matcher rostering dispatch intake lookup render thumb gate scoring digest sync voucher wallet passes parcels tracker hub nurse triage lab dose menu table chef rider fleet".split()
SECOND = ["", "", "-svc", "-api", "-worker", "service", "-core", "-v2"]
NEW = ("log_flood", "half_replicas", "shrinking_pool", "too_large", "resolver_gone", "swapping")
AIMED = ("too_small", "crash_loop", "hidden_store", "held_back")
KNOWN = ("slow", "refuses", "bug", "lock", "crashes", "stopped", "memory_leak", "wrong_key")
PLAN = (*NEW, *NEW, *AIMED, *AIMED, "refuses", "bug", "stopped", "two", "nothing", "nothing", "nothing", "busy", "busy", "busy")  # 30 seeds a round
PRACTICE = (*AIMED, *AIMED, "nothing", "busy", "nothing", "busy")  # 12 seeds a round
WARM, BEFORE, DURING = 3, 24, 22


class Big(Lab):
    def start(self, name: str):
        return psutil.Popen([sys.executable, "-B", str(HERE / "live2_node.py"), name, str(self.base), str(self.folder), str(self.seed)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def draw(rng: random.Random) -> dict:
    """Ten to eighteen services, up to five layers; each has a tail to its name or not."""
    n, tail = rng.randint(10, 18), rng.choice(SECOND)
    names = [w + (tail if rng.random() < 0.8 else "") for w in rng.sample(FIRST, n)]
    front, *rest = names
    ends = rest[-rng.randint(3, 5):]
    middle = rest[:-len(ends)]
    layers = rng.randint(2, 4)
    depth = {m: rng.randint(1, layers) for m in middle} | {m: 9 for m in ends} | {front: 0}
    calls = {m: [] for m in names}
    for m in [front, *middle]:
        deeper = [o for o in rest if depth[o] > depth[m]]
        near = sorted(deeper, key=lambda o: (depth[o], rng.random()))[:max(3, len(deeper) // 2)]
        for other in rng.sample(near, min(len(near), rng.choice([1, 1, 2, 2, 3]))):
            calls[m].append([other, rng.choice([1, 1, 0.7, 0.5]), rng.choice([1, 1, 2, 3])])
    for m in rest:
        if not any(m == c[0] for found in calls.values() for c in found):
            calls[rng.choice([o for o in [front, *middle] if depth[o] < depth[m]])].append([m, rng.choice([1, 0.7]), 1])
    roles = {m: "front" if m == front else "middle" if m in middle else "store" if m == ends[0] or rng.random() < 0.4 else "partner" for m in names}
    wording = rng.choice(ERRORS)
    says = {m: dict(error=wording if rng.random() < 0.5 else rng.choice(ERRORS), quotes=rng.random() < 0.6, passes_on=m == front or rng.random() < 0.7, everyday=rng.choice([0, 0, 0.02, 0.1])) for m in names}
    registry = ""
    if rng.random() < 0.45:  # asked only when something gives no answer
        registry = rng.choice([w for w in ("registry", "directory", "locator", "nameserver", "discovery") if w not in names]) + (tail if rng.random() < 0.8 else "")
        names, calls[registry], roles[registry], says[registry] = [*names, registry], [], "partner", dict(error=wording, quotes=False, passes_on=False, everyday=0)
    stores = [m for m in ends if roles[m] == "store"]
    return dict(names=names, calls=calls, roles=roles, kinds=roles, says=says, registry=registry, hidden=stores if rng.random() < 0.4 else [], throttle=rng.random() < 0.6)


def hold_back(lab, name: str, share: float, until: float) -> None:
    """Its processor time is used up for most of every tenth of a second, as under a container's limit."""
    while time.time() < until and lab.alive:
        pid = lab.jobs[name].pid
        try:
            os.kill(pid, signal.SIGSTOP)
            time.sleep(0.1 * share)
            os.kill(pid, signal.SIGCONT)
        except OSError:
            pass
        time.sleep(0.1 * (1 - share))


def visits(about: dict) -> dict[str, float]:
    """How many requests reach each service for one at the front."""
    found = {n: 0.0 for n in about["names"]}

    def go(n, w, deep=0):
        found[n] += w
        for other, share, _ in about["calls"][n]:
            go(other, w * share, deep + 1)
    go(about["names"][0], 1.0)
    return found


def fault_of(kind: str, about: dict, rng: random.Random, rate: float, not_near: str | None = None) -> tuple[str, dict]:
    names, roles, calls, seen = about["names"], about["roles"], about["calls"], visits(about)
    fine = [n for n in names[1:] if seen[n] >= 0.25 and n not in (not_near, about["registry"])]
    if not_near:  # a second fault has to sit where the first is neither asked nor asking
        linked = {c[0] for c in calls[not_near]} | {n for n in names if any(c[0] == not_near for c in calls[n])}
        fine = [n for n in fine if n not in linked] or fine
    callers = [n for n in fine if calls[n]] or [n for n in names[1:] if calls[n]] or [names[0]]
    if kind in NEW or kind in AIMED:
        node = rng.choice({"resolver_gone": callers, "hidden_store": [n for n in fine if roles[n] == "store"] or [n for n in names if roles[n] == "store"]}.get(kind, fine))
        return node, {"log_flood": lambda: dict(flood=rng.choice([150, 400]), flood_wait=rng.uniform(0.2, 0.7)), "half_replicas": lambda: dict(shed=rng.uniform(0.35, 0.6)),
                      "shrinking_pool": lambda: dict(keeps_one_in=max(2, int(rate * seen[node] * rng.uniform(0.4, 1.2)))), "too_large": lambda: dict(too_large=rng.choice([4000, 5500, 7000])),
                      "resolver_gone": lambda: dict(no_names=True), "swapping": lambda: dict(swap=rng.uniform(40, 120), ballast_mb=rng.choice([60, 120])),
                      "too_small": lambda: dict(shed=rng.uniform(0.85, 0.99), slow=rng.choice([0, 0, 0.1])), "crash_loop": lambda: dict(dies_after=rng.uniform(0.4, 1.6), shed=rng.uniform(0.3, 0.9)),
                      "hidden_store": lambda: rng.choice([dict(slow=rng.uniform(0.2, 0.9)), dict(held=rng.uniform(0.75, 0.95)), dict(lock=rng.uniform(0.3, 0.7)), dict(hold=rng.uniform(0.8, 1.4))]),
                      "held_back": lambda: dict(held=rng.uniform(0.7, 0.96))}[kind]()
    where, _, make = KINDS[kind]
    stores = [n for n in names if roles[n] == "store" and n != not_near]
    fits = {"leaf": [n for n in fine if roles[n] in ("store", "partner")], "caller": callers, "any": fine, "store": [n for n in stores if n in fine] or stores}[where]
    if kind == "wrong_key":
        fits = [n for n in callers if any(c[0] in stores for c in calls[n])] or [n for n in names if any(c[0] in stores for c in calls[n])]
    return rng.choice(fits or fine), make(rng)


def one(seed: int, base: int, out_dir: Path) -> str:
    plan = PLAN if seed > 70000 else PRACTICE
    kind = plan[(seed - 1) % len(plan)]
    rng = random.Random(f"round two {seed} {kind}")
    about, usual = draw(rng), rng.uniform(9, 15)
    if kind == "hidden_store":
        about["hidden"] = [n for n in about["names"] if about["roles"][n] == "store"]
    if kind == "two":
        kinds = rng.sample([*KNOWN, *NEW, "too_small"], 2)
        first = fault_of(kinds[0], about, rng, usual)
        faults = [(kinds[0], *first), (kinds[1], *fault_of(kinds[1], about, rng, usual, first[0]))]
    elif kind in ("nothing", "busy"):
        faults = []
    else:
        faults = [(kind, *fault_of(kind, about, rng, usual))]
    folder, out = Path(tempfile.mkdtemp(prefix="final_")), out_dir / f"t{seed}_{kind}"
    shown = json.loads(json.dumps(faults))
    lab, held = Big(base, folder, seed, about), {}
    names, rows, logs, spans, seen, on = about["names"], [], [], [], {}, None
    try:
        rate, began = [usual], time.time()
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
                    on, rate[0] = now, usual * (rng.uniform(1.3, 1.6) if kind == "busy" else 1)
                    for k, n, f in faults:
                        if k == "stopped":
                            lab.stopped.add(n)
                            lab.jobs[n].kill()
                        elif "held" in f:
                            held[n] = f["held"]
                            threading.Thread(target=hold_back, args=(lab, n, f["held"], stop + 1), daemon=True).start()
                        elif k in ("too_small", "crash_loop"):  # it starts again, and comes back like this every time
                            lab.after_start[n] = f
                            lab.jobs[n].kill()
                        else:
                            if k == "crashes":
                                lab.after_start[n] = f
                            ask(lab.port(n), "/_fault", dict(f), 10)
                row = {"time": round(now, 3)}
                for name, (found, got) in zip(names, eyes.map(lambda n: sample(lab, n, seen), names)):
                    if about["throttle"]:
                        found = found | {"throttled": round(100 * held.get(name, 0) * rng.uniform(0.9, 1.0), 2) if name in held else round(max(0.0, rng.gauss(0, 0.8)), 2) if rng.random() < 0.15 else 0}
                    if name in about["hidden"]:  # nobody measures its requests: its container is all there is
                        found, got = {k: v for k, v in found.items() if k in ("cpu", "mem", "throttled")}, {}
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
    places = [n for _, n, _ in faults]
    truth = dict(run=out.name, kind=kind, seed=seed, node=places[0] if places else None, also=places[1:], faults=shown, system={k: about[k] for k in ("names", "calls", "roles", "says", "registry", "hidden")},
                 requests_per_second=round(usual, 2), fault_on=round(on, 3), fault_off=rows[-1]["time"] + 1, restarts=lab.restarts, samples=len(rows))
    (out / "truth.json").write_text(json.dumps(truth, indent=1), encoding="utf-8", newline="\n")
    return out.name


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--seeds", required=True)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--together", type=int, default=4)
    a.add_argument("--one", nargs=2, type=int, help=argparse.SUPPRESS)
    x = a.parse_args()
    if x.one:
        print(one(x.one[0], x.one[1], x.out), flush=True)
        return
    first, last = map(int, x.seeds.split("-"))
    jobs: queue.Queue = queue.Queue()
    for s in range(first, last + 1):
        if not any(x.out.glob(f"t{s}_*/truth.json")):
            jobs.put(s)

    def lane(i: int) -> None:
        while True:
            try:
                s = jobs.get_nowait()
            except queue.Empty:
                return
            try:
                done = subprocess.run([sys.executable, "-B", __file__, "--seeds", x.seeds, "--out", str(x.out), "--one", str(s), str(21000 + 40 * i)], capture_output=True, text=True, timeout=180)
                print(done.stdout.strip() or f"{s} FAILED {done.stderr[-400:]}", flush=True)
            except subprocess.TimeoutExpired:
                print(s, "TIMEOUT", flush=True)
    with ThreadPoolExecutor(x.together) as pool:
        list(pool.map(lane, range(x.together)))


if __name__ == "__main__":
    main()
