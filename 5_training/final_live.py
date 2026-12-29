"""Records the final live test: larger systems than any before, six faults that exist nowhere else, known faults, two at once, and healthy systems.

Written down before any network was trained. The recordings are opened once, when the candidate is frozen.
python final_live.py --seeds 50001-50216 --out <folder> [--together 4]"""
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
sys.path.insert(0, str(HERE.parent / "repo/SECANT_RESEARCH/reconstructed_incidents/testbed"))
import many  # noqa: E402
import psutil  # noqa: E402
from many import ERRORS, KINDS, Lab, ask, crowd, sample  # noqa: E402

FIRST = "acct cart quote ledgerd relay vault beacon harbor kiosk matcher rostering dispatch intake lookup render thumb gate scoring digest sync voucher wallet passes parcels tracker hub nurse triage lab dose menu table chef rider fleet".split()
SECOND = ["", "", "-svc", "-api", "-worker", "service", "-core", "-v2"]
NEW = ("frozen", "handles_run_out", "breaker_stuck", "background_job", "one_tenant", "second_quota")
KNOWN = ("slow", "refuses", "bug", "lock", "crashes", "stopped", "memory_leak", "wrong_key")
PLAN = (*NEW, *NEW, *KNOWN, "two", "two", "two", "nothing", "nothing", "busy", "busy")  # 27 seeds a round
WARM, BEFORE, DURING = 3, 24, 22


class Big(Lab):
    def start(self, name: str):
        return psutil.Popen([sys.executable, "-B", str(HERE / "final_node.py"), name, str(self.base), str(self.folder), str(self.seed)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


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
    return dict(names=names, calls=calls, roles=roles, kinds=roles, says=says)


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
    fine = [n for n in names[1:] if seen[n] >= 0.25 and n != not_near]
    if not_near:  # a second fault has to sit where the first is neither asked nor asking
        linked = {c[0] for c in calls[not_near]} | {n for n in names if any(c[0] == not_near for c in calls[n])}
        fine = [n for n in fine if n not in linked] or fine
    callers = [n for n in fine if calls[n]] or [n for n in names[1:] if calls[n]] or [names[0]]
    if kind in NEW:
        node = rng.choice(callers if kind == "breaker_stuck" else fine)
        return node, {"frozen": lambda: dict(frozen=True), "handles_run_out": lambda: dict(handles=max(5, int(rng.uniform(3, 9) * rate * seen[node]))),
                      "breaker_stuck": lambda: dict(breaker=max(calls[node], key=lambda c: c[1])[0]), "background_job": lambda: dict(job=rng.choice([1, 2]), job_rest=0.0),
                      "one_tenant": lambda: dict(tenant=rng.randrange(5), tenant_fails=rng.random() < 0.5, tenant_slow=rng.uniform(0.4, 1.0)),
                      "second_quota": lambda: dict(cap=max(1, int(rate * seen[node] * rng.uniform(0.3, 0.6))))}[kind]()
    where, _, make = KINDS[kind]
    stores = [n for n in names if roles[n] == "store" and n != not_near]
    fits = {"leaf": [n for n in fine if roles[n] in ("store", "partner")], "caller": callers, "any": fine, "store": [n for n in stores if n in fine] or stores}[where]
    if kind == "wrong_key":
        fits = [n for n in callers if any(c[0] in stores for c in calls[n])] or [n for n in names if any(c[0] in stores for c in calls[n])]
    return rng.choice(fits or fine), make(rng)


def one(seed: int, base: int, out_dir: Path) -> str:
    kind = PLAN[(seed - 1) % len(PLAN)]
    rng = random.Random(f"final {seed} {kind}")
    about, usual = draw(rng), rng.uniform(9, 15)
    if kind == "two":
        kinds = rng.sample([*KNOWN, *NEW], 2)
        first = fault_of(kinds[0], about, rng, usual)
        faults = [(kinds[0], *first), (kinds[1], *fault_of(kinds[1], about, rng, usual, first[0]))]
    elif kind in ("nothing", "busy"):
        faults = []
    else:
        faults = [(kind, *fault_of(kind, about, rng, usual))]
    folder, out = Path(tempfile.mkdtemp(prefix="final_")), out_dir / f"t{seed}_{kind}"
    shown = json.loads(json.dumps(faults))
    lab, frozen = Big(base, folder, seed, about), []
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
                        elif k == "frozen":
                            os.kill(lab.jobs[n].pid, signal.SIGSTOP)
                            frozen.append(lab.jobs[n].pid)
                        else:
                            if k == "crashes":
                                lab.after_start[n] = f
                            ask(lab.port(n), "/_fault", dict(f), 10)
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
        for pid in frozen:
            try:
                os.kill(pid, signal.SIGCONT)
            except OSError:
                pass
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
    truth = dict(run=out.name, kind=kind, seed=seed, node=places[0] if places else None, also=places[1:], faults=shown, system={k: about[k] for k in ("names", "calls", "roles", "says")},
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
