"""The approval package: what happened, in what order, who is affected, and every step the investigation took."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any

import yaml

from schemas.playbook_schema import Playbook

from .books import BOOKS, FALLBACK_DOMAIN, domain_of
from .case import SUPPORTS, Case, Suspect
from .decide import Finding
from .say import listed
from .words import family

REPLAY_SCOPE = dict(
    replayed=["stored SQL with any set of recorded edits taken out", "the earlier version of a table", "a table without its never-seen or duplicate rows",
              "a table as it was on earlier healthy days (an estimate, with its measured error)"],
    where="a read-only copy of the snapshot; nothing outside the copy is touched",
    never_replayed=["deploys and their side effects", "DDL on live systems", "async or queued work", "calls to outside services", "non-idempotent writes"],
    if_not_replayable="the suspect stays NOT_TESTABLE or PLAUSIBLE and the answer is capped below HIGH")
_HYPOTHESIS = {"CONFIRMED": "CONFIRMED", "CLEARED": "REFUTED", "SYMPTOM": "SYMPTOM"}


def entry_point(case: Case, root: Suspect | None) -> str | None:
    """Where the fault entered, when a measurement shows it. It says where and not why, so it holds at any confidence."""
    if root is None or root.kind != "job" or not (measured := next((root.tests[t][1] for t in ("T8", "T7u") if root.says(t) == SUPPORTS), None)):
        return None
    odd = [f"{t}: {why}" for t in case.b.jobs.get(root.target, {}).get("outputs", []) if (why := case.abnormal(t))]
    behind = [s.id.split(":", 1)[1] for s in case.by_verdict("UNPLACED")]
    text = f"The fault entered at {root.target}" + (f" ({'; '.join(odd[:2])})" if odd else "") + (f". {measured[:1].upper()}{measured[1:]}" if root.says("T8") == SUPPORTS else "")
    return text + (f". Not known: whether {listed(behind[:3])} made it do so" if behind else ". No recorded change explains it")


def causal_chain(case: Case, root: Suspect | None) -> list[str]:
    """From the job where the fault entered, down to the report."""
    jobs = case.target_jobs(root) if root else []
    start = next((j for j in jobs if j in case.path), jobs[0] if jobs else None)
    if start is None:
        return []
    return [start, *(j for j in sorted(case.path, key=case.b.depth) if start in case.b.ancestors(j))]


def blast_radius(case: Case, causes: list[Suspect]) -> list[str]:
    """Every job downstream of a cause, and the reports they feed."""
    jobs = {j for s in causes for j in case.target_jobs(s)}
    down = sorted(d for d in case.b.jobs if jobs & case.b.ancestors(d))
    return down + [o for j in down for o in case.b.jobs[j]["outputs"] if ":" in o]


def to_rebuild(case: Case, causes: list[Suspect]) -> list[str]:
    """The jobs that have to run again once the causes are repaired, sources first. Of the jobs behind a shared service, those that failed."""
    failed = {r["job"] for r in case.bad_runs}
    first = {j for s in causes for j in case.target_jobs(s) if s.kind != "shared" or j in failed}
    return sorted((j for j in case.b.jobs if j in first or first & case.b.ancestors(j)), key=lambda j: (case.b.depth(j), j))


def timeline(case: Case) -> list[dict]:
    a = case.alert
    events = [dict(at=c["at"], kind="change", suspect=f"change:{c['id']}", what=f"change {c['id']}: {c['summary']}") for c in case.b.changes]
    events += [dict(at=r["start"], kind="failure", suspect=f"job:{r['job']}", what=f"{r['job']} {r['status'].lower()}: {r['error'][:80]}") for r in case.bad_runs]
    return sorted([*events, dict(at=a["fired_at"], kind="alert", what=f"alert {a['id']} fired on {case.node}")], key=lambda e: e["at"])


def first_affected(case: Case, order: list[str]) -> str:
    """The first job that failed, else the first on the way to the report that has to run again."""
    if case.bad_runs:
        return min(case.bad_runs, key=lambda r: r["start"])["job"]
    return next((j for j in order if j in case.path), case.node)


def widen(case: Case) -> dict:
    """The diagnosis did not settle: go back and look at every table on the path before answering."""
    tables = [t for j in sorted(case.path) for t in case.b.jobs[j]["outputs"] if t in case.b.metrics]
    found = [f"{t}: {why}" for t in tables if (why := case.abnormal(t))]
    return dict(action=f"re-checked {len(tables)} tables on the path", found=found)


def trace_of(case: Case, loops: list[dict]) -> tuple[list[dict], str]:
    """Every step in order, each carrying the hash of the one before it, so a removed or edited step shows."""
    a = case.alert
    steps: list[dict[str, Any]] = [dict(step="observe", detail=f"alert {a['id']} on {case.node} ({a['kind']}); ledger {case.expected}, observed {a.get('observed')}")]
    for s in case.suspects.values():
        steps.append(dict(step="hypothesis_opened", suspect=s.id, evidence=s.evidence))
        steps += [dict(step="test", suspect=s.id, test=test, result=outcome, why=why) for test, (outcome, why) in s.tests.items()]
        steps.append(dict(step="hypothesis_closed", suspect=s.id, verdict=s.verdict, explained_by=s.explained_by))
    steps += [dict(step="loop_back", to="investigate", found=loop["found"]) for loop in loops]
    head = "0" * 64
    for step in steps:
        step["prev"] = head
        head = hashlib.sha256(json.dumps(step, sort_keys=True, default=str).encode()).hexdigest()
    return steps, head


def domain(case: Case, root: Suspect | None) -> str:
    """The failure class. A job that finished in its turn and still wrote damaged rows did not fail: it was fed bad data."""
    if root is None:
        return FALLBACK_DOMAIN
    if root.kind == "job" and "T9" not in root.tests and not any(r["job"] == root.target for r in case.bad_runs):
        return domain_of("change", "data_source")
    return domain_of(root.kind, root.sub or root.attr or root.family)


def draft_playbook(case: Case) -> dict | None:
    """A first draft for a failure no playbook knows, in the format of playbooks/. A person reviews it; it is never loaded by itself."""
    unknown = [r for r in case.bad_runs if r["error"] and family(r["error"]) is None]
    if not unknown:
        return None
    names = {n.lower() for n in [*case.b.jobs, *case.path_tables]}
    prose = _longest_prose(unknown[0]["error"], names)
    if not prose:
        return None
    pattern, slug = r"\s+".join(map(re.escape, prose)), "_".join(prose[:3])
    alike = [r for r in unknown if re.search(pattern, r["error"], re.I)]
    shared = next((a for a in ("api", "region", "account") if len({case.b.jobs[r["job"]].get(a) for r in alike}) == 1
                   and str(case.b.jobs[alike[0]["job"]].get(a) or "\0").lower() in alike[0]["error"].lower()), "")
    number = len(BOOKS.all()) + 1
    book = Playbook(class_id=f"{number:02d}_{slug}", name=" ".join(prose[:3]).capitalize(), description="Drafted from an incident no playbook knew. Review every line.",
                    vocabulary=sorted(set(prose)), detection_signals=[slug],
                    court=dict(domain=f"{number} {' '.join(prose[:3]).capitalize()}", family=slug, patterns=[pattern], shared_by=shared, fixes=["escalate"],
                               validate="the error no longer appears and the report agrees with the ledger", link_words=sorted(set(prose))))
    return dict(status="DRAFT: not loaded; an engineer reviews it and saves it to playbooks/ to activate", file=f"{book.class_id}.yaml",
                dry_run=f"its pattern matches {len(alike)} of {len(case.bad_runs)} failed runs in this incident; no playbook file was written",
                yaml=yaml.safe_dump(book.model_dump(mode="json", by_alias=True), sort_keys=False, allow_unicode=True))


_CIRCUMSTANCES = {"while", "when", "during", "after", "before", "because", "for", "at", "by"}


def _longest_prose(error: str, names: set[str]) -> list[str]:
    """The longest run of plain words, without object names, paths or numbers: an error family, never one incident's text."""
    runs: list[list[str]] = [[]]
    for word in error.split():
        plain = word.strip(".,:;()[]'\"")
        if re.fullmatch(r"[A-Za-z]+", plain) and plain.lower() not in names | _CIRCUMSTANCES:
            runs[-1].append(plain.lower())
            if plain == word:
                continue
        runs.append([])
    longest = max(runs, key=len)[:6]
    return longest if len(longest) >= 2 else []


def suspects(case: Case) -> dict[str, dict]:
    return {s.id: dict(verdict=s.verdict, tests=s.tests, summary=s.summary, explained_by=s.explained_by, evidence=s.evidence) for s in case.suspects.values()}


def hypotheses(case: Case) -> dict[str, str]:
    return {s.id: _HYPOTHESIS.get(s.verdict, "INCONCLUSIVE") for s in case.suspects.values()}


def outcome(finding: Finding, attribution: dict | None) -> str:
    """VERIFIED needs an exact repair that gives the ledger's number. An estimate that comes close leaves the outcome PARTIAL."""
    if finding.verdict != "ROOT_CAUSE":
        return "INCONCLUSIVE"
    proven = not attribution or (attribution.get("within_tolerance") and attribution.get("exact"))
    return "VERIFIED" if proven and not finding.open_reasons else "PARTIAL"
