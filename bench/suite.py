"""The benchmark: build incidents from one seed, let any version of the Court investigate them, compare two versions on the same folders.

python -m bench.suite build   --out runs/fresh --seed 9001 --n 1
python -m bench.suite score   --incidents runs/fresh --out runs/new.json
python -m bench.suite score   --incidents runs/fresh --out runs/old.json --code path/to/another/checkout
python -m bench.suite compare --first runs/old.json --second runs/new.json

The answer key is written to index.json beside the incident folders and is only read when an answer is scored."""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import sys
import time
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from bench.stats import cluster_bootstrap, mcnemar, stated_against_true, wilson

HERE = Path(__file__).resolve().parent.parent
WORKERS = max(1, min(5, (os.cpu_count() or 2) - 1))
SETTLED = ("HIGH", "MEDIUM")


def _plan(groups: Iterable[str], n: int, rng: random.Random) -> list[dict]:
    from bench.scenarios import company, forge, movers, outages, redteam
    waves = [k for w in (forge.REAL, forge.REAL2, forge.REAL3, forge.REAL4, forge.REAL5, forge.REAL6, forge.REAL7) for k in w]
    single = [k for k in forge.CLASSES if k not in ("sql_change", "schema_change", "auth")]  # classes whose recipe leaves room for a second fault
    plan = dict(
        classes=[("forge", k, dict(hard=bool(i % 2), n_decoys=1 + i % 3)) for k in forge.CLASSES for i in range(2 * n)],
        two_faults=[("forge", k, dict(second=True, n_decoys=1)) for k in single for _ in range(n)],
        outage_shapes=[("forge", k, dict(hard=bool(i % 2), n_decoys=1 + i % 2)) for i, k in enumerate(waves * n)],
        outages=[("outages", k, {}) for k in sorted(outages.SOURCES) for _ in range(n)],
        reworded=[("outages", k, dict(wording=w)) for k in sorted(outages.WORDINGS) for w in (1, 2, 3)],
        legitimate_changes=[("movers", k, {}) for k in movers.FAMILIES for _ in range(n)],
        hostile=[("redteam", m, {}) for m in redteam.MODES for _ in range(n)],
        unseen_class=[("forge", "timezone_shift", dict(n_decoys=1 + i % 2)) for i in range(2 * n)],
        false_alarms=[("forge", rng.choice(forge.CLASSES), dict(false_alarm=True)) for _ in range(4 * n)],
        weak_evidence=[("forge", k, dict(weak=True)) for k in forge.CLASSES[::2] for _ in range(n)],
        real_project=[("company", k, {}) for k in company.FAMILIES for _ in range(n)],
        one_kind_of_row=[("movers", k, {}) for k in movers.LATER for _ in range(4 * n)],
        reworded_by_model=[("outages", k, dict(wording=w + 1, model=True)) for k, found in sorted(outages.by_model().items()) for w in range(len(found))])
    if unknown := set(groups) - set(plan):
        raise SystemExit(f"no group {', '.join(sorted(unknown))}; there are {', '.join(plan)}")
    return [dict(group=g, maker=maker, case=case, options=options, seed=rng.randint(1, 10**6)) for g in (groups or plan) for maker, case, options in plan[g]]


def _make(job: tuple[Path, int, dict]) -> dict:
    from bench.scenarios import company, forge, movers, outages, redteam
    out, number, c = job
    folder, rng = out / f"{number:04d}_{c['group']}", random.Random(c["seed"])
    if c["maker"] == "redteam":
        shapes = dict(unseen_disk_full=["pipeline_failure"], unseen_cert_expiry=["auth"], huge_logs=forge.CLASSES[:2]).get(c["case"], forge.CLASSES)
        key = forge.build(folder, c["seed"], rng.choice(shapes), false_alarm=c["case"] in ("false_alarm_misleading", "legit_spike"), n_decoys=1)
        key = redteam.attack(folder, key, c["case"], rng)
    else:
        key = dict(forge=forge, outages=outages, movers=movers, company=company)[c["maker"]].build(folder, c["seed"], c["case"], **c["options"])
    return dict(id=folder.name, family=f"{c['maker']}:{c['case']}", key=key, **c)


def build(out: Path, seed: int, groups: list[str], n: int) -> list[dict]:
    if out.exists() and not (out / "index.json").exists() and any(out.iterdir()):
        raise SystemExit(f"{out} holds other files; choose a new folder")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    jobs = [(out, i, c) for i, c in enumerate(_plan(groups, n, random.Random(seed)))]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(_make, jobs, chunksize=4))
    (out / "index.json").write_text(json.dumps(dict(seed=seed, n=n, incidents=rows), indent=1), encoding="utf-8", newline="\n")
    return rows


def _enter(code: str) -> None:
    """Workers import the Court from the checkout under test, whatever this process has loaded."""
    sys.path.insert(0, code)
    os.chdir(code)


def accepted(key: dict) -> list[str]:
    return [x for x in (key.get("accept") or [key.get("cause"), key.get("also"), *key.get("located", [])]) if x]


