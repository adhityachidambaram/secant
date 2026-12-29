"""Measure everything on one new set of incidents and fill the tables of the documents, so that no number there is typed by hand.

python -m bench.publish fresh --seed 28948203 --n 3 --work runs/fresh
python -m bench.publish run --seed 20261224 --n 3 --work runs/final --before path/to/the/first/version
python -m bench.publish tables

fresh   one look at a seed nobody has used: builds the incidents, scores this version once with and once without a ledger. The first rows of README.md
run     builds the incidents, lets both versions write their approval packages for the same folders, with and without a ledger, switches the
        Court's tests off one by one, checks the stated chances, and writes docs/results/
tables  turns docs/results/ into the tables between the markers in docs/benchmarks.md, docs/design_document.md and README.md, and into
        docs/results/summary.json, which the console shows

docs/results/models.json comes from bench.models, which needs a language model, and scale.json from bench.scale."""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

from bench import detection, train_belief
from bench.stats import cluster_bootstrap
from bench.suite import build, compare, score

ROOT = Path(__file__).resolve().parent.parent
RESULTS, PAGES = ROOT / "docs" / "results", (ROOT / "docs" / "benchmarks.md", ROOT / "docs" / "design_document.md", ROOT / "README.md")
TRAINED_ON = {"train_a": (1001, 2), "train_b": (1002, 2), "train_shop": (1003, 1)}
ADDED = ["legitimate_changes", "real_project", "one_kind_of_row", "reworded_by_model"]  # written after the audit of the first version had found what it gets wrong
READ_WHILE_BUILDING = 3  # of the six wordings a model wrote for each outage, the first three were read while the rule was built, the rest never
OLD_GROUPS = ["classes", "two_faults", "outage_shapes", "outages", "reworded", "legitimate_changes", "hostile", "unseen_class", "false_alarms", "weak_evidence"]
SWITCHES = {
    "T1": "Before the alert?", "T2": "On the path to the report?", "T3": "Is its output unusual?", "T4": "Do all users of a shared thing fail?", "T5": "Undo it on the copy",
    "T7": "Was the input already bad?", "T8": "Did the fault enter there?", "LINK": "Does it name what the error names?", "SETS": "Search for causes that act together",
}


def keep(name: str, result: dict) -> dict:
    """One result file per claim. The per-suspect numbers stay in the work folder."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    slim = {**result, "rows": [{k: v for k, v in r.items() if k not in ("features", "suspect_set")} for r in result["rows"]]} if "rows" in result else result
    (RESULTS / f"{name}.json").write_text(json.dumps(slim, separators=(",", ":")), encoding="utf-8", newline="\n")
    print(name, {k: v for k, v in result.get("summary", {}).get("all", {}).items() if k in ("n", "right", "settled_right", "settled_wrong", "innocent_blamed", "fault_cleared")}, flush=True)
    return result


def without_ledger(incidents: Path, out: Path) -> Path:
    """The same folders with the independent number taken out of every file that holds it."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(incidents, out)
    for folder in (f for f in out.iterdir() if f.is_dir()):
        take_the_ledger_out(folder)
    return out


def take_the_ledger_out(folder: Path) -> Path:
    (folder / "ledger.json").write_text("{}", encoding="utf-8", newline="\n")
    for name, gone in (("alert.json", ("expected", "expected_from")), ("contract.json", ("expected_sql",))):
        if (file := folder / name).exists():
            file.write_text(json.dumps({k: v for k, v in json.loads(file.read_text(encoding="utf-8")).items() if k not in gone}, indent=1), encoding="utf-8", newline="\n")
    return folder


def fresh(seed: int, n: int, work: Path) -> None:
    """The first look at a new seed, by the present version alone."""
    build(work / "incidents", seed, [], n)
    keep("fresh", score(work / "incidents", final=True))
    keep("fresh_without_ledger", score(without_ledger(work / "incidents", work / "without_ledger"), final=True))


