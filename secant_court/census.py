"""List every suspect: each recorded change, each failed job, and each dependency that failing jobs share."""
from __future__ import annotations

from .books import BOOKS
from .case import Case, Suspect
from .words import family, signature

_PREFIX = {"api": "api", "region": "service", "account": "access"}
_CHANGE_FIELDS = ("id", "at", "kind", "target", "summary", "file", "commit")


def take_census(case: Case) -> None:
    b = case.b
    for ch in b.changes:
        evidence = b.cite("change", {k: ch.get(k) for k in _CHANGE_FIELDS})
        reaches = [str(j) for j in ch.get("reaches") or b.used_by.get(ch["target"]) or [] if str(j) in b.jobs]
        _add(case, Suspect(f"change:{ch['id']}", "change", ch["target"], ch["at"], ch["summary"], evidence, sub=ch["kind"], cid=ch["id"], reaches=reaches))
    for run in case.bad_runs:
        kind = family(run["error"])
        _add(case, Suspect(f"job:{run['job']}", "job", run["job"], run["start"], f"{run['status'].lower()}: {run['error']}", b.cite("run", run),
                           family=kind, sig=signature(run["error"])))
        _shared_by_playbook(case, run, kind)
        if "SIG" not in case.disable and run["error"]:
            _shared_by_signature(case, run, kind)


def _add(case: Case, suspect: Suspect) -> None:
    case.suspects[suspect.id] = suspect


def _shared_by_playbook(case: Case, run: dict, kind: str | None) -> None:
    """The error's playbook says which dependency such errors usually point to."""
    book = BOOKS.for_family(kind)
    value = book and book.shared_by and case.b.jobs[run["job"]].get(book.shared_by)
    if not value:
        return
    attr, evidence = book.shared_by, case.b.cite("run", run)
    sid = f"{_PREFIX.get(attr, attr)}:{value}"
    if sid not in case.suspects:
        _add(case, Suspect(sid, "shared", value, run["start"], f"jobs that use it stopped with {kind} errors", evidence, attr=attr, family=kind))


def _shared_by_signature(case: Case, run: dict, kind: str | None) -> None:
    """Jobs that fail the same way and share one dependency, for error types no playbook knows. If the error names one of the
    shared values, only that one is a suspect."""
    jobs, sig = case.b.jobs, signature(run["error"])
    same = [r for r in case.bad_runs if signature(r["error"]) == sig]
    named = any(str(jobs[r["job"]].get(a) or "").lower() in r["error"].lower() for r in same for a in _PREFIX if jobs[r["job"]].get(a))
    for attr, prefix in _PREFIX.items():
        value = jobs[run["job"]].get(attr)
        peers = [r for r in same if value and jobs[r["job"]].get(attr) == value]
        everyone_shares = kind is None and len(peers) == len(same) and not named
        if value and len(peers) > 1 and (value.lower() in run["error"].lower() or everyone_shares):
            evidence, sid = case.b.cite("run", run), f"{prefix}:{value}"
            if sid not in case.suspects:
                _add(case, Suspect(sid, "shared", value, run["start"], f"jobs that use it all stopped with an error no playbook knows: {run['error'][:90]}",
                                   evidence, attr=attr, family=sig))
