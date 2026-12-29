"""One page per incident that opens without a server: the answer on the first screen, everything it rests on below it."""
from __future__ import annotations

import base64
import hashlib
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from agent.gate import replay_obstacle
from report import words
from report.words import Names
from schemas.approval_package import ApprovalPackage
from schemas.evidence import EvidenceRecord
from secant_court.say import percent

TEMPLATES = Path(__file__).parent / "templates"
MAX_EVIDENCE_CHARS = 6000
SHOWN = dict(events=12, suspects=8, evidence=20, names=12)  # a large platform has hundreds of each; the others wait in a fold
AGREES = 0.005  # for a package that does not say how close is close enough
_RANK = {v: i for i, v in enumerate(words.SUSPECT)}


def render_approval_html(package: ApprovalPackage, evidence: dict[str, EvidenceRecord] | None = None,
                         token: str = "", decisions: list[dict] | None = None) -> str:
    """token is set only by agent.review, where the page can record a decision; a saved page builds the command instead."""
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=select_autoescape(["html", "xml"]), trim_blocks=True, lstrip_blocks=True)
    script, script_hash = _asset("approval.js")
    style, style_hash = _asset("approval.css")
    court, records = package.court or {}, _evidence(package, evidence or {})
    changes = {f"change:{e['detail']['id']}": e["detail"] for e in court.get("evidence") or [] if e["kind"] == "change"}
    names = Names(changes, court.get("suspects") or {})
    claims = _claims(package, court, names, records)
    cited = {i for c in claims for i in c["cited"]} | {(court["suspects"].get(c) or {}).get("evidence") for c in court.get("causes") or []}
    return env.get_template("approval_package.html").render(
        obstacle=replay_obstacle(package), package=package, court=court, title=_title(package, court, names), calm=court.get("verdict") == "FALSE_ALARM", opening=_opening(package, court, names),
        ruler=_ruler(court, names), events=_timeline(court, names), names_shown=SHOWN["names"], suspects=_folded(_suspects(court, names), "suspects"), claims=claims, gaps=_gaps(package, court, names),
        evidence=_folded(records, "evidence", lambda r: r["id"] not in cited), evidence_ids={r["id"] for r in records}, say=names.say, names=names, words=words, token=token, decisions=decisions or [],
        script=script, style=style, script_hash=script_hash, style_hash=style_hash)


def _folded(rows: list[dict], what: str, rank: Callable[[dict], Any] = lambda row: 0) -> dict[str, list[dict]]:
    """The rows that matter most stand open and the others wait behind them. Both parts keep the order they came in."""
    first = {id(r) for r in sorted(rows, key=rank)[:SHOWN[what]]}
    return dict(open=[r for r in rows if id(r) in first], rest=[r for r in rows if id(r) not in first])


def _asset(name: str) -> tuple[Markup, str]:
    text = (TEMPLATES / name).read_text(encoding="utf-8")
    return Markup(text), "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode()


def _has_ledger(court: dict) -> bool:
    return str((court.get("reference") or {}).get("kind")).startswith("independent")


def _title(package: ApprovalPackage, court: dict, names: Names) -> str:
    about, truth = court.get("incident") or {}, (court.get("reference") or {}).get("value")
    if not about:
        return names.say(package.diagnosis.symptom_summary)
    what, day, reported = words.metric(about["metric"] or about["report"]), words.day(about["day"]), about["reported"]
    if court["verdict"] == "FALSE_ALARM":
        return f"{what} for {day}: no fault found" if court["band"] == "LOW" else f"{what} for {day} is {'right after all' if _has_ledger(court) else 'back at its usual level'}"
    if reported is None:
        return f"The report for {day} was not built"
    if not truth or abs(reported - truth) <= 0.0005 * abs(truth):
        return names.say(package.diagnosis.symptom_summary)
    return f"{what} for {day} is {words.amount(abs(reported - truth))} {'below' if reported < truth else 'above'} the {'ledger' if _has_ledger(court) else 'usual level'}"


def _opening(package: ApprovalPackage, court: dict, names: Names) -> dict:
    """The cause in a line or two, and how sure that is."""
    band, verdict, root = package.diagnosis.confidence_band.value, court.get("verdict", "NOT_RUN"), court.get("root")
    severity, p = court.get("severity") or {}, court.get("calibrated_p")
    unknown = severity.get("level") == "UNKNOWN" and not package.observe.is_false_alarm  # report 10: "No impact" never stands beside "Not settled"
    standing = [("Impact not known" if unknown else words.SEVERITY[package.observe.severity]) + (f", deadline {'missed' if severity['sla']['breached'] else 'met'}" if severity.get("sla") else "")]
    if p is not None and court.get("outcome") not in words.DOUBTS:  # report 9: a share of right answers says nothing about an answer that is a doubt
        standing.insert(0, f"Of the test incidents with an answer like this, {words.chance(p)} had it right")
    if root and (kind := words.kind(court.get("domain"))):
        standing.append(kind)
    if verdict != "FALSE_ALARM":
        standing.append(f"First affected: {package.observe.first_affected_component}")
    lead = verdict in words.NAMED and band == "LOW"
    others = [n for n in (court.get("suspect_set") or {}).get("names", []) if n != root]
    if verdict in words.NAMED and not lead:
        causes, line = _causes(court, names), None
    elif root:
        causes, line = [], f"No cause is settled yet. The best lead: {_described(court, names, root, first=False)}." + (f" Still possible: {names.all(others)}." if others else "")
    else:
        causes, line = [], names.say(court.get("why") if verdict == "FALSE_ALARM" else package.diagnosis.root_cause_summary)
    return dict(how_sure=words.finding(verdict, band) + ("" if lead else f", {words.BAND[band]}"), standing=standing, causes=causes, line=line)