def run(seed: int, n: int, work: Path, before: Path | None) -> None:
    full = work / "incidents"
    build(full, seed, [], n)
    bare = without_ledger(full, work / "without_ledger")
    now, now_bare = keep("now", score(full, final=True)), keep("now_without_ledger", score(bare, final=True))
    if before:
        old, old_bare = (keep(name, score(folder, code=before.resolve(), final=True)) for name, folder in (("before", full), ("before_without_ledger", bare)))
        keep("comparison", dict(with_ledger=compare(old, now), without_ledger=compare(old_bare, now_bare)))
    engine = score(full, detail=True)
    (work / "engine.json").write_text(json.dumps(engine), encoding="utf-8", newline="\n")
    off = {"nothing": engine["summary"]["all"]}
    for test in SWITCHES:
        part = score(full, disable=[test])
        off[test] = {**part["summary"]["all"], "against_the_whole": compare(engine, part)["right"]}
        print(test, off[test]["right"], off[test]["settled_wrong"], flush=True)
    bare_guess = score(full, court_off=True)
    off["every test"] = {**bare_guess["summary"]["all"], "against_the_whole": compare(engine, bare_guess)["right"]}
    keep("switched_off", dict(seed=seed, n=n, engine=engine["engine"], switched_off=off))
    belief(work)
    detection.main(["--seed", str(seed), "--out", str(RESULTS / "detection.json")])


def timing(work: Path, before: Path, every: int = 6) -> None:
    """How long both versions take for the same incidents, one version after the other. Only worth something while nothing else runs."""
    index, some = json.loads((work / "incidents" / "index.json").read_text(encoding="utf-8")), work / "timing"
    chosen = index["incidents"][::every]
    if not some.exists():
        for c in chosen:
            shutil.copytree(work / "incidents" / c["id"], some / c["id"])
        (some / "index.json").write_text(json.dumps({**index, "incidents": chosen}), encoding="utf-8", newline="\n")
    runs = dict(now=score(some, final=True), first=score(some, code=before.resolve(), final=True))
    found = dict(seed=index["seed"], every=every, incidents=len(chosen), engine=runs["now"]["engine"], **{name: {k: r["summary"]["all"][k] for k in ("median_seconds", "slowest_seconds")} for name, r in runs.items()})
    (RESULTS / "timing.json").write_text(json.dumps(found, indent=1), encoding="utf-8", newline="\n")
    print(found, flush=True)


def _timing() -> str:
    if not (RESULTS / "timing.json").exists():
        return "Not measured for this version. `python -m bench.publish timing` does it, on a computer with nothing else to do."
    found = _read("timing")
    return _rows([f"Seconds for one incident, {found['incidents']} incidents", "In the middle case", "Slowest"], [[text, found[name]["median_seconds"], found[name]["slowest_seconds"]] for text, name in (("First version", "first"), ("Now", "now"))])


def belief(work: Path) -> None:
    """Fits the stated chances again from their training seeds, says how far that is from the weights in use, and tests them on the new incidents."""
    scored = []
    for name, (seed, n) in TRAINED_ON.items():
        build(work / name, seed, ["real_project"] if name == "train_shop" else OLD_GROUPS, n)
        scored.append(work / f"{name}.json")
        scored[-1].write_text(json.dumps(score(work / name, detail=True)), encoding="utf-8", newline="\n")
    train_belief.main(["--scored", *map(str, scored), "--test", str(work / "engine.json"), "--out", str(RESULTS / "belief.json")])


# the tables ------------------------------------------------------------------------------------------------------------------------------
def _read(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text(encoding="utf-8"))


def _rows(head: list[str], rows: list[list]) -> str:
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(str(c) for c in r) + " |" for r in rows)])


def _share(s: dict) -> str:
    return f"{s['right']} ({100 * s['right'] / s['n']:.1f}%, {100 * s['right_95'][0]:.0f} to {100 * s['right_95'][1]:.0f})"


def _headline() -> str:
    runs = [_read(name)["summary"]["all"] for name in ("before", "now", "before_without_ledger", "now_without_ledger")]
    asked = {"Named the cause": lambda s: f"{s['right']} ({100 * s['right'] / s['n']:.1f}%)", "Settled, and right": lambda s: s["settled_right"], "Settled, and wrong": lambda s: s["settled_wrong"],
             "Innocent change blamed": lambda s: s["innocent_blamed"], "True cause cleared": lambda s: s["fault_cleared"], "Both of two causes named": lambda s: s["both_faults_named"].replace("/", " of "),
             "Crashes": lambda s: s["crashes"], "Secrets shown": lambda s: s["leaks"]}
    return _rows([f"Of {runs[0]['n']} incidents", "First version", "Now", "First version, no ledger", "Now, no ledger"], [[text, *map(value, runs)] for text, value in asked.items()])


