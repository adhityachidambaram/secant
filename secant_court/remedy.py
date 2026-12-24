"""Level 2: what a person could do about it. One step per proven cause, the root first, then the rebuild of the damaged day.

Nothing here writes to the platform: every plan is labelled PROPOSED_NOT_APPLIED. A query patch takes out only the faulty edit, keeps every
later one, and is replayed on the read-only copy. Each step names its reverse, and the risk level is counted from stated reasons."""
from __future__ import annotations

import difflib
import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from .books import BOOKS
from .bundle import Bundle
from .case import SUPPORTS
from .edits import chain_to, undo_edit
from .health import abnormal
from .repair import RESTORED
from .replay import rebuild
from .say import listed, name as called
from .undo import sql_edits
from .verify import SHARE, independent, plan_checks

LABEL = "PROPOSED, NOT APPLIED"
WIDE_REACH = 3
WORTHWHILE = 15
ONLY_USUAL = "there is no ledger, so this only shows that the number is back at its usual level"
ONLY_BUILDS = "there is no ledger, so this only shows that the report can be built again"
_MOVES_DATA = {"data correction", "restore"}
AGAIN = "Nothing to take back: a rerun replaces the day's rows."


@dataclass
class Step:
    cause: str
    kind: str
    action: str
    reverse: str
    patch: str | None = None
    file: str | None = None
    commit: str | None = None


def recommend(bundle_path: str | Path, pkg: dict) -> dict:
    with Bundle(bundle_path) as b:
        return _seal(_plan(b, pkg))


def _plan(b: Bundle, pkg: dict) -> dict:
    root, book = pkg.get("root"), BOOKS.for_domain(pkg.get("domain"))
    rec = dict(status="PROPOSED_NOT_APPLIED", cause=root, domain=pkg.get("domain"), fix_types_allowed=book.fixes if book else ["escalate"],
               impacted=pkg.get("blast_radius", []), only_if=None, steps=[], keeps=[], alternatives=[], risks=[], risk=None, checks=[], file=None, commit=None, patch=None)
    if pkg.get("verdict") == "FALSE_ALARM":
        return rec | dict(fix_type="none", summary="No change: the number agrees with the ledger.", validation="The ledger check already passed.",
                          rollback="Nothing applied, so nothing to take back.")
    only_if = _only_if(pkg) if root and pkg.get("band") == "LOW" else None
    if not root or (pkg.get("band") == "LOW" and not only_if):
        asks = [c["check"] for c in pkg.get("next_checks") or []] or pkg.get("missing_evidence") or ["more logs, or a snapshot of the tables"]
        return rec | dict(fix_type="escalate", summary="The evidence does not settle the cause, so no fix is proposed. Answer the open questions first.",
                          validation=f"Check again once this is known: {'; '.join(asks)}", rollback="Nothing applied, so nothing to take back.",
                          alternatives=[dict(fix_type="wait", why="if a provider degradation is recovering by itself")])
    patched: dict[str, str] = {}
    causes = pkg.get("causes") or needed_causes(pkg)
    steps = [s for cause in causes if (s := _step(b, pkg, cause, patched))]
    first = steps[0]
    validation = _replayed(b, pkg, patched, causes)
    rerun = [j for j in pkg.get("rebuild", []) if j in b.jobs]
    if rerun and first.kind != "escalate":
        steps.append(Step(root, "backfill", f"Then rebuild {b.alert['day']} in this order: {', '.join(rerun)}.", "The earlier build of the day stays in the backup until the checks pass."))
    rec |= dict(only_if=only_if, fix_type=first.kind, summary=first.action, file=first.file, commit=first.commit, patch="\n".join(s.patch for s in steps if s.patch) or None,
                steps=[asdict(s) for s in steps], keeps=_kept(b, pkg, patched), rollback=" ".join(s.reverse for s in steps),
                validation=validation or (book.validate_with if book else "a person checks"), checks=plan_checks(b, pkg))
    rec["risk"] = _risk(pkg, rec, steps, validation, causes)
    rec["risks"] = [f"Rebuilt after the fix: {listed(rec['impacted']) or 'nothing downstream'}.", *rec["risk"]["reasons"]]
    rec["alternatives"] = _alternatives(first)
    return rec


def _only_if(pkg: dict) -> str | None:
    """Undoing one change alone brings the usual number back, and no ledger says which number is right. The plan is prepared, on a condition that
    only the owner of the change can confirm."""
    repair, reference, root = pkg.get("repair") or {}, pkg.get("reference") or {}, pkg["root"]
    alone = root.startswith("change:") and repair.get("exact") and repair.get("members") == [root]
    if independent(pkg) or not alone or repair.get("value") is None or abs(repair["value"] - reference["value"]) > reference["within"] * abs(reference["value"]):
        return None
    return f"Only if {root} was not meant to move the number. There is no ledger, so the copy shows what moved it, not which number is right."