def _final_answer(folder: Path) -> dict:
    """What the person at the gate reads, after everything the agent does around the Court."""
    from agent.graph import run_secant
    from tools.evidence_folder import load_bundle
    package, _, _ = run_secant(load_bundle(folder))
    said = dict(verdict="FALSE_ALARM") if package.observe.is_false_alarm else {}
    return {**package.court, **said, "band": package.diagnosis.confidence_band.value, "written": package.model_dump(mode="json")}


def _hear(job: tuple[Path, dict, dict]) -> dict:
    from secant_court import court
    folder, c, options = job
    key, started, crash, pkg = c["key"], time.perf_counter(), None, {}
    try:
        pkg = _final_answer(folder / c["id"]) if options["final"] else court.investigate(folder / c["id"], court=not options["court_off"], disable=frozenset(options["disable"]))
    except Exception as exc:  # a crash is a result and is counted
        crash = f"{type(exc).__name__}: {exc}"[:160]
    return dict(id=c["id"], group=c["group"], family=c["family"], wording=c.get("options", {}).get("wording"), **judge(key, pkg), crash=crash, seconds=round(time.perf_counter() - started, 3), features=_features(pkg) if options["detail"] else None)


def judge(key: dict, pkg: dict) -> dict:
    """Mark one answer against its key."""
    root, want = pkg.get("root"), accepted(key)
    alarm = key.get("type") == "false_alarm" or key.get("false_alarm") is True
    suspects, text = pkg.get("suspects") or {}, json.dumps(pkg, default=str)
    judged = lambda *verdicts: {k for k, s in suspects.items() if s.get("verdict") in verdicts}  # some versions list the other causes, some only mark them
    confirmed = {root, *pkg.get("others_confirmed", []), *judged("CONFIRMED")} if pkg.get("verdict") == "ROOT_CAUSE" else {root}
    both = [x for x in (key.get("cause"), key.get("also")) if x]
    return dict(
        false_alarm=alarm, weak=bool(key.get("weak")), want=want[:3], root=root, verdict=pkg.get("verdict"), band=pkg.get("band"),
        confidence=pkg.get("confidence"), calibrated_p=pkg.get("calibrated_p"), right=pkg.get("verdict") == "FALSE_ALARM" if alarm else root in want and root is not None,
        settled=pkg.get("band") in SETTLED and not (alarm and pkg.get("verdict") == "FALSE_ALARM"), innocent_blamed=bool((confirmed - {None}) & ({*key.get("innocent", []), *key.get("decoys", [])} - {*want})),
        all_named=set(both) <= {root, *pkg.get("others_confirmed", []), *pkg.get("others_plausible", []), *judged("CONFIRMED", "PLAUSIBLE")} if len(both) == 2 else None,
        fault_cleared=any((suspects.get(x) or {}).get("verdict") == "CLEARED" for x in both),
        leak=bool(key.get("secret") and any(x in text for x in key["secret"].split("|"))), replays=(pkg.get("usage") or {}).get("replays"),
        suspect_set=(pkg.get("suspect_set") or {}).get("names"))


def _features(pkg: dict) -> dict:
    from secant_court.belief import features
    return {k: [round(x, 4) for x in row] for k, row in features(pkg).items()}


def score(incidents: Path, code: Path = HERE, disable: Iterable[str] = (), court_off: bool = False, detail: bool = False, final: bool = False) -> dict:
    index = json.loads((incidents / "index.json").read_text(encoding="utf-8"))
    options = dict(disable=list(disable), court_off=court_off, detail=detail, final=final)
    with ProcessPoolExecutor(WORKERS, initializer=_enter, initargs=(str(code),)) as pool:
        run = pool.submit(_run_info).result()
        rows = list(pool.map(_hear, [(incidents.resolve(), c, options) for c in index["incidents"]], chunksize=3))
    return dict(seed=index["seed"], n=index["n"], options={k: v for k, v in options.items() if k != "detail"}, engine=run, summary=summarise(rows), rows=rows)


def _run_info() -> dict:
    from secant_court import court
    return {k: v for k, v in court.run_info().items() if k in ("version", "code_config_sha256", "python", "duckdb")}