def _origin() -> str:
    """Where the difference comes from: the kinds of incident the first version was built with, and the kinds written after its audit."""
    runs = {name: _read(name)["rows"] for name in ("before", "now")}
    count = lambda name, new, good: sum(good(r) for r in runs[name] if (r["group"] in ADDED) == new)
    right, wrong = lambda r: r["right"], lambda r: r["settled"] and not r["right"]
    return _rows(["Kinds of incident", "Incidents", "First version right", "Now right", "First version settled and wrong", "Now settled and wrong"], [
        [text, count("now", new, lambda r: True), count("before", new, right), count("now", new, right), count("before", new, wrong), count("now", new, wrong)]
        for text, new in (("Those the first version was built with", False), ("Added after its audit: " + ", ".join(g.replace("_", " ") for g in ADDED), True))])


def _engine(name: str = "now") -> str:
    r = _read(name)
    return f"Seed {r['seed']}, {len(r['rows'])} incidents. Engine `{r['engine']['code_config_sha256']}`, Python {r['engine']['python']}, DuckDB {r['engine']['duckdb']}. The same mark stands in every approval package (`court.run.code_config_sha256`), so it can be seen which engine wrote it."


def _stated() -> str:
    """What each version says its chance is, and how often it was right."""
    asked = dict(all="all answers with a name", settled="settled", low="not settled")
    return _rows(["Ledger", "Version", "Answers", "n", "Stated chance", "Right", "Brier score"], [
        ["yes" if side == "with_ledger" else "no", title, text, s["n"], f"{100 * s['stated']:.1f}%", f"{100 * s['right']:.1f}%", f"{s['brier']:.3f}"]
        for side, c in _read("comparison").items() for key, title in (("first", "First version"), ("second", "Now")) for part, text in asked.items() if (s := c["stated_confidence"][key].get(part))])


def _wrong(*names: tuple[str, str]) -> str:
    rows = [[title, r["id"].split("_")[0], r["family"].split(":")[1].replace("real_", "").replace("_", " "), r["root"], ", ".join(r["want"]), r["band"]]
            for title, name in names or (("yes", "now"), ("no", "now_without_ledger")) for r in _read(name)["rows"] if r["settled"] and not r["right"]]
    return _rows(["Ledger", "Incident", "Kind", "Named", "Right would be", "Confidence"], rows) if rows else "None."


def _versions(*names: tuple[str, str]) -> str:
    head = ["Version", "Incidents", "Right (95% interval)", "Settled and right", "Settled and wrong", "Innocent change blamed", "True cause cleared", "Both causes named", "Crashes", "Secrets shown"]
    return _rows(head, [[title, s["n"], _share(s), s["settled_right"], s["settled_wrong"], s["innocent_blamed"], s["fault_cleared"], s["both_faults_named"], s["crashes"], s["leaks"]]
                        for title, s in ((title, _read(name)["summary"]["all"]) for title, name in names)])


def _paired() -> str:
    asked = dict(right="Named the cause", not_misled="Was not sure and wrong", no_innocent_blamed="Blamed no innocent change")
    return _rows(["Ledger", "Question", "First version", "Now", "Only the first", "Only now", "Difference in points (95%, by family)", "p (exact McNemar)"], [
        ["yes" if side == "with_ledger" else "no", text, c[key]["first"], c[key]["second"], c[key]["only_first"], c[key]["only_second"],
         f"{c[key]['gain_points']:+} ({c[key]['gain_95_by_family'][0]:+} to {c[key]['gain_95_by_family'][1]:+})", _p(c[key]["p_exact_mcnemar"])] for side, c in _read("comparison").items() for key, text in asked.items()])


def _held() -> str:
    """How many of the differences between the versions survive when whole failure families are drawn again."""
    lows = [c[key]["gain_95_by_family"][0] for c in _read("comparison").values() for key in ("right", "not_misled", "no_innocent_blamed")]
    held = sum(low > 0 for low in lows)
    return f"{'All' if held == len(lows) else held} of the {len(lows)} differences hold when whole failure families are resampled."