def _described(court: dict, names: Names, suspect: str, first: bool = True) -> str:
    called, change = names.of(suspect), names.changes.get(suspect)
    called = words.sentence(called) if first else called
    if change:
        return f"{called}: “{change['summary']}”" + (f", in {change['file']}" if change.get("file") and not called.endswith(str(change["file"])) else "")
    about = ((court.get("suspects") or {}).get(suspect) or {}).get("summary")
    return f"{called}: {names.say(about)}" if about else called


def _causes(court: dict, names: Names) -> list[dict]:
    """Every cause the repair needs, each with what it moved."""
    shares = (court.get("attribution") or {}).get("contributions") or {}
    said = []
    for cause in court.get("causes") or [court["root"]]:
        moved = (shares.get(cause) or {}).get("amount")
        said.append(dict(text=_described(court, names, cause), moved=moved and f"{'took' if moved > 0 else 'put'} {words.amount(abs(moved))} {'out of' if moved > 0 else 'into'} the report"))
    return said


def _ruler(court: dict, names: Names) -> dict | None:
    """The report rebuilt on the copy with one thing taken out at a time: where each total lands, in percent of the drawing's width."""
    repair, reference = court.get("repair") or {}, court.get("reference") or {}
    truth, within = reference.get("value"), reference.get("within") or AGREES
    if not repair.get("alone"):
        return None
    split = court.get("attribution") or {}
    start = split.get("baseline", (court.get("incident") or {}).get("reported"))
    guilty = set(repair["members"]) if court["verdict"] in words.NAMED else set()
    rows = [dict(_undone(u, names), total=u["total"], within=u["within_pct"], cause=u["undo"] in guilty) for u in repair["alone"]]
    rows.sort(key=lambda r: (not r["cause"], -abs((r["total"] or 0) - (start or 0))))
    if len(repair["members"]) > 1:
        rows.append(dict(what="Both together" if len(repair["members"]) == 2 else "All of these together", about="", total=repair["value"], within=split.get("estimated_within_pct") or 0, cause=True))
    rows.insert(0, dict(what="As reported", about="", total=start, within=0, cause=False, first=True))
    seen = [v for v in (*(r["total"] for r in rows), truth) if v is not None]
    if not seen:
        return None
    low, high = min(seen), max(seen)
    room = (high - low or abs(high) or 1) * 0.07
    at = lambda v: None if v is None else round(100 * (min(max(v, low - room), high + room) - low + room) / (high - low + 2 * room), 2)
    for r in rows:
        total, spread = r["total"], (r["within"] or 0) / 100
        r["at"], r["from"], r["to"] = at(total), at(total * (1 - spread)) if total is not None and spread else None, at(total * (1 + spread)) if total is not None and spread else None
        r["agrees"] = total is not None and truth is not None and not spread and not r.get("first") and abs(total - truth) <= within * abs(truth)
        r["off"] = "" if total is None or not truth else ("agrees" if _has_ledger(court) else "in its usual range") if r["agrees"] else f"{'about ' if spread else ''}{percent((total - truth) / truth)} {'over' if total > truth else 'under'}"
    return dict(rows=rows, start=at(start), truth=at(truth), value=truth, word="Ledger" if _has_ledger(court) else "Usual level")


def _undone(undo: dict, names: Names) -> dict:
    if undo["suspects"]:
        return dict(what=f"Without {names.all(undo['suspects'])}", about=(names.changes.get(undo["suspects"][0]) or {}).get("summary", ""))
    return dict(what=f"Rows of {undo['undo']} repaired", about=undo["what"].removeprefix(f"{undo['undo']} "))