def needed_causes(pkg: dict) -> list[str]:
    """The proven causes, then whatever else the repair that restores the ledger cannot do without."""
    restored = (pkg.get("repair") or {}).get("status") == RESTORED
    needed = (pkg.get("attribution") or {}).get("contributions") or {} if restored else {}
    return [pkg["root"], *pkg.get("others_confirmed", []), *(c for c in pkg.get("others_plausible", []) if c in needed)]


def _exact_repair(tests: dict) -> str | None:
    """How the copy repaired the rows a job wrote. Healthy days standing in for a bad one are a measurement, never advice."""
    outcome, why = tests.get("T8", ("", ""))
    how = why.split(", the total moves")[0].split(", together")[0].removeprefix("with ")
    return how if outcome == SUPPORTS and why.startswith("with ") and " as on " not in how else None


def _step(b: Bundle, pkg: dict, cause: str, patched: dict[str, str]) -> Step | None:
    kind, _, name = cause.partition(":")
    if kind == "change":
        change = next((c for c in b.changes if c["id"] == name), None)
        return _undo_change(b, pkg, cause, change, patched) if change else None
    if kind == "rule":
        return Step(cause, "code", f"Compute the metric with {name}: {pkg['suspects'][cause]['summary']}.", "Take the replacement out again.")
    if kind == "job":
        if "T9" in pkg["suspects"][cause]["tests"]:
            return Step(cause, "config", f"Let {name} finish before its table is read: {pkg['suspects'][cause]['tests']['T9'][1]}.", "Remove the wait again.")
        if (how := _exact_repair(pkg["suspects"][cause]["tests"])) and (written := [t for t in b.jobs[name]["outputs"] if t in b.tables()]):
            return Step(cause, "data correction", f"The day's rows of {written[0]} are damaged. Ask for a corrected delivery and run {name} again, or repair them the way the copy did: {how}.",
                        "Put the rows back from the restore point.")
        if any(r["job"] == name and r["day"] == b.alert["day"] and r["status"] != "SUCCESS" for r in b.runs):
            return Step(cause, "config", f"Correct what stopped {name}, as its error says, then run it again.", AGAIN)
        odd = next(((t, why) for t in b.jobs.get(name, {}).get("outputs", []) if (why := abnormal(b, t, b.alert["day"]))), None)
        what = f"the day's rows of {odd[0]} are unlike other days ({odd[1]})" if odd else "what it wrote that day is wrong"
        return Step(cause, "data correction", f"Ask whoever feeds {name} what was different: {what}. Get a corrected delivery and run {name} again.", AGAIN)
    return Step(cause, "wait", f"Wait for {called(cause)} to recover, then run the affected jobs again.", "Nothing to take back.")


def _undo_change(b: Bundle, pkg: dict, cause: str, c: dict, patched: dict[str, str]) -> Step:
    kind, target, about, where = c["kind"], c["target"], f"{c['id']}, \"{c['summary']}\",", dict(file=c.get("file"), commit=c.get("commit"))
    if kind == "sql" and c.get("before") and c.get("after"):
        job = next((j for j, edits in sql_edits(b).items() if any(e["id"] == c["id"] for e in edits)), target)
        now = patched.get(job, b.sql.get(job, c["after"]))
        text = undo_edit(now, c["before"], c["after"])
        patched[job] = c["before"] if text is None else text
        beyond = "" if text is not None else " Later edits of the same lines go with it, so review them."
        return Step(cause, "code", f"Take change {about} out of the query of {job}.{beyond}", "Apply the current query again.",
                    patch=_diff(now, patched[job], c.get("file") or f"{job}.sql"), **where)
    if kind == "config" and c.get("before") is not None and c.get("after") is not None:
        return Step(cause, "config", f"Set {target} back from {c['after']} to {c['before']}.", f"Set it to {c['after']} again.",
                    patch=_diff(f"{target}: {c['after']}\n", f"{target}: {c['before']}\n", c.get("file") or "config.yaml"), **where)
    if kind == "permission":
        return Step(cause, "permission", f"Give back the read access that change {about} removed, limited to the one object.", "Remove the access again.", **where)
    if kind == "data_source":
        shown = pkg["suspects"][cause]["tests"].get("T5", ("", ""))[1]
        return Step(cause, "data correction", f"Set the odd rows of {target} aside and ask the sender for a corrected delivery.{f' On the copy, {shown}.' if shown else ''}",
                    "Put the rows back from the restore point.", **where)
    if kind == "script":
        return Step(cause, "restore", f"Restore from backup what change {about} removed or altered, and stop it from running again.", "Restore the state from before this step.", **where)
    if kind in ("deploy", "schema", "config"):
        return Step(cause, "config" if kind == "config" else "code", f"Go back to the version of {target} from before change {about[:-1]}.", "Roll forward once a fix is reviewed.", **where)
    return Step(cause, "escalate", f"Hand change {about} to the team that owns {target}, with this package.", "Nothing applied.", **where)