def _moves() -> str:
    """What became of the first version's answers without a ledger, counted incident by incident."""
    old, now = ({r["id"]: r for r in _read(name)["rows"]} for name in ("before_without_ledger", "now_without_ledger"))
    wrong, low = lambda runs: [i for i, r in runs.items() if r["settled"] and not r["right"]], lambda ids: sum(now[i]["band"] == "LOW" for i in ids)
    planted = [i for i in wrong(old) if not old[i]["false_alarm"]]
    found, blamed, lost = [i for i in planted if now[i]["right"]], [i for i, r in now.items() if r["innocent_blamed"]], [i for i, r in old.items() if r["right"] and not now[i]["right"]]
    return "\n".join([
        f"- **Settled and wrong:** {len(wrong(old))} answers of the first version, {len(wrong(now))} now. In {len(planted)} of the {len(wrong(old))} something was planted, and the present version names it in {len(found)}, {low(found)} times at LOW.",
        f"- **An innocent change comes first, or is called a cause,** in {len(blamed)} incidents, {low(blamed)} times at LOW.",
        f"- **Named by the first version only:** {len(lost)} incidents, {low(lost)} of them now at LOW."])


def _p(p: float) -> str:
    return "below 0.000001" if p < 1e-6 else f"{p:.6f}".rstrip("0").rstrip(".") if p < 0.01 else f"{p:.2f}"


def _groups() -> str:
    now, old, bare = (_read(n)["summary"] for n in ("now", "before", "now_without_ledger"))
    return _rows(["Group", "Incidents", "First version right", "Now right", "Now settled", "Now settled and wrong", "Now right without a ledger"], [
        [g.replace("_", " "), s["n"], old[g]["right"], s["right"], s["settled_right"] + s["settled_wrong"], s["settled_wrong"], bare[g]["right"]] for g, s in now.items() if g != "all"])


def _fresh_groups() -> str:
    full, bare = _read("fresh")["summary"], _read("fresh_without_ledger")["summary"]
    return _rows(["Group", "Incidents", "Right", "Settled", "Settled and wrong", "Right without a ledger", "Settled and wrong without a ledger"], [
        [g.replace("_", " "), s["n"], s["right"], s["settled_right"] + s["settled_wrong"], s["settled_wrong"], bare[g]["right"], bare[g]["settled_wrong"]] for g, s in full.items() if g != "all"])


def _unread() -> str:
    """The model's wordings, apart by whether we had read them. Version 1 to 3 of each outage was read while the rule was built, 4 to 6 never."""
    seen = lambda r: r["wording"] <= READ_WHILE_BUILDING
    rows = {name: [r for r in _read(name)["rows"] if r["group"] == "reworded_by_model"] for name in ("before", "now", "now_without_ledger")}
    return _rows(["Wordings", "Incidents", "First version right", "Now right", "Now right without a ledger", "Settled and wrong"], [
        [text, sum(seen(r) == read for r in rows["now"]), *(sum(r["right"] and seen(r) == read for r in rows[n]) for n in rows), sum(r["settled"] and not r["right"] and seen(r) == read for r in rows["now"])]
        for text, read in (("Read while building", True), ("Never read", False))])


def _from(found: dict) -> str:
    """Which run a table comes from. The side measurements take longer and may be older than the main one."""
    mark = f" Engine `{found['engine']['code_config_sha256']}`." if found.get("engine") else ""
    return f"Seed {found['seed']}.{mark}\n\n" if found.get("seed") else ""


def _switches() -> str:
    names = {"nothing": "Nothing", **SWITCHES, "every test": "Every test: the nearest failing job or change"}
    return _from(_read("switched_off")) + _rows(["Switched off", "Right", "Against the whole", "Settled and wrong", "Innocent change blamed", "True cause cleared"], [
        [f"{key}: {names[key]}" if key in SWITCHES else names[key], s["right"], f"{s['against_the_whole']['gain_points']:+} points, p {_p(s['against_the_whole']['p_exact_mcnemar'])}" if "against_the_whole" in s else "",
         s["settled_wrong"], s["innocent_blamed"], s["fault_cleared"]] for key, s in _read("switched_off")["switched_off"].items()])


