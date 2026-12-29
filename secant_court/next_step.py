"""What to look at next, best question first.

A question is worth the uncertainty it removes, in bits: 1 bit halves the open possibilities, 0 bits tells nothing new. The beliefs come from
the replayed worlds (repair.py), or from counting the suspects that are still open. Every check is a reading, never a change."""
from __future__ import annotations

from math import log2

from .case import NOT_TESTABLE, SUPPORTS, Case, Suspect
from .repair import CLEAR, CONVICT, acts_on
from .say import num

AT_MOST = 4
OLD = 0.05  # chance that a change does harm only after the jobs ran normally with it


def bits(p: float) -> float:
    """Uncertainty of a yes-or-no question that is answered yes with probability p."""
    return 0.0 if p <= 0 or p >= 1 else -(p * log2(p) + (1 - p) * log2(1 - p))


def uncertainty(case: Case) -> float | None:
    """How open the choice between the possible worlds still is, in bits."""
    return round(-sum(w * log2(w) for w in case.worlds.belief.values() if w > 0), 2) if case.worlds else None


def next_checks(case: Case, root: Suspect | None, settled: bool) -> list[dict]:
    found = _open_worlds(case) + _open_places(case) + _outside_the_map(case) + _between_services(case)
    if not settled:
        found += _missing_reference(case) + ([] if _placed(case) else _unmeasured_tables(case))
    best: dict[str, dict] = {}
    for check in sorted(found, key=lambda c: -c["bits"]):
        best.setdefault(check["check"], check)
    return list(best.values())[:AT_MOST]


def _check(check: str, p: float, yes: str, no: str) -> dict:
    return dict(check=check, if_yes=yes, if_no=no, bits=round(bits(p), 2))


def _placed(case: Case) -> bool:
    """The replays already show where the fault entered."""
    return bool(case.worlds and case.worlds.best and case.worlds.restores(case.worlds.best))


def _open_worlds(case: Case) -> list[dict]:
    """A change or a table whose guilt the replays leave open."""
    if not case.worlds:
        return []
    out = []
    for key in case.worlds.loud:
        p, s = case.worlds.support(key), case.suspects.get(key)
        moved = case.repair.amounts.get(key)
        if s and moved is not None and p > CLEAR and not case.has_ledger:
            out.append(_check(f"Was {key} ({s.summary}) meant to move the report by {num(moved)}? Its owner knows.", min(p, 0.5),
                              f"{key} is cleared, and the number may be right as it is", f"{key} is a fault, and taking it out is the fix"))
            continue
        if not CLEAR < p < CONVICT:
            continue
        worth = "" if moved is None else f" and it is worth {moved}"
        if s:
            out.append(_check(f"Does the {case.truth} already include {key} ({s.summary})? Its owner or finance knows.", p,
                              f"{key} is legitimate and is cleared", f"{key} is a fault{worth}"))
        else:
            out.append(_check(f"How many rows did the source hold for {case.day}, compared with {key} on the copy?", p,
                              f"the same: {key} is complete and is cleared", f"more: {key} lost rows{worth}"))
    return out


def _between_services(case: Case) -> list[dict]:
    """Two or three services are left. Requests that pass one of them and not the other tell them apart."""
    out = []
    for (first, much), (other, less) in zip(case.places[:1] * 2, case.places[1:3]):
        out.append(_check(f"Look at requests that reach {first} without passing {other}: do they fail or take long as well?", much / (much + less) if much + less > 0 else 0.5,  # review W1: two places with share 0
                         
                          f"{first} holds the fault and {other} only suffers from it", f"{other} is the better suspect: look at its own work first"))
    return out


def _open_places(case: Case) -> list[dict]:
    """The damaged table is known, but not what damaged it."""
    out = []
    for table in case.options:
        near = [s for s in case.by_verdict("PLAUSIBLE", "CONFIRMED") if s.kind == "change" and s.says("T8") == SUPPORTS and table in acts_on(case, s)]
        for s in near if not any(o.has_mechanism for o in near) else []:
            job = next((j for j in case.target_jobs(s)), s.target)
            out.append(_check(f"Compare isolated runs of {job} for {case.day} with identical inputs and all other changes held fixed. Does removing only {s.id} restore the row count, distinct keys and totals of {table} against a trusted export?", 1 / (len(near) + 1),
                              f"The comparison supports {s.id} as a contributor. Retain the input snapshot and both outputs for review.", "Keep the cause open. Check upstream inputs and combinations of changes"))
    return out


def _outside_the_map(case: Case) -> list[dict]:
    """What changed since the failing jobs last ran normally is asked about first. The answer goes into used_by.json, and Secant weighs the change like any other."""
    lost = case.by_verdict("UNPLACED")
    new = [s for s in lost if not s.fine_since]
    return [_check(f"Does anything on the path to {case.node} use {s.target}?", 1 / (len(new) + 1) if s in new else OLD, f"{s.id} can be tested like the others",
                   f"{s.id} is cleared") for s in lost]


def _missing_reference(case: Case) -> list[dict]:
    if case.has_ledger or not case.worlds:
        return []
    left = uncertainty(case) or 0.0
    return [dict(check=f"Get an independent total for {case.day}, for instance from settlement or finance.", if_yes="every replay can be judged against it",
                 if_no="the cause can be shown, but not at HIGH", bits=left)]


def _unmeasured_tables(case: Case) -> list[dict]:
    wrote = {r["job"] for r in case.b.runs if r["day"] == case.day and r["status"] == "SUCCESS"}
    silent = sorted({s.target for s in case.suspects.values() if s.verdict == "NOT_TESTABLE" and s.says("T3") == NOT_TESTABLE and s.says("T1") == SUPPORTS} & wrote)
    share = 1 / (len(silent) + 1) if silent else 0
    return [_check(f"Was what {target} wrote for {case.day} unlike earlier days? The export has no measurements for it.", share,
                   f"{target} becomes a lead", f"{target} is cleared") for target in silent]