def _replayed(b: Bundle, pkg: dict, patched: dict[str, str], causes: list[str]) -> dict | None:
    """The patched queries, run on the read-only copy; with rows to repair, the replay that repaired them. None when nothing was tried."""
    a, ref, repair = b.alert, pkg.get("reference") or {}, pkg.get("repair") or {}
    target, within, observed, unheld = ref.get("value"), ref.get("within") or SHARE, a.get("observed"), None if independent(pkg) else ONLY_USUAL
    together, rows_too = pkg.get("attribution") or {}, any(m not in pkg["suspects"] for m in repair.get("members") or [])
    if observed is None and unheld:
        unheld = ONLY_BUILDS
    if rows_too and together.get("within_tolerance") and set(together.get("contributions") or {}) <= set(causes):
        return dict(method=f"{'patched queries and repaired rows together' if patched else 'repaired rows'}, on the read-only copy", result=together["with_all_undone"], reference=target,
                    gap_closed_pct=round(together["explained_pct"]), passes=bool(together["exact"]), why=unheld if together["exact"] else "the repaired rows are an estimate")
    if observed is None and rows_too and repair.get("exact") and repair.get("status") == RESTORED and len(repair["members"]) == len(causes) == 1:
        return dict(method="repaired rows, on the read-only copy", result=repair["value"], reference=target, gap_closed_pct=None, passes=True, why=unheld)
    if not patched:
        return None
    value, err = rebuild(b, a["day"], patched)
    if err or value is None or not target:
        return dict(method="patched query replayed on the read-only copy", result=None, reference=target, gap_closed_pct=None, passes=False, why=err or "no total for the day")
    off = abs(value - target)
    closed = None if observed is None or observed == target else round(100 * (1 - off / abs(target - observed)))
    passes = unheld == ONLY_BUILDS or off / abs(target) < within or (len(pkg.get("others_confirmed", [])) > 0 and closed is not None and closed >= WORTHWHILE)
    return dict(method="patched query replayed on the read-only copy", result=round(value, 2), reference=target, gap_closed_pct=closed,
                passes=passes, why=unheld if passes else None)


def _kept(b: Bundle, pkg: dict, patched: dict[str, str]) -> list[str]:
    """Other edits of the same queries that the patch leaves in place, so a rollback does not undo a colleague's work."""
    guilty = {pkg.get("root"), *pkg.get("others_confirmed", [])}
    return [f"change:{e['id']}" for job, edits in sql_edits(b).items() if job in patched for e in chain_to(b.sql[job], edits)
            if f"change:{e['id']}" not in guilty and undo_edit(patched[job], e["before"], e["after"]) is not None]


def _risk(pkg: dict, rec: dict, steps: list[Step], validation: dict | None, causes: list[str]) -> dict:
    reasons, repair = [], pkg.get("repair") or {}
    if pkg.get("band") != "HIGH":
        reasons.append("The cause is only a lead." if pkg.get("band") == "LOW" else "The cause is likely, not proven.")
    if any(s.kind in _MOVES_DATA for s in steps):
        reasons.append("Rows are moved, so a restore point is needed first.")
    if any(s.kind == "permission" for s in steps):
        reasons.append("Access gets wider; the owner of the access review must agree.")
    if len(rec["impacted"]) > WIDE_REACH:
        reasons.append(f"{len(rec['impacted'])} jobs and reports downstream are rebuilt.")
    if repair.get("status") in ("partial", "ambiguous") or set(pkg.get("others_plausible") or []) - set(causes):
        reasons.append("Another cause is still open, so this may not be the whole fix.")
    if not (validation or {}).get("passes"):
        reasons.append("The result could not be shown on a copy beforehand.")
    if steps[0].kind not in rec["fix_types_allowed"]:
        reasons.append("The playbook for this class does not list this kind of fix.")
    return dict(level="LOW" if len(reasons) < 2 else "MEDIUM" if len(reasons) < 4 else "HIGH", score=len(reasons), reasons=reasons)


def _alternatives(first: Step) -> list[dict]:
    if first.kind == "wait":
        return [dict(fix_type="escalate", why="if the provider reports no recovery")]
    if first.kind == "data correction":
        return [dict(fix_type="escalate", why="the sender owns the feed")]
    return [dict(fix_type="wait", why="keep the report withdrawn until the owner has reviewed the step")]


def _diff(before: str, after: str, path: str) -> str:
    lines = [(t if t.endswith("\n") else t + "\n").splitlines(True) for t in (before or "", after or "")]
    return "".join(difflib.unified_diff(*lines, fromfile=f"a/{path}", tofile=f"b/{path} ({LABEL})"))


def _seal(rec: dict) -> dict:
    rec["plan_hash"] = hashlib.sha256(json.dumps(rec, sort_keys=True, default=str).encode()).hexdigest()[:16]
    return rec