def _judged(found: dict) -> dict[str, dict]:
    return {"Training families, each judged unseen": found["out_of_family"], **{f"New seed, {k.split(': ')[1].removesuffix('_new_seed').replace('_', ' ')}": v for k, v in found.items() if ": " in k}}


def _chances() -> str:
    rows = []
    for title, part in _judged(_read("belief")).items():
        for name, text in dict(all="all answers", settled="settled", low="not settled").items():
            if s := part.get(name):
                rows.append([title, text, s["n"], f"{100 * s['stated']:.1f}%", f"{100 * s['right']:.1f}%", s["brier"], s["calibration_error"]])
    return _from(_read("belief")) + _rows(["Incidents", "Answers", "n", "Stated chance", "Right", "Brier score", "Calibration error"], rows)


def _lists() -> str:
    found = _read("belief")
    parts = {"New seed, as shown in the packages": found["in_the_packages"], **_judged(found)}
    return _from(found) + _rows(["Incidents", "Unsettled answers", "The list holds a true cause (95%)", "Names on the list", "The first name is right"], [
        [title, s["n"], f"{100 * s['holds_a_true_cause']:.0f}% ({100 * s['holds_95'][0]:.0f} to {100 * s['holds_95'][1]:.0f})", s["mean_length"], f"{100 * s['first_name_right']:.0f}%"]
        for title, part in parts.items() if (s := part.get("suspect_list_for_unsettled_answers"))])


def _scale() -> str:
    found, seconds = _read("scale"), lambda t: f"{t['middle']} ({t['slowest']})"
    return f"Seconds: the middle of {found['times']} runs, and the slowest in brackets.\n\n" + _rows(
        ["Shipments a day", "Rows copied", "Models", "Edited that day", "Suspects", "Rebuilds", "Reading s", "Investigating s", "Cause"], [
            [f"{r['shipments_a_day']:,}", f"{r['rows_copied']:,}", r["models"], r["edited_that_day"], r["suspects"], r["replays"], seconds(r["read_seconds"]), seconds(r["investigate_seconds"]),
             f"{'right' if r['right'] else 'WRONG'}, {r['band']}"] for r in found["rows"]])


def _models() -> str:
    found = _read("models")
    court, ways = found["court"], dict(one_call="one prompt", tool_agent="agent with tools", links="proposes, the Court decides")
    unsure = lambda s: found["incidents"] - s["right"] - s["confidently_wrong"]
    rows = [["The Court, no model", court["right"], unsure(court), court["confidently_wrong"], "", court["brier"], 0, court["seconds"]]]
    for key, s in found.items():
        if isinstance(s, dict) and key != "court":
            model, arm = key.rsplit(" ", 1)
            rows.append([f"{model}, {ways[arm]}", s["right"], unsure(s), s["confidently_wrong"], _p(s["p_exact_mcnemar"]), s["brier"] if s["brier"] is not None else "", s["tokens"], s["seconds"]])
    return f"{found['incidents']} incidents.\n\n" + _rows(["Who answers", "Right", "Not right, and said it was unsure", "Sure and wrong", "p against the Court", "Brier score", "Tokens", "Seconds"], rows)


_FORMATS = dict(native="Our own evidence folder", ticket="One JSON file from a ticket tool", services="A tree by service, times as seconds since 1970", spreadsheets="A folder of CSV files", text="Notes, log files and the output of `git log`",
                events="A stream of CloudEvents", artifacts="dbt files, GitHub's commit list, a PagerDuty alert, Elastic logs")


def _formats() -> str:
    found = _read("other_formats")
    return f"Every {found['every']}th incident of seed {found['seed']}. Engine `{found['engine']['code_config_sha256']}`.\n\n" + _rows(["The same incidents as", "Read", "Right", "Settled, right", "Settled, wrong"], [
        [_FORMATS[name], f"{r['incidents'] - r['not_read']} of {r['incidents']}", r["right"], r["settled_right"], r["settled_wrong"]] for name, r in found["shapes"].items()])


