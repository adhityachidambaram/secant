"""Bridge from the agent to the Court. The Court names a cause only when a code test supports it, and when it cannot run at all the
answer drops to LOW: a broken judge never leaves an unproven answer standing."""
from __future__ import annotations

import json
import logging
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from dual_llm.linker import links_may_settle, propose_links
from guardrails.injection_guard import shown, shown_all
from guardrails.redactor import SemanticRedactor
from report import words
from schemas.approval_package import RemediationRecommendation
from schemas.incident_bundle import IncidentBundle
from tools.adapter import to_court_folder

NOT_RUN = "NOT_RUN"
UNTESTED = 0.3
UNREAD, LEAD = 0.25, 0.45
_KEEP = ("verdict", "incident", "root", "domain", "model_proposed", "confidence", "band", "calibrated_p", "outcome", "why", "missing_evidence", "closure",
         "reference", "replay_scope", "severity", "injection_flags", "secrets_masked", "run", "confidence_caps", "causal_chain", "blast_radius", "rebuild", "causes",
         "first_affected", "attribution", "others_confirmed", "others_plausible", "tool_failures", "claims", "usage", "within_budget", "alert_groups",
         "write_attempts", "draft_playbook", "repair", "uncertainty_bits", "next_checks", "verification", "suspect_set", "entry_point", "reading")
log = logging.getLogger("secant.court")


@dataclass
class Hearing:
    """What the Court returned: the part that goes into the package, its own steps for the trace, and the prepared remedy."""

    summary: dict
    steps: list[dict] = field(default_factory=list)
    remedy: RemediationRecommendation | None = None


def hold_court(bundle: IncidentBundle, redactor: SemanticRedactor | None = None, listen=None, level: int = 1, quiet: bool = False) -> Hearing:
    """Run the Court on a bundle. A bundle without a full evidence folder is adapted into a temporary one, deleted afterwards because it
    holds unmasked exports. quiet: the alert already looks like a false alarm, so a LOW lead needs no remedy."""
    if bundle.court_folder:
        return _hear(Path(bundle.court_folder), redactor, listen, level, quiet)
    with tempfile.TemporaryDirectory(prefix="secant_court_", ignore_cleanup_errors=True) as tmp:
        return _hear(to_court_folder(bundle, tmp), redactor, listen, level, quiet)


def _hear(folder: Path, redactor: SemanticRedactor | None, listen, level: int, quiet: bool) -> Hearing:
    try:
        from secant_court import court, remedy  # here, so that a machine without the database engine still gets an honest package
        pkg = court.investigate(folder, redactor=redactor, listen=listen)
        if pkg["verdict"] != "FALSE_ALARM" and not _proven(pkg) and (proposed := propose_links(folder)):
            # the model proposes, the Court retries every test and decides
            pkg = court.investigate(folder, proposed=proposed, model_may_settle=links_may_settle(), redactor=redactor, listen=listen) | {"model_proposed": proposed}
        pkg["alert_groups"] = court.group_alerts(folder)["groups"]
    except Exception as exc:  # whatever breaks here, the engineer must still get a package, and it must say that nothing was tested
        log.exception("the Court did not finish")
        return Hearing(unavailable(exc))
    note = _note(folder)
    stay_a_lead_when_unread(pkg, note)
    pkg["missing_evidence"] = list(dict.fromkeys([*pkg["missing_evidence"], *note.get("not_available", [])]))
    if pkg.get("band") == "LOW" and pkg.get("root") and not pkg["missing_evidence"]:
        questions = [item["check"] for item in pkg.get("next_checks", []) if item.get("check")]
        if questions:
            pkg["missing_evidence"].extend(f"Pending verification — {question}" for question in questions)
    if "understood" in note:
        pkg["reading"] = shown_all({k: note.get(k) for k in ("read", "understood", "assumed", "not_used")})
    doubt = pkg.get("outcome") in ("REPORT_AND_LEDGER_DISAGREE", "LEDGER_MAY_REPEAT_THE_REPORT", "TOTAL_AGREES_PARTS_DO_NOT", "NOTHING_TO_COMPARE", "ONLY_AN_ALERT")
    if quiet and pkg["band"] == "LOW" and pkg["verdict"] != "FALSE_ALARM" and not _found_a_fault(pkg) and not doubt:  # report 9: the Court's own doubt is kept, never "recovered by itself"
        pkg.update(court.no_cause(), verdict="INSUFFICIENT_EVIDENCE", why="The alert recovered by itself, no job on the path failed and no test found a fault.")
    hearing = Hearing(summarize(pkg), pkg.get("trace") or [])
    if level >= 2 and pkg["verdict"] != "FALSE_ALARM" and (pkg["root"] or not quiet):
        try:
            hearing.remedy = as_recommendation(shown_all(remedy.recommend(folder, pkg)))
        except Exception as exc:
            log.exception("no remedy could be prepared")
            hearing.summary["remedy_error"] = type(exc).__name__
    return hearing


def _note(folder: Path) -> dict:
    """What the export or the translation of a foreign bundle wrote down: what was not available, what was assumed, what was not used."""
    note = folder / "source.json"
    return json.loads(note.read_text(encoding="utf-8")) if note.exists() else {}


