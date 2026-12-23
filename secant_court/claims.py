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

UNTRUSTED_KINDS = {"log", "change", "ticket", "past_incident", "source_data", "alert_text", "run"}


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
    return dict(status="VERIFIED", text=text + " [" + ", ".join(dict.fromkeys(cited)) + "]", cited=list(dict.fromkeys(cited)), claim_type=frame.get("claim_type"))


def frames_for(pkg: dict) -> list:
    """The Court writes its own frames; a model's frames would go through the same renderer."""
    ev = pkg.get("evidence", [])
    out = []
    root = pkg.get("root")
    for e in ev:
        d = e.get("detail")
        if isinstance(d, dict) and root and root.startswith("change:") and d.get("id") == root.split(":", 1)[1]:
            out.append(dict(claim_type="root_cause", template="The change {cid} made at {at} ({summary}) is the root cause.",
                            slots=dict(cid=[e["id"], "detail.id"], at=[e["id"], "detail.at"], summary=[e["id"], "detail.summary"])))
            break
        if isinstance(d, dict) and root and root.startswith("job:") and d.get("job") == root.split(":", 1)[1] and d.get("error") is not None:
            out.append(dict(claim_type="root_cause", template="The job {job} failed at {start} with: {error}.",
                            slots=dict(job=[e["id"], "detail.job"], start=[e["id"], "detail.start"], error=[e["id"], "detail.error"])))
            break
    return out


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