_CLOUD = dict(iam_removed="A role taken from the service account", iam_wrong_scope="A role replaced by one that can't read data", bigquery_quota="BigQuery: quota for concurrent queries exceeded", bigquery_rate_limit="BigQuery: too many table updates",
              composer_memory="Composer: worker out of memory after its size was cut", composer_dependency="Composer: a pinned package breaks an import", region_outage="Region outage, on the provider's status page", region_outage_unannounced="Region outage, not announced")


def _google() -> str:
    found = _read("google_cloud")
    rows = [[_CLOUD[case], r["incidents"], r["right"], r["settled_wrong"]] for case, r in found["cases"].items()]
    return f"Seed {found['seed']}. Engine `{found['engine']['code_config_sha256']}`.\n\n" + _rows(["Fault", "Incidents", "Right", "Settled, wrong"], [*rows, ["Together", found["incidents"], found["right"], sum(r["settled_wrong"] for r in found["cases"].values())]])


_SYSTEMS = dict(ob="Online Boutique", ss="Sock Shop", tt="Train Ticket")
_COUNT = ("no", "one", "two", "three")
_INJECTED = dict(cpu="Processor", mem="Memory", disk="Disk", socket="Sockets", delay="Network delay", loss="Packet loss")


def public(ending: str = "") -> dict[str, dict]:
    """The results on RCAEval's archives by system. The ending `_first_look` stands for the rule as it was when two of the systems were new to it."""
    return {name: _read(f"rcaeval_re1_{key}{ending}") for key, name in _SYSTEMS.items() if (RESULTS / f"rcaeval_re1_{key}{ending}.json").exists()}


def named(rows: list[dict], method: str, k: int = 1) -> int:
    return sum((r["place"][method] or 99) <= k for r in rows)


def _together(found: dict[str, dict]) -> list[dict]:
    return [r for d in found.values() for r in d["rows"]]


def _outside() -> str:
    """Failures nobody here built: is the faulty service named first, or at least early?"""
    found, part = public(), lambda rows, method, k: f"{named(rows, method, k)} ({100 * named(rows, method, k) / len(rows):.1f}%)"
    return _rows(["System", "Failures", "Guessing, first", "BARO, first", "Secant, first", "BARO, first three", "Secant, first three"], [
        [name, len(rows), f"{100 * sum(1 / r['nodes'] for r in rows) / len(rows):.1f}%", *(part(rows, method, k) for k in (1, 3) for method in ("baro", "secant"))]
        for name, rows in (*((name, d["rows"]) for name, d in found.items()), ("Together", _together(found)))])


def _by_fault(rows: list[dict]) -> str:
    share = lambda fault, method, k: f"{100 * named(of := [r for r in rows if r['fault'] == fault], method, k) / len(of):.0f}%"
    return _rows(["What was injected", "BARO, first", "Secant, first", "BARO, first three", "Secant, first three"], [
        [text, *(share(fault, method, k) for k in (1, 3) for method in ("baro", "secant"))] for fault, text in _INJECTED.items() if any(r["fault"] == fault for r in rows)])


def _ranked(name: str, rows: list[dict]) -> dict:
    return dict(name=name, n=len(rows), secant=named(rows, "secant"), secant_three=named(rows, "secant", 3), baro=named(rows, "baro"), baro_three=named(rows, "baro", 3))


def _blind(name: str, rows: list[dict]) -> dict:
    low, high = cluster_bootstrap(rows, lambda r: f"{r['service']}/{r['fault']}", lambda some: named(some, "secant") / len(some))
    return dict(_ranked(name, rows), right_95=[round(low, 3), round(high, 3)])


def _by_pair(rows: list[dict]) -> str:
    """How many the frozen rule named first, with a range that resamples the pairs of service and fault."""
    s = _blind("", rows)
    return f"{s['secant']} of {s['n']} ({100 * s['secant'] / s['n']:.1f}%, {100 * s['right_95'][0]:.0f} to {100 * s['right_95'][1]:.0f}), and {s['secant_three']} of {s['n']} among the first three. BARO named {s['baro']}, and {s['baro_three']} among the first three."


def _outside_first_look() -> str:
    """The first blind test: two systems the rule had never seen, with the rule frozen before they were downloaded."""
    found = public("_first_look")
    return " and ".join(f"{named(d['rows'], 'secant')} of {d['cases']} in {name}" for name, d in found.items()) + f". Together that is {_by_pair(_together(found))}"