def stay_a_lead_when_unread(pkg: dict, note: dict) -> None:
    """In a foreign bundle the decisive record may be one that fitted no known kind, or belong to a suspect whose output nobody measured.
    Then only an answer that a replay has proven stays settled."""
    if "understood" not in note or _proven(pkg) or pkg["band"] == "LOW":
        return
    lost = note.get("left_over") or 0
    unweighed = [i.partition(":")[2] for i, s in pkg["suspects"].items() if i != pkg["root"] and s["verdict"] == "NOT_TESTABLE" and "T1h" not in s["tests"] and all(s["tests"].get(t, [""])[0] == "SUPPORTS" for t in ("T1", "T2"))]
    why = f"{lost} records of the bundle could not be read" if lost > UNREAD * (lost + sum(note["understood"].values())) else f"the bundle has no measurement that could rule out {', '.join(unweighed[:3])}" if unweighed else ""
    if why:
        pkg.update(band="LOW", confidence=min(pkg["confidence"], LEAD), confidence_caps=[*(pkg.get("confidence_caps") or []), dict(limit=LEAD, why=why)])


def unavailable(exc: Exception) -> dict:
    return dict(verdict=NOT_RUN, root=None, band="LOW", confidence=UNTESTED, error=type(exc).__name__, suspects={}, timeline=[], evidence=[], lead=None,
                missing_evidence=[f"the deciding tests did not run ({type(exc).__name__}), so no suspect was tested"])


def as_recommendation(r: dict) -> RemediationRecommendation:
    replay = r["validation"] if isinstance(r.get("validation"), dict) else None
    planned = [c["what"] for c in r.get("checks") or []] or ([str(r["validation"])] if r.get("validation") else [])
    return RemediationRecommendation(
        impact=r.get("impact") or {}, target_file=r.get("file"), proposed_change=f"{r.get('summary', '')}\n{r.get('patch') or ''}".strip() or "escalate", only_if=r.get("only_if"),
        steps=[{k: v for k, v in s.items() if k != "commit"} for s in r.get("steps") or []], keeps=r.get("keeps") or [], risk=r.get("risk"), replay=replay,
        risks=[str(x) for x in r.get("risks") or []], blast_radius=", ".join(map(str, r.get("impacted") or [])) or "unknown",
        validation_plan=planned, rollback_plan=str(r.get("rollback") or "nothing applied; nothing to roll back"))


def _found_a_fault(pkg: dict) -> bool:
    """A suspect has a mechanism, or some repair on the copy moved the number, however small the alert looked."""
    return any((s.get("tests") or {}).get(t, ("",))[0] == "SUPPORTS" for s in (pkg.get("suspects") or {}).values() for t in ("T3", "T5", "T8"))


def _proven(pkg: dict) -> bool:
    """The cause was undone on a read-only copy and the number moved: nothing a model reads could add to that."""
    tests = ((pkg.get("suspects") or {}).get(pkg.get("root")) or {}).get("tests") or {}
    return pkg.get("verdict") == "ROOT_CAUSE" and tests.get("T5", ("",))[0] == "SUPPORTS"


def lead_suspect(pkg: dict) -> dict | None:
    """The Court's named cause in words, when it is a change or a shared dependency. A failed job says where, not why,
    so it counts only once the Court settled on it. Instruction-like text is never repeated in the headline."""
    root = pkg.get("root") or ""
    kind, _, rid = root.partition(":")
    if not rid or (kind == "job" and pkg.get("band") == "LOW"):
        return None
    text = str(((pkg.get("suspects") or {}).get(root) or {}).get("summary") or "")
    detail = next((e["detail"] for e in pkg.get("evidence") or []
                   if e.get("kind") == "change" and isinstance(e.get("detail"), dict) and e["detail"].get("id") == rid), {})
    return dict(kind=kind, id=rid, summary=shown(text), file=detail.get("file"), commit=detail.get("commit"))


def summarize(pkg: dict) -> dict:
    """The fields the approval package needs from the Court. Text that reads like an instruction is withheld everywhere."""
    out = {k: pkg[k] for k in _KEEP if k in pkg}
    out.update({k: shown_all(out[k]) for k in ("next_checks", "verification", "repair", "entry_point", "claims", "why", "draft_playbook", "missing_evidence", "tool_failures", "closure") if k in out})
    out["lead"] = lead_suspect(pkg)
    cited = {st["suspect"]: st["evidence"] for st in pkg.get("trace") or [] if st.get("step") == "hypothesis_opened" and st.get("evidence")}
    out["suspects"] = {k: dict(verdict=v.get("verdict"), tests={t: r[0] for t, r in v.get("tests", {}).items()},
                               reasons={t: shown(str(r[1])) for t, r in v.get("tests", {}).items()},
                               summary=shown(str(v.get("summary") or "")), explained_by=v.get("explained_by"), p=v.get("p"), evidence=cited.get(k))
                       for k, v in (pkg.get("suspects") or {}).items()}
    names = words.Names({f"change:{e['detail']['id']}": e["detail"] for e in pkg.get("evidence") or [] if e.get("kind") == "change"}, out["suspects"])
    for key, s in out["suspects"].items():
        s.update(name=shown(names.full(key, s["summary"])), why=names.say(words.why(s)))
    out["timeline"] = [dict(e, what=shown(e["what"])) for e in pkg.get("timeline") or []]
    used = set(cited.values()) | {i for c in pkg.get("claims") or [] for i in c["cited"]}
    out["evidence"] = [e for e in pkg.get("evidence") or [] if e.get("id") in used or e.get("kind") == "metric"]
    return out
