"""Incidents in which an innocent change moves the number too.

In the older sets only the fault moves the total, so "undoing it changes the number" was enough to convict. Real days are not like that:
a price rises, a new kind of order starts, and a bug lands the same evening. Here every incident has at least one legitimate change that
the ledger already includes. The platform is a third layout of its own: orders, a cleaning query, and a total made of separate lines, so
that edits can be stacked. The ledger is computed from the undamaged data with only the legitimate edits in place.

python -m bench.scenarios.movers --family stacked_edits --seed 1 --out runs/movers
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

import duckdb

from .forge import _load, _name, _t

LAST = date(2026, 12, 21)
DAYS = [(LAST - timedelta(days=i)).isoformat() for i in range(8, -1, -1)]
BAD, EVE = DAYS[-1], DAYS[-2]

FAULTY = [
    ("total", "  - c.{discount}", None, "Simplify the total expression"),
    ("total", "  + c.{tax}", "  + c.{tax} + c.{tax}", "Refactor tax handling"),
    ("total", "  + c.{gross} * f.{pct} / 100.0", "  + c.{gross} * f.{pct} / 10.0", "Tidy up fee arithmetic"),
    ("clean", "WHERE o.{state} = 'paid'", "WHERE o.{state} IN ('paid', 'refunded')", "Broaden the state filter"),
    ("clean", "  o.{gross} AS {gross},", "  o.{gross} - o.{tax} AS {gross},", "Align gross with the export format"),
    ("total", "WHERE s.{open}", "WHERE s.{open} AND s.{since} >= '2015-01-01'", "Skip stores without a complete record"),
]
LEGITIMATE = [
    ("total", "  c.{gross}", "  c.{gross} * 1.04", "Price list 2027 applies from today: plus 4 percent"),
    ("total", "  + c.{tax}", "  + c.{tax} * 1.25", "New regional tax rate from today"),
    ("total", "  - c.{discount}", "  - c.{discount} * 0.4", "Winter discount ends, member discount stays"),
    ("clean", "WHERE o.{state} = 'paid'", "WHERE o.{state} IN ('paid', 'preauthorised')", "Bill pre-authorised orders as agreed with finance"),
    ("total", "  + c.{gross} * f.{pct} / 100.0", "  + c.{gross} * (f.{pct} + 3) / 100.0", "Service fee rises by three points"),
]
HARMLESS = ["Document the {} column", "Note the owner of {}", "Explain {} for new joiners", "Mark {} as reviewed"]


@dataclass
class Plan:
    """What goes wrong and what changes for good reasons."""

    faults: int = 0             # wrong query edits
    legit: int = 0              # legitimate query edits
    harmless: int = 1           # edits that change nothing
    data_fault: str | None = None
    new_kind: bool = False      # a legitimate new kind of order starts on the day
    opposite: bool = False      # the wrong edits pull in opposite directions
    twin: bool = False          # the same wrong filter in two steps, so undoing one of them changes nothing
    late: bool = False          # the report was built before the last rows had arrived
    unrepeatable: str | None = None
    real_incident: bool = True
    tags: list[str] = field(default_factory=list)


FAMILIES = {
    "bad_edit+legit_edit": Plan(faults=1, legit=1),
    "bad_edit+new_kind": Plan(faults=1, new_kind=True),
    "timeout+legit_edit": Plan(legit=1, data_fault="timeout"),
    "timeout+new_kind": Plan(new_kind=True, data_fault="timeout"),
    "duplicates+legit_edit": Plan(legit=1, data_fault="duplicates"),
    "duplicates+new_kind": Plan(new_kind=True, data_fault="duplicates"),
    "silent_loss+legit_edit": Plan(legit=1, data_fault="silent_loss"),
    "wrong_unit+legit_edit": Plan(legit=1, data_fault="wrong_unit"),
    "stacked_edits": Plan(faults=1, legit=2, harmless=13),
    "long_stack": Plan(faults=2, legit=2, harmless=44),
    "two_bad_edits+legit_edit": Plan(faults=2, legit=1),
    "opposite_edits": Plan(faults=2, opposite=True),
    "bad_edit+duplicates": Plan(faults=1, data_fault="duplicates"),
    "twin_edits": Plan(faults=2, twin=True),
    "late_load+legit_edit": Plan(legit=1, late=True),
    "unrepeatable_query": Plan(faults=1, unrepeatable="sample"),
    "legit_edit_only": Plan(legit=1, real_incident=False),
    "new_kind_only": Plan(new_kind=True, real_incident=False),
}
# Added after the first comparisons. Kept apart, so that a seed used before still builds the same incidents.
LATER = {
    "unit_of_one_kind": Plan(data_fault="unit_of_one_kind"),
    "unit_of_one_kind+legit_edit": Plan(legit=1, data_fault="unit_of_one_kind"),
}


class _World:
    """Names, tables and queries of one randomly named platform."""

    def __init__(self, rng: random.Random) -> None:
        used: set[str] = set()
        self.rng = rng
        self.t = {k: _name(rng, used) for k in ("raw", "clean", "stores", "fees", "total")}
        self.c = {k: _name(rng, used) for k in ("id", "day", "store", "kind", "gross", "discount", "tax", "state", "pct", "open", "since", "sum")}
        self.j = {k: _name(rng, used) for k in ("load", "clean", "stores", "fees", "total", "publish", "side")}
        self.side = f"{_name(rng, used)}_returns"
        self.kinds = rng.sample(["pickup", "standard", "bulk", "gift", "locker"], 3)
        self.new = rng.choice(["express", "sameday", "drone"])

    def text(self, line: str) -> str:
        return line.format(**self.c, **{f"t_{k}": v for k, v in self.t.items()})

    def queries(self) -> dict[str, list[str]]:
        clean = ["SELECT o.{id} AS {id}, o.{day} AS {day}, o.{store} AS {store}, o.{kind} AS {kind},", "  o.{gross} AS {gross},", "  o.{discount} AS {discount},",
                 "  o.{tax} AS {tax}", "FROM {t_raw} o", "WHERE o.{state} = 'paid'"]
        total = ["SELECT c.{day} AS {day}, ROUND(SUM(", "  c.{gross}", "  - c.{discount}", "  + c.{tax}", "  + c.{gross} * f.{pct} / 100.0", "), 2) AS {sum}",
                 "FROM {t_clean} c", "JOIN {t_stores} s ON s.{store} = c.{store}", "JOIN {t_fees} f ON f.{kind} = c.{kind}", "WHERE s.{open}", "GROUP BY 1"]
        return {"clean": [self.text(line) for line in clean], "total": [self.text(line) for line in total]}

    def orders(self, new_kind: float) -> list[list]:
        rng, rows = self.rng, []
        for day in DAYS:
            for _ in range(round(260 * rng.gauss(1, 0.05))):
                kind = self.new if day == BAD and rng.random() < new_kind else rng.choice(self.kinds)
                gross = round(rng.lognormvariate(3.4, 0.5), 2)
                state = rng.choices(["paid", "refunded", "preauthorised", "cancelled"], [82, 8, 6, 4])[0]
                rows.append([len(rows) + 1, day, rng.randint(1, 24), kind, gross, round(gross * rng.uniform(0, 0.25), 2), round(gross * 0.18, 2), state])
        return rows

    def dimensions(self) -> tuple[list[list], list[list]]:
        rng = self.rng
        stores = [[i, rng.random() > 0.08, f"{rng.randint(2008, 2022)}-0{rng.randint(1, 9)}-15"] for i in range(1, 25)]
        return stores, [[k, round(rng.uniform(2, 9), 1)] for k in [*self.kinds, self.new]]


def _edit(lines: list[str], old: str, new: str | None) -> list[str]:
    at = lines.index(old)
    return lines[:at] + ([] if new is None else [new]) + lines[at + 1:]


def _totals(world: _World, raw: list[list], stores: list[list], fees: list[list], queries: dict[str, list[str]]) -> dict[str, float]:
    with duckdb.connect() as con:
        _tables(con, world, raw, stores, fees)
        con.execute(f"CREATE TABLE {world.t['clean']} AS " + "\n".join(queries["clean"]))
        return {str(d): float(v) for d, v in con.execute("\n".join(queries["total"])).fetchall()}


def _tables(con, w: _World, raw: list[list], stores: list[list], fees: list[list]) -> None:
    c = w.c
    con.execute(f"CREATE TABLE {w.t['raw']} ({c['id']} INTEGER, {c['day']} DATE, {c['store']} INTEGER, {c['kind']} VARCHAR, {c['gross']} DOUBLE, "
                f"{c['discount']} DOUBLE, {c['tax']} DOUBLE, {c['state']} VARCHAR)")
    con.execute(f"CREATE TABLE {w.t['stores']} ({c['store']} INTEGER, {c['open']} BOOLEAN, {c['since']} VARCHAR)")
    con.execute(f"CREATE TABLE {w.t['fees']} ({c['kind']} VARCHAR, {c['pct']} DOUBLE)")
    for name, rows in ((w.t["raw"], raw), (w.t["stores"], stores), (w.t["fees"], fees)):
        _load(con, name, rows)


def build(out: Path, seed: int, family: str, fixed: bool = False) -> dict:
    """One evidence folder, and the answer key beside it. Key: cause, also (a second fault), innocent (legitimate changes that move the number).
    fixed: the same platform as it would be exported after a correct fix."""
    rng, plan, out = random.Random(f"{family}/{seed}"), {**FAMILIES, **LATER}[family], Path(out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    w = _World(rng)
    good_raw, (stores, fees) = w.orders(rng.uniform(0.08, 0.2) if plan.new_kind else 0), w.dimensions()
    before = w.queries()
    published = _totals(w, good_raw, stores, fees, before)
    key: dict = dict(type="incident" if plan.real_incident else "false_alarm", family=family, seed=seed, cause=None, also=None, innocent=[], decoys=[])
    faults: list[str] = []
    changes: list[dict] = []

    def change(kind: str, target: str, summary: str, at: str, **more) -> str:
        cid = f"c{len(changes) + 1}-{rng.randint(100, 999)}"
        changes.append(dict(id=cid, at=at, kind=kind, target=target, summary=summary, **more))
        return f"change:{cid}"

    now, truth = _apply_edits(w, plan, before, change, faults, key)
    raw, status = _damage(w, plan, good_raw, change, faults)
    if plan.new_kind:
        key["innocent"].append(change("data_source", w.t["raw"], f"{w.new} orders start today", _t(EVE, 17, 30)))
    key["decoys"].append(change("config", w.j["publish"], "Dashboard cache ttl 300 -> 600", _t(EVE, 12, 5), before="300", after="600"))
    key["decoys"].append(change("deploy", w.j["side"], "Bump the logging library", _t(EVE, 15, 40)))
    key["cause"], key["also"] = (faults + [None, None])[:2]

    ledger = {d: v for d, v in published.items() if d != BAD} | {BAD: _totals(w, good_raw, stores, fees, truth)[BAD]}
    if plan.unrepeatable:
        now = {**now, "total": [f"{line} AND random() >= 0.0" if line.startswith(w.text("WHERE s.{open}")) else line for line in now["total"]]}
    if fixed:
        raw, now, status = good_raw, truth, ("SUCCESS", "")
    seen = raw
    if plan.late and not fixed:
        faults.append(f"job:{w.j['load']}")
        key["cause"], waiting = faults[0], {r[0] for r in rng.sample([r for r in raw if r[1] == BAD], round(rng.uniform(40, 120)))}
        seen = [r for r in raw if r[0] not in waiting]
    observed = _totals(w, seen, stores, fees, now)[BAD]
    _write(out, w, raw, stores, fees, now, {**published, BAD: observed}, ledger, changes, status, plan, rng, seen)
    (out.parent / f"{out.name}.key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    return key


def _apply_edits(w: _World, plan: Plan, before: dict, change, faults: list[str], key: dict) -> tuple[dict, dict]:
    """Stack the edits in random order. Returns the queries that run now, and the ones finance would agree with."""
    rng, now, truth = w.rng, {k: list(v) for k, v in before.items()}, {k: list(v) for k, v in before.items()}
    twins = [("clean", "WHERE o.{state} = 'paid'", f"WHERE o.{{state}} = 'paid' AND o.{{kind}} <> '{w.kinds[0]}'", "Leave the pilot orders out of the staging table"),
             ("total", "WHERE s.{open}", f"WHERE s.{{open}} AND c.{{kind}} <> '{w.kinds[0]}'", "Report without pilot orders")]
    wrong = twins if plan.twin else [FAULTY[1], FAULTY[4]] if plan.opposite else rng.sample(FAULTY, plan.faults)
    taken = {(job, old) for job, old, *_ in wrong}
    right = rng.sample([e for e in LEGITIMATE if (e[0], e[1]) not in taken], plan.legit)
    todo = [("fault", e) for e in wrong] + [("legit", e) for e in right] + [("harmless", None)] * plan.harmless
    rng.shuffle(todo)
    for n, (what, e) in enumerate(todo):
        at = _t(EVE, *divmod(8 * 60 + n * 13 * 60 // len(todo), 60))
        if what == "harmless":
            job, column = rng.choice(["clean", "total"]), rng.choice(["gross", "tax", "discount", "kind", "store"])
            note = f"-- {rng.choice(HARMLESS).format(w.c[column])} ({n})"
            spot = rng.randint(0, 1) * len(now[job])
            after, summary = now[job][:spot] + [note] + now[job][spot:], "Comment only: " + rng.choice(HARMLESS).format("a")
            truth[job] = truth[job] + [note]
        else:
            job, old, new, summary = e
            old, new = w.text(old), None if new is None else w.text(new)
            after = _edit(now[job], old, new)
            if what == "legit":
                truth[job] = _edit(truth[job], old, new)
        cid = change("sql", w.j[job], summary, at, before="\n".join(now[job]), after="\n".join(after), file=f"models/{w.j[job]}.sql")
        now[job] = after
        faults.append(cid) if what == "fault" else key["innocent" if what == "legit" else "decoys"].append(cid)
    return now, truth


def _damage(w: _World, plan: Plan, good: list[list], change, faults: list[str]) -> tuple[list[list], tuple[str, str]]:
    """Damage the day's raw rows. Returns them and the load job's (status, error)."""
    rng, day, rest = w.rng, [r for r in good if r[1] == BAD], [r for r in good if r[1] != BAD]
    if plan.data_fault == "timeout":
        faults.append(change("config", w.j["load"], "timeout_seconds 900 -> 120", _t(EVE, 20, 15), before="900", after="120"))
        return rest + rng.sample(day, round(len(day) * rng.uniform(0.35, 0.8))), ("FAILED", "load stopped: timeout_seconds exceeded after 120 s")
    if plan.data_fault == "duplicates":
        faults.append(change("deploy", w.j["load"], "Loader 3.0: several workers write in parallel", _t(EVE, 21, 10)))
        return good + rng.sample(day, round(len(day) * rng.uniform(0.12, 0.35))), ("SUCCESS", "")
    if plan.data_fault == "silent_loss":
        faults.append(f"job:{w.j['load']}")
        return rest + rng.sample(day, round(len(day) * rng.uniform(0.45, 0.8))), ("SUCCESS", "")
    if plan.data_fault == "wrong_unit":
        faults.append(change("data_source", w.t["raw"], f"Partner feed for {w.new} orders switched on", _t(EVE, 18, 45)))
        hit = set(rng.sample(range(len(day)), round(len(day) * rng.uniform(0.05, 0.15))))
        return rest + [[*r[:3], w.new, r[4] * 100, r[5] * 100, r[6] * 100, r[7]] if i in hit else r for i, r in enumerate(day)], ("SUCCESS", "")
    if plan.data_fault == "unit_of_one_kind":
        faults.append(f"job:{w.j['load']}")
        kind, factor = rng.choice(w.kinds), rng.choice([100, 1000])
        return rest + [[*r[:4], *(v * factor for v in r[4:7]), r[7]] if r[3] == kind else r for r in day], ("SUCCESS", "")
    return good, ("SUCCESS", "")


def _write(out: Path, w: _World, raw, stores, fees, now: dict, published: dict, ledger: dict, changes: list[dict], status, plan: Plan, rng, seen: list[list]) -> None:
    """seen: the raw rows that were there when the queries ran. It differs from raw only when the load came late."""
    t, c, j = w.t, w.c, w.j
    jobs = {j["load"]: dict(inputs=[], outputs=[t["raw"]]), j["stores"]: dict(inputs=[], outputs=[t["stores"]]), j["fees"]: dict(inputs=[], outputs=[t["fees"]]),
            j["clean"]: dict(inputs=[t["raw"]], outputs=[t["clean"]]), j["total"]: dict(inputs=[t["clean"], t["stores"], t["fees"]], outputs=[t["total"]]),
            j["publish"]: dict(inputs=[t["total"]], outputs=["dashboard:daily_total"], deadline="04:00"), j["side"]: dict(inputs=[], outputs=[w.side])}
    jobs = {name: dict(region="europe-west4", account="sa-orders", api=None, **meta) for name, meta in jobs.items()}
    runs = [dict(job=name, day=d, status=status[0] if d == BAD and name == j["load"] else "SUCCESS", start=_t(d, 1 + i // 3, 7 * i % 60),
                 error=status[1] if d == BAD and name == j["load"] else "")
            for d in DAYS for i, name in enumerate([j["load"], j["stores"], j["fees"], j["clean"], j["total"], j["publish"], j["side"]])]
    if seen is not raw:
        next(r for r in runs if r["day"] == BAD and r["job"] == j["load"])["start"] = _t(BAD, 4, 12)
    logs = [dict(ts=r["start"], node=r["job"], level="ERROR" if r["error"] else "INFO", msg=r["error"] or f"{r['job']} finished") for r in runs]
    with duckdb.connect(str(out / "snapshot.duckdb")) as con:
        _tables(con, w, seen, stores, fees)
        con.execute(f"CREATE TABLE {t['clean']} AS " + "\n".join(now["clean"]))
        if seen is not raw:
            con.execute(f"DELETE FROM {t['raw']}")
            _load(con, t["raw"], raw)
        con.execute(f"CREATE TABLE {t['total']} ({c['day']} DATE, {c['sum']} DOUBLE)")
        _load(con, t["total"], [[d, v] for d, v in sorted(published.items())])
        metrics = {t["raw"]: _metrics(con, t["raw"], c, True), t["clean"]: _metrics(con, t["clean"], c, True), t["total"]: _metrics(con, t["total"], {**c, "gross": c["sum"]}, False)}
        metrics |= {name: {d: dict(rows=len(rows)) for d in DAYS} for name, rows in ((t["stores"], stores), (t["fees"], fees))}
    metrics[w.side] = {d: dict(rows=rng.randint(95, 105)) for d in DAYS}
    alert = dict(id=f"ALR-{rng.randint(1000, 9999)}", fired_at=_t(BAD, 4, 30), node=j["publish"], metric="dashboard:daily_total", day=BAD, observed=published[BAD],
                 expected=ledger[BAD], expected_from="settlement ledger", kind="value_mismatch" if plan.real_incident else "unusual_level")
    files = {"alert": alert, "jobs": jobs, "runs": runs, "changes": changes, "metrics": metrics, "ledger": ledger, "past_incidents": [],
             "sql": {j["clean"]: "\n".join(now["clean"]), j["total"]: "\n".join(now["total"])}}
    for name, value in files.items():
        (out / f"{name}.json").write_text(json.dumps(value, indent=1), encoding="utf-8")
    (out / "logs.jsonl").write_text("\n".join(json.dumps(x) for x in logs), encoding="utf-8")


def _metrics(con, table: str, c: dict, kinds: bool) -> dict:
    extra = f", list_sort(list(DISTINCT {c['kind']})), 1 - COUNT(DISTINCT {c['id']}) / COUNT(*)" if kinds else ""
    rows = con.execute(f"SELECT CAST({c['day']} AS VARCHAR), COUNT(*), AVG({c['gross']}){extra} FROM {table} GROUP BY 1").fetchall()
    return {r[0]: dict(rows=r[1], mean=round(r[2], 4), **(dict(cats=r[3], dup_share=round(r[4], 4)) if kinds else {})) for r in rows}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--family", choices=FAMILIES, required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    print(json.dumps(build(a.out / f"{a.family}_{a.seed}", a.seed, a.family), indent=1))