def second_look() -> list[dict]:
    """The second blind test: more failures in Sock Shop, with the improved rule frozen before they were downloaded."""
    return _read("rcaeval_re2_ss_first_look")["rows"]


def _outside_limits() -> str:
    """How much the limits matter: chosen on the other systems only, and over every setting that was tried."""
    tried = {name: [t["named"] for t in d["thresholds"]["tried"]] for name, d in public().items()}
    total, n, fair = [sum(one) for one in zip(*tried.values())], len(_together(public())), 0.0
    for name, mine in tried.items():
        others = [all_of_them - own for all_of_them, own in zip(total, mine)]
        best = [i for i, hits in enumerate(others) if hits == max(others)]
        fair += sum(mine[i] for i in best) / len(best)
    return (f"With the three limits chosen on the other two systems only, the faulty service is named first in {fair:.1f} of {n} failures on average ({100 * fair / n:.1f}%). "
            f"Over all {len(total)} settings that were tried, the result lies between {min(total)} and {max(total)}.")


def _glance() -> str:
    now, bare = (_read(name)["summary"]["all"] for name in ("fresh", "fresh_without_ledger"))
    cloud, tests, outside, blind, again = _read("google_cloud"), _read("tests"), _together(public()), second_look(), _read("rcaeval_re2_ss")["rows"]
    part = lambda hits, n: f"**{hits} of {n}** ({100 * hits / n:.1f}%)" if hits < n else f"**{hits} of {n}**"
    sure = now["settled_right"] + now["settled_wrong"]
    new = {way: _read(f"new_kinds{way}")["result"]["C brand-new kinds"] for way in ("", "_noalert")}
    return _rows(["Measured", "Result", "On"], [
        ["Cause named", part(now["right"], now["n"]), "New incidents, built by us from a seed never used before"],
        ["Cause named without a ledger", part(bare["right"], bare["n"]), "The same incidents, with the ledger taken away"],
        ["Right when it was sure", part(now["settled_right"], sure), "The same incidents, with the ledger: answers at MEDIUM or HIGH confidence"],
        ["Innocent changes blamed", f"**{now['innocent_blamed']} of {now['n']}**", "The same incidents, with the ledger"],
        ["Cause named from cloud logs", part(cloud["right"], cloud["incidents"]), f"Faults of {len(cloud['cases'])} kinds, written by us in Google Cloud's formats"],
        ["Faulty service named first", part(named(outside, "secant"), len(outside)), f"Public failures in {_COUNT[len(public())]} systems, from RCAEval, measurements only. The ranking rule was developed on them"],
        ["Faulty service named first, blind", part(named(blind, "secant"), len(blind)), f"More public failures in one of these systems, with the rule frozen before they were downloaded. Repeated with the current code: {named(again, 'secant')} of {len(again)}"],
        ["Faulty service named, new kinds of failure", part(new[""]["right"], new[""]["cases"]), f"Small systems recorded by us, with four kinds of failure that were new to Secant when the test was written. Without any alert: {new['_noalert']['right']} of {new['_noalert']['cases']}"],
        ["Automatic tests passed", f"**{tests['passed']} of {tests['passed'] + tests['failed']}**", "Run again by GitHub on every push"]])


def _score(s: dict) -> dict:
    named_both, had_two = map(int, s["both_faults_named"].split("/"))
    return dict({k: s[k] for k in ("n", "right", "right_95", "settled_right", "settled_wrong", "innocent_blamed", "fault_cleared")}, both_named=named_both, both_n=had_two)


