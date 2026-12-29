"""Proof-carrying claims and privilege split (team ideas 1 and 2, adopted Dec 22).

Idea 1, from the team repo (claims/renderer.py): a writer, human or model, never types a value.
It emits a typed claim frame that points at evidence ids and paths; this renderer copies the
values verbatim from the evidence store. A missing id or path fails closed as UNVERIFIED.
Background: Proof-Carrying Numbers (fail-closed numeric verification) and CaMeL.

Idea 2, from the team repo (dual_llm/): a planner that may choose next steps sees only structured,
trusted state (ids, verdicts, test names). Untrusted text (logs, commit messages, tickets, source data)
goes only to a quarantined extractor, and everything derived from it carries a taint tag.
Background: Willison's dual-LLM pattern (2023); CaMeL, Debenedetti et al., 2025.
"""
from __future__ import annotations

UNTRUSTED_KINDS = {"log", "change", "ticket", "past_incident", "source_data", "alert_text", "run", "contract", "lineage"}


def resolve(obj, path: str):
    cur = obj
    for part in path.split(".") if path else []:
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit() and int(part) < len(cur):
            cur = cur[int(part)]
        else:
            return False, None
    return True, cur


def render(frame: dict, evidence: list) -> dict:
    """frame: {claim_type, template, slots: {name: [evidence_id, path]}}"""
    store = {e["id"]: e for e in evidence}
    values, cited = {}, []
    for name, (eid, path) in frame.get("slots", {}).items():
        ev = store.get(eid)
        if ev is None:
            return dict(status="UNVERIFIED", text=f"[UNVERIFIED] evidence {eid} does not exist", cited=cited, claim_type=frame.get("claim_type"))
        ok, val = resolve(ev, path)
        if not ok:
            return dict(status="UNVERIFIED", text=f"[UNVERIFIED] {eid} has no field {path}", cited=cited, claim_type=frame.get("claim_type"))
        values[name] = val if isinstance(val, (int, float)) else str(val)[:200]
        cited.append(eid)
    try:
        text = frame["template"].format(**values)
    except (KeyError, IndexError, ValueError):
        return dict(status="UNVERIFIED", text="[UNVERIFIED] template asks for a value it did not cite", cited=cited, claim_type=frame.get("claim_type"))
    return dict(status="ESTIMATED" if frame.get("estimate") else "VERIFIED", text=text + " [" + ", ".join(dict.fromkeys(cited)) + "]", cited=list(dict.fromkeys(cited)), claim_type=frame.get("claim_type"))


def standing(pkg: dict) -> str:
    """How far the Court went with this cause. VERIFIED on a claim means its values are copied from evidence, so the words must not promise more."""
    if pkg.get("band") not in ("MEDIUM", "HIGH"):
        return "is the leading suspect; it is not proven"
    return "is the root cause" if pkg.get("verdict") == "ROOT_CAUSE" else "is the most likely cause; it is not proven"


def frames_for(pkg: dict) -> list:
    """The Court writes its own frames; a model's frames would go through the same renderer."""
    if pkg.get("verdict") == "FALSE_ALARM":
        return _why_it_is_right(pkg)
    return [*_what_stopped(pkg), *_what_the_copy_said(pkg), *_the_cause(pkg)]


def _frame(kind: str, record: dict, template: str, *fields: str) -> dict:
    return dict(claim_type=kind, template=template, slots={f: [record["id"], f"detail.{f}"] for f in fields})


def _records(pkg: dict, *kinds: str) -> list[dict]:
    return [e for e in pkg.get("evidence", []) if e.get("kind") in kinds and isinstance(e.get("detail"), dict)]


def _why_it_is_right(pkg: dict) -> list[dict]:
    agreed, gone = ([e for e in _records(pkg, "metric") if field in e["detail"]] for field in ("ledger", "at_the_alert"))
    return [*(_frame("agreement", e, "The report for {day} says {report:,.2f}, the ledger says {ledger:,.2f}. Of the {jobs_run} jobs that ran for the day, {jobs_failed} ended with a failure.",
                     "day", "report", "ledger", "jobs_run", "jobs_failed") for e in agreed),
            *(_frame("agreement", e, "The report for {day} said {at_the_alert:,.2f} when the alert fired. After {ran_again} ran again it says {now:,.2f}; its usual level is {usual_level:,.2f}.",
                     "day", "at_the_alert", "ran_again", "now", "usual_level") for e in gone),
            *(_frame("unusual", e, "{writes} is unlike other days: {unlike_other_days}. Taking out no change moves the total.", "writes", "unlike_other_days") for e in _records(pkg, "lineage"))]


def _what_stopped(pkg: dict) -> list[dict]:
    """The failed jobs between the cause and the report, each of them once."""
    root, first = pkg.get("root"), {}
    for e in _records(pkg, "run"):
        if e["detail"]["job"] in pkg.get("causal_chain", []) and f"job:{e['detail']['job']}" != root and str(e["detail"].get("error") or "").strip():
            first.setdefault(e["detail"]["job"], e)
    return [_frame("symptom", e, "The job {job} stopped on {day} with: {error}", "job", "day", "error") for e in first.values()]