def _timeline(court: dict, names: Names) -> dict[str, list[dict]]:
    """One line per commit, oldest first. Causes and the alert always stand open, then what is nearest the alert, and last what was ruled out."""
    events, suspects = court.get("timeline") or [], court.get("suspects") or {}
    causes = set(court.get("causes") or [])
    alert = next((e["at"] for e in events if e["kind"] == "alert"), None)
    rows: dict[str, dict] = {}
    for e in events:
        change = names.changes.get(e.get("suspect")) if e["kind"] == "change" else None
        key = change["commit"] if change and change.get("commit") else f"{e['at']} {e['what']}"
        row = rows.setdefault(key, dict(at=e["at"], when=words.clock(e["at"]), gap=words.apart(e["at"], alert), kind=e["kind"], what=names.say(e["what"]), files=0, cause=False, cleared=e["kind"] == "change", evidence=None))
        row["files"] += bool(change)
        row["cleared"] &= (suspects.get(e.get("suspect")) or {}).get("verdict") == "CLEARED"
        if e.get("suspect") and e["suspect"] in causes:
            row.update(cause=True, what=names.say(e["what"]), evidence=(suspects.get(e["suspect"]) or {}).get("evidence"))
    fired = words.moment(alert)
    far = lambda r: abs((words.moment(r["at"]) - fired).total_seconds()) if fired and words.moment(r["at"]) else float("inf")
    return _folded(sorted(rows.values(), key=lambda r: r["at"]), "events", lambda r: (0 if r["cause"] or r["kind"] == "alert" else 2 if r["cleared"] else 1, far(r)))


def _suspects(court: dict, names: Names) -> list[dict]:
    found = sorted((court.get("suspects") or {}).items(), key=lambda kv: (kv[0] != court.get("root"), _RANK.get(kv[1]["verdict"], 9), -(kv[1].get("p") or 0)))
    return [dict(id=key, called=words.sentence(names.of(key)), summary=names.say(s["summary"]), why=names.say(words.why(s)), word=words.standing(court, key, s["verdict"]), cleared=s["verdict"] == "CLEARED",
                 chance=s.get("p") is not None and words.chance(s["p"]), evidence=s.get("evidence"), explained_by=s.get("explained_by") and names.say(s["explained_by"]),
                 tests=[dict(asks=words.TESTS.get(t, t), says=words.OUTCOME.get(outcome, outcome), why=names.say((s.get("reasons") or {}).get(t))) for t, outcome in s["tests"].items()]) for key, s in found]


def _claims(package: ApprovalPackage, court: dict, names: Names, records: list[dict]) -> list[dict]:
    """What the Court claims, then what the first look at lineage and logs claims. Text that tries to give orders stays inside its record."""
    flagged = {r["id"] for r in records if r["flagged"]}
    said = [dict(text=names.say(c["text"]), cited=c["cited"], verified=c["status"] == "VERIFIED") for c in court.get("claims") or []]
    said += [dict(text=c["rendered_text"], cited=c["cited_evidence_ids"], verified=True) for c in package.diagnosis.verified_claims]
    return [c | dict(text="A log entry with instruction-like text, withheld here") if flagged & set(c["cited"]) else c for c in said]


def _gaps(package: ApprovalPackage, court: dict, names: Names) -> dict:
    d, whole = package.diagnosis, court.get("uncertainty_bits") or 0
    closure, held = court.get("closure") or {}, court.get("suspect_set")
    missing = list(dict.fromkeys(d.missing_evidence))
    brief = [m for m in missing if len(m) < 40 and "(" not in m and ":" not in m]
    reasons = [*([] if closure.get("passed", True) else closure["reasons"]), *(c["why"] for c in court.get("confidence_caps") or []), *(f"missing: {m}" for m in missing if m not in brief),
               *(f"{f.tool_name} failed: {f.reason}" for f in d.tool_failures)]
    checks = [dict(check=names.say(c["check"]), yes=names.say(c["if_yes"]), no=names.say(c["if_no"]), settles=f"{min(100, 100 * c['bits'] / whole):.0f}%" if whole else "") for c in court.get("next_checks") or []]
    return dict(reasons=[names.say(r) for r in dict.fromkeys(reasons)], brief=words.listed(brief), checks=checks, flags=[names.say(f) for f in package.injection_flags],
                held=held and dict(names=names.all(held["names"]), several=len(held["names"]) > 1, share=f"{100 * held['holds_the_cause']:.0f}%", on=held["measured_on"]))


def _evidence(package: ApprovalPackage, store: dict[str, EvidenceRecord]) -> list[dict]:
    items = [dict(id=e["id"], title=words.RECORD.get(e["kind"], words.sentence(e["kind"])), body=e["detail"], untrusted=e["taint"] != "computed", flagged=False, sha256="") for e in (package.court or {}).get("evidence") or []]
    items += [dict(id=e.evidence_id, title=f"What {e.tool_name} returned", body=e.payload, untrusted=e.taint.value == "untrusted_external",
                   flagged=e.injection_flagged, sha256=e.sha256) for e in store.values()]
    for item in items:
        text = json.dumps(item["body"], indent=2, ensure_ascii=False, default=str)
        item["cut"] = max(len(text) - MAX_EVIDENCE_CHARS, 0)
        item["text"] = text[:MAX_EVIDENCE_CHARS]
    return items