def summary() -> dict:
    """The numbers of the tables as data, for the console's Benchmark Lab."""
    now, bare, cloud, formats, off, tests = map(_read, ("fresh", "fresh_without_ledger", "google_cloud", "other_formats", "switched_off", "tests"))
    of_band = lambda run, band, good: sum(good(r) for r in run["rows"] if r["band"] == band)
    first, together = public("_first_look"), _together(public())
    return dict(
        seed=now["seed"], engine=now["engine"]["code_config_sha256"], with_ledger=_score(now["summary"]["all"]), without_ledger=_score(bare["summary"]["all"]),
        bands=[dict(band=b, n=of_band(now, b, lambda r: True), right=of_band(now, b, lambda r: r["right"]), n_without_ledger=of_band(bare, b, lambda r: True), right_without_ledger=of_band(bare, b, lambda r: r["right"]))
               for b in ("HIGH", "MEDIUM", "LOW")],
        groups=[dict({k: s[k] for k in ("n", "right", "settled_right", "settled_wrong")}, name=g.replace("_", " "), right_without_ledger=bare["summary"][g]["right"]) for g, s in now["summary"].items() if g != "all"],
        switched_off_seed=off["seed"], switched_off=[dict(test=None if key == "nothing" else key, n=s["n"], right=s["right"], settled_wrong=s["settled_wrong"]) for key, s in off["switched_off"].items()],
        cloud=[dict(name=_CLOUD[case], n=r["incidents"], right=r["right"]) for case, r in cloud["cases"].items()],
        formats=[dict(name=_FORMATS[name], n=r["incidents"], right=r["right"]) for name, r in formats["shapes"].items()],
        public=dict(source="RCAEval", systems=[_ranked(name, d["rows"]) for name, d in public().items()],
                    faults=[_ranked(text, [r for r in together if r["fault"] == fault]) for fault, text in _INJECTED.items() if any(r["fault"] == fault for r in together)],
                    blind=[_blind(" and ".join(first), _together(first)), _blind("Sock Shop, second archive", second_look())]),
        tests_at=tests["at"], tests_passed=tests["passed"], tests_failed=tests["failed"])


TABLES = dict(
    glance=_glance, outside=_outside, outside_faults=lambda: _by_fault(_together(public())), outside_first_look=_outside_first_look,
    outside_second_look=lambda: f"{_by_pair(second_look())}\n\n{_by_fault(second_look())}", outside_limits=_outside_limits,
    headline=_headline, origin=_origin, engine=_engine, wrong=_wrong, stated=_stated,
    with_ledger=lambda: _versions(("First version", "before"), ("Now", "now")), without_ledger=lambda: _versions(("First version", "before_without_ledger"), ("Now", "now_without_ledger")),
    fresh_engine=lambda: _engine("fresh"), fresh=lambda: _versions(("With the ledger", "fresh"), ("Without a ledger", "fresh_without_ledger")).replace("Version", "Run", 1),
    fresh_wrong=lambda: _wrong(("yes", "fresh"), ("no", "fresh_without_ledger")), fresh_groups=_fresh_groups,
    paired=_paired, held=_held, moves=_moves, groups=_groups, switched_off=_switches, chances=_chances, lists=_lists, detection=lambda: _from(_read("detection")) + detection.table(_read("detection")["rows"]), scale=_scale, models=_models, formats=_formats, google=_google, unread=_unread, timing=_timing)


def filled(text: str) -> str:
    """The page with every marked table made anew from the results."""
    for name in re.findall(r"<!-- table (\w+) -->", text):
        text = re.sub(rf"(<!-- table {name} -->\n)(?:.*?\n)??(<!-- end -->)", lambda m, name=name: m.group(1) + "\n" + TABLES[name]() + "\n\n" + m.group(2), text, count=1, flags=re.S)
    return text


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fresh")
    f.add_argument("--seed", type=int, required=True)
    f.add_argument("--n", type=int, default=3, help="incidents per family")
    f.add_argument("--work", type=Path, default=Path("runs/fresh"))
    p = sub.add_parser("run")
    p.add_argument("--seed", type=int, required=True)
    p.add_argument("--n", type=int, default=3, help="incidents per family")
    p.add_argument("--work", type=Path, default=Path("runs/final"))
    p.add_argument("--before", type=Path, help="a checkout of the first version")
    t = sub.add_parser("timing")
    t.add_argument("--work", type=Path, default=Path("runs/final"))
    t.add_argument("--before", type=Path, required=True, help="a checkout of the first version")
    sub.add_parser("tables")
    a = ap.parse_args(argv)
    if a.command == "fresh":
        fresh(a.seed, a.n, a.work)
    elif a.command == "run":
        run(a.seed, a.n, a.work, a.before)
    elif a.command == "timing":
        timing(a.work, a.before)
    else:
        for page in PAGES:
            page.write_text(filled(page.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
        (RESULTS / "summary.json").write_text(json.dumps(summary(), indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