def _what_the_copy_said(pkg: dict) -> list[dict]:
    ledger = str((pkg.get("reference") or {}).get("kind")).startswith("independent")
    found = []
    for e in _records(pkg, "replay"):
        built = e["detail"]["before"] is not None
        moves = "the total moves from {before:,.2f} to {after:,.2f}" if built else "the report builds on the copy and says {after:,.2f}"
        against = "the ledger says {reference:,.2f}, which leaves {unexplained:,.2f} unexplained" if ledger else "its usual level is {reference:,.2f}"
        rough = e["detail"].get("exact") is False and built  # the examiner's rule: a stand-in for lost rows gives an estimate, and is called one where its number stands
        if rough:
            moves = "the total would be about {after:,.2f} instead of {before:,.2f}. This is an estimate worked out from other days; nothing on the copy can show the real total"
            against = "the ledger says {reference:,.2f}" if ledger else "its usual level is {reference:,.2f}"
            found.append(_frame("repair", e, f"{{taken_out}}, {moves}; {against}.", "taken_out", "after", "before", "reference") | dict(estimate=True))
            continue
        found.append(_frame("repair", e, f"{{taken_out}}, {moves}; {against}.", "taken_out", "after", "reference", *(["before"] if built else []), *(["unexplained"] if ledger else [])))
    return found


def _the_cause(pkg: dict) -> list[dict]:
    """One claim for the named cause, from the record that placed it, whatever kind of cause it is."""
    root, says = pkg.get("root"), standing(pkg)
    kind, _, name = (root or "").partition(":")
    if kind == "change":
        frames = [_frame("root_cause", e, f"The change {{id}} made at {{at}} ({{summary}}) {says}.", "id", "at", "summary") for e in _records(pkg, "change") if e["detail"]["id"] == name]
    elif kind == "rule":
        frames = [_frame("root_cause", e, "The report is computed without {id}: {summary}.", "id", "summary") for e in _records(pkg, "contract") if e["detail"]["id"] == name]
    elif kind == "job":
        frames = [_job_frame(e, says) for e in _records(pkg, "order", "lineage", "run") if e["detail"]["job"] == name]
    else:
        frames = [_frame("root_cause", e, f"Jobs that use {{called}}: {{used_by}}, of which {{stopped}} stopped the same way. It {says}.", "called", "used_by", "stopped")
                  for e in _records(pkg, "census") if e["detail"]["shared"] == root]
        frames += [_place_frame(e, says) for e in _records(pkg, "telemetry") if e["detail"]["node"] == name]
    return frames[:1]


def _place_frame(e: dict, says: str) -> dict:
    """Report 7: say only what the reading shows. First, with its own time, only when no other listed place left its range as early."""
    d = e["detail"]
    if d.get("first", True) and d.get("measures") and d.get("own_time", True):
        return _frame("root_cause", e, f"{{node}} was the first to leave its usual range, at {{since}}. It {says}.", "node", "since")
    if d.get("measures") and d.get("own_time", True):
        return _frame("root_cause", e, f"{{node}} left its usual range at {{since}} ({{left}}), though another place did so as early or earlier. It {says}.", "node", "since", "left")
    if d.get("measures"):
        return _frame("root_cause", e, f"{{node}} is out of its usual range ({{left}}); when it began isn't shown. It {says}.", "node", "left")
    return _frame("root_cause", e, f"{{node}} is the likeliest place, though none of its readings left the usual range: {{strongest}}. It {says}.", "node", "strongest")


def _job_frame(e: dict, says: str) -> dict:
    if e["kind"] == "order":
        return _frame("root_cause", e, f"The job {{job}} wrote {{writes}} at {{written_at}}, after {{reader}} had read it at {{read_at}}. It {says}.", "job", "writes", "written_at", "reader", "read_at")
    if e["kind"] == "lineage":
        return _frame("root_cause", e, f"The job {{job}} wrote {{writes}}: {{unlike_other_days}}. It {says}.", "job", "writes", "unlike_other_days")
    said = bool(str(e["detail"].get("error") or "").strip())
    return _frame("root_cause", e, f"The job {{job}} failed at {{start}} {'with: {error}' if said else 'without an error message'}. It {says}.", "job", "start", *(["error"] if said else []))


def planner_view(pkg: dict) -> tuple:
    """Trusted view for a planner model: structure only. No log line, commit message, ticket, data value, and no name
    that came from the bundle (job, table or change names can carry text too): suspects get opaque handles S1, S2...
    Returns (view, handles); the handle map stays with the Court and never goes to the model."""
    handles = {f"S{i + 1}": k for i, k in enumerate(pkg.get("suspects", {}))}
    back = {v: h for h, v in handles.items()}
    kind = lambda k: k.split(":", 1)[0]
    view = dict(verdict=pkg.get("verdict"), band=pkg.get("band"), root=back.get(pkg.get("root")),
                suspects={back[k]: dict(kind=kind(k), verdict=v["verdict"], tests={t: r[0] for t, r in v["tests"].items()})
                          for k, v in pkg.get("suspects", {}).items()},
                evidence_ids=[e["id"] for e in pkg.get("evidence", [])], missing_count=len(pkg.get("missing_evidence", [])))
    return view, handles


def taint(evidence: list) -> list:
    """Tag each evidence record: untrusted if it carries text someone else wrote."""
    for e in evidence:
        e["taint"] = "untrusted" if e.get("kind") in UNTRUSTED_KINDS else "computed"
    return evidence