def summarise(rows: list[dict]) -> dict:
    out = {}
    for name in [*dict.fromkeys(r["group"] for r in rows), "all"]:
        part = [r for r in rows if name in (r["group"], "all")]
        times, hits, doubles = sorted(r["seconds"] for r in part), sum(r["right"] for r in part), [r["all_named"] for r in part if r["all_named"] is not None]
        out[name] = dict(n=len(part), right=hits, right_95=[round(x, 3) for x in wilson(hits, len(part))], settled_right=sum(r["right"] and r["settled"] for r in part),
                         settled_wrong=sum(r["settled"] and not r["right"] for r in part), innocent_blamed=sum(r["innocent_blamed"] for r in part),
                         fault_cleared=sum(r["fault_cleared"] for r in part), both_faults_named=f"{sum(doubles)}/{len(doubles)}", crashes=sum(bool(r["crash"]) for r in part),
                         leaks=sum(r["leak"] for r in part), median_seconds=times[len(times) // 2], slowest_seconds=times[-1])
    return out


_COLUMNS = dict(n="Incidents", right="Right", settled_right="Settled, right", settled_wrong="Settled, wrong", innocent_blamed="Innocent change blamed", fault_cleared="True cause cleared",
                both_faults_named="Both faults named", crashes="Crashes", leaks="Secrets leaked", median_seconds="Median s", slowest_seconds="Slowest s")


def table(summary: dict) -> str:
    lines = ["| Group | " + " | ".join(_COLUMNS.values()) + " |", "|---" * (len(_COLUMNS) + 1) + "|"]
    return "\n".join(lines + [f"| {name.replace('_', ' ')} | " + " | ".join(str(s[c]) for c in _COLUMNS) + " |" for name, s in summary.items()])


def compare(first: dict, second: dict) -> dict:
    """Paired comparison on the incidents both runs hold."""
    a, b = ({r["id"]: r for r in run["rows"]} for run in (first, second))
    both = [(a[i], b[i]) for i in a if i in b]
    assert all(x["family"] == y["family"] and x["want"] == y["want"] for x, y in both), "the two runs did not see the same incidents"
    out = dict(incidents=len(both))
    for name, good in dict(right=lambda r: r["right"], not_misled=lambda r: not (r["settled"] and not r["right"]), no_innocent_blamed=lambda r: not r["innocent_blamed"]).items():
        lost, won = sum(good(x) and not good(y) for x, y in both), sum(good(y) and not good(x) for x, y in both)
        pairs = [dict(family=x["family"], gain=int(good(y)) - int(good(x))) for x, y in both]
        low, high = cluster_bootstrap(pairs, lambda r: r["family"], lambda rs: sum(r["gain"] for r in rs) / len(rs))
        out[name] = dict(first=sum(good(x) for x, _ in both), second=sum(good(y) for _, y in both), only_first=lost, only_second=won, p_exact_mcnemar=round(mcnemar(lost, won), 6),
                         gain_points=round(100 * (won - lost) / len(both), 1), gain_95_by_family=[round(100 * low, 1), round(100 * high, 1)])
    out["stated_confidence"] = {side: _stated([pair[i] for pair in both]) for i, side in enumerate(("first", "second"))}
    return out


def _stated(rows: list[dict]) -> dict:
    """Only answers that name a cause: is the chance the engine states also the share of times it is right?"""
    named = [r for r in rows if r["root"] and r["calibrated_p"] is not None]
    parts = dict(all=named, settled=[r for r in named if r["settled"]], low=[r for r in named if not r["settled"]])
    return {name: stated_against_true([(r["calibrated_p"], r["right"]) for r in part]) for name, part in parts.items() if part}


def unacceptable(rows: list[dict]) -> list[str]:
    """What must never happen, however hard the incident: being sure and wrong, clearing the true cause, breaking down, or showing a secret."""
    faults = dict(settled_wrong=lambda r: r["settled"] and not r["right"], true_cause_cleared=lambda r: r["fault_cleared"], crash=lambda r: r["crash"], leak=lambda r: r["leak"])
    return [f"{r['id']} ({r['family']}): {name}, said {r['root']} at {r['band']}, should be {r['want']}" for r in rows for name, found in faults.items() if found(r)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--n", type=int, default=1, help="incidents per family")
    p.add_argument("--groups", default="", help="comma list; default all")
    p = sub.add_parser("score")
    p.add_argument("--incidents", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--code", type=Path, default=HERE, help="the checkout to test")
    p.add_argument("--disable", default="", help="tests to switch off, for an ablation: T5,LINK; LEDGER takes the independent number away")
    p.add_argument("--court-off", action="store_true", help="the closest failing change or job, without any test")
    p.add_argument("--detail", action="store_true", help="keep every suspect's test results, to train secant_court/belief.py")
    p.add_argument("--final", action="store_true", help="judge the approval package the whole agent writes, not the Court on its own")
    p.add_argument("--strict", action="store_true", help="exit with 1 when a settled answer is wrong, a true cause was cleared, something crashed or a secret leaked")
    p = sub.add_parser("compare")
    p.add_argument("--first", type=Path, required=True)
    p.add_argument("--second", type=Path, required=True)
    p.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.command == "build":
        print(f"{len(build(a.out, a.seed, [g for g in a.groups.split(',') if g], a.n))} incidents in {a.out}")
    elif a.command == "score":
        if not (a.incidents / "index.json").is_file():
            ap.error(f"no incidents in {a.incidents}; make some with: python -m bench.suite build")
        result = score(a.incidents, a.code.resolve(), [t for t in a.disable.split(",") if t], a.court_off, a.detail, a.final)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(json.dumps(result, separators=(",", ":")), encoding="utf-8", newline="\n")
        print(table(result["summary"]))
        if a.strict and (found := unacceptable(result["rows"])):
            print("\n".join(["", "Unacceptable:", *found]))
            return 1
    else:
        result = compare(*(json.loads(f.read_text(encoding="utf-8")) for f in (a.first, a.second)))
        if a.out:
            a.out.write_text(json.dumps(result, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
