"""An incident with nothing but readings, log lines and requests: no runs, no recorded changes, no data to replay. The answer is a place, not a cause."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from math import exp, log

from guardrails.injection_guard import is_injection

from .case import SUPPORTS, Case, Suspect
from .decide import BELOW_MEDIUM, LEAD, Finding
from .paths import Path, asks_again, follow
from .said import Said, listen
from .telemetry import LEAD_SECONDS, Reading, grows, rank, seconds, split_name

LISTED = 5
SPEAKS, DOUBLED = 0.5, log(2)  # a cause is named only where the learned signs give one service more than half, or one of its measures at least doubled
WORTH_NAMING = 0.05  # of the belief: a service whose readings look usual is still listed from here on


def only_telemetry(case: Case) -> bool:
    b = case.b
    return (b.telemetry is not None or bool(b.logs) or bool(b.spans)) and not (b.runs or b.has_snapshot) and (not b.changes or case.alert.get("kind") == "service")


def look(case: Case) -> tuple[Finding, list[str]]:
    """The likeliest node and every node out of its usual range, first one first. MEDIUM needs a node whose own resources moved, ahead of all others."""
    b, fired = case.b, case.alert["fired_at"]
    started = seconds(str(case.alert.get("started_at") or fired)) - (0 if case.alert.get("started_at") else LEAD_SECONDS)
    said, ways = _listen(case, started), follow(b.spans, started)
    ranked = rank(b.telemetry, started, said, ways)
    grew = grows(b.telemetry, started) if b.telemetry else {}
    learned = bool(ranked) and ranked[0].belief is not None
    clear = learned and ranked[0].sure
    out = [r for i, r in enumerate(ranked) if r.out or r.rise or r.because or (r.belief or 0) >= WORTH_NAMING or (learned and not clear and i < 2)]
    def put(r: Reading, verdict: str | None = None) -> None:
        sid, at = f"service:{r.node}", _clock(r.since) if r.since is not None else fired
        facts = [r.because] * bool(r.because) + [f"{', '.join(r.out[:3])} left the usual range"] * bool(r.out) + [r.move.text] * bool(r.out or r.rise) + _held(grew, r.node) + _heard(said, r.node) + _seen(ways, r.node)
        what = "; ".join(facts) or "its readings are as usual"
        case.suspects[sid] = Suspect(sid, "shared", r.node, at, what, b.cite("telemetry", dict(node=r.node, measures=r.out, strongest=r.move.text, log_lines=_heard(said, r.node), requests=_seen(ways, r.node), since=at,
                                                                                         first=_first(r, out), own_time=r.since is not None, left=", ".join(r.out[:3]))), family="telemetry",
                                     tests=dict(T1=(SUPPORTS, "happened before the alert"), T10=(SUPPORTS, what)), verdict=verdict or ("PLAUSIBLE" if r is out[0] else "SYMPTOM" if _behind(r, out[0]) else "OPEN"),
                                     explained_by=f"service:{out[0].node}" if verdict is None and r is not out[0] and _behind(r, out[0]) else None, strong=0, support=2)
    for r in out[:LISTED]:
        put(r)
    order = sorted(out, key=lambda r: r.since if r.since is not None else float("inf"))
    lead = next(iter(case.suspects.values()), None)
    if not learned:
        clear = bool(out) and out[0].own and all(_behind(r, out[0]) for r in out[1:])
    if not clear:
        near = [r for i, r in enumerate(out[:3]) if i < 2 or r.belief is None or r.belief >= WORTH_NAMING]
        case.places = [(r.node, r.belief if learned else r.rise) for r in near] if len(near) > 1 and (learned or near[1].rise) else []
    shows = bool(out) and ((out[0].belief or 0) > SPEAKS or out[0].rise >= DOUBLED or bool(out[0].because))
    if not (b.spans or b.logs or (b.telemetry is not None and b.telemetry.series)):  # report 6: an alert and a map name nothing; the answer is "not enough evidence"
        shows = False
    again = {} if shows or not out else asks_again(b.spans, started)
    asker = next(iter(again)) if len(again) == 1 and f"service:{next(iter(again))}" in case.suspects else None
    if asker:  # one service alone now asks a callee again after a good answer: the extra load starts there
        lead, shows = case.suspects[f"service:{asker}"], True
    if shows and _busy_day(b.telemetry, started, ways, said):  # more of the same everywhere, and nothing failing or slowing: a busy hour, not a fault
        shows, asker = False, None
        case.places = []
        for s in case.suspects.values():
            s.verdict = "OPEN"
    second = _second_cause(b.spans, started, ways, lead.target if lead and shows else None, {r.node for r in ranked})
    if not second and SECOND_FROM_PLACES and lead and shows:
        second = _second_place(case, said, out, lead.target)
    if second:  # a separate fault of its own: listed beside the named one, never in its place
        if f"service:{second[0]}" not in case.suspects:
            put(next(r for r in ranked if r.node == second[0]), "PLAUSIBLE")
        case.suspects[f"service:{second[0]}"].verdict = "PLAUSIBLE"
    if lead and shows and DENIED_CALLER and (caller := _denied_caller(case, lead.target, started)):  # the service refusing is doing its job: the caller's key is wrong
        reading = next((r for r in ranked if r.node == caller[0]), None)
        if reading is not None:
            if f"service:{caller[0]}" not in case.suspects:
                put(reading, "PLAUSIBLE")
            refusing = lead
            lead = case.suspects[f"service:{caller[0]}"]
            lead.verdict = "PLAUSIBLE"
            lead.tests["T10"] = (SUPPORTS, caller[1])
            refusing.verdict, refusing.explained_by = "SYMPTOM", lead.id
    node = lead.target if lead and shows else None
    touching, elsewhere = _changes_near(case, node, started)
    for ch in touching:  # a change to the place the evidence points to: a suspect, listed beside the place
        sid = f"change:{ch['id']}"
        case.suspects[sid] = Suspect(sid, "change", ch["target"], ch["at"], ch["summary"], b.cite("change", ch), sub=ch.get("kind"), cid=ch["id"], verdict="PLAUSIBLE", strong=0, support=1,
                                     tests=dict(T10=(SUPPORTS, f"it changed {ch['target']}, where the evidence points")))
    if second and SECOND_CHANGES:  # the second cause's own changes are listed beside it, as the named one's are
        near2, _ = _changes_near(case, second[0], started)
        for ch in near2:
            sid = f"change:{ch['id']}"
            if sid not in case.suspects or case.suspects[sid].verdict != "PLAUSIBLE":
                case.suspects[sid] = Suspect(sid, "change", ch["target"], ch["at"], ch["summary"], b.cite("change", ch), sub=ch.get("kind"), cid=ch["id"], verdict="PLAUSIBLE", strong=0, support=1,
                                             tests=dict(T10=(SUPPORTS, f"it changed {ch['target']}, the second cause")))
        elsewhere = [c for c in elsewhere if c not in near2]
        second_changes = near2
    else:
        second_changes = []
    onset = seconds(lead.at) if lead and shows and lead.at else started
    errors = _own_errors(case, node, started) if node else []
    if errors and FIRST_ERRORS:  # report 11: the trouble began no later than its own first new error line, so a change minutes later can't come before it
        shapes = {re.sub(r"\d+", "#", m[:200]) for m in errors}
        first = min((seconds(e["ts"]) for e in b.logs if e["node"] == node and e["ts"] and seconds(e["ts"]) >= started
                     and re.sub(r"\d+", "#", e["msg"][:200]) in shapes), default=None)
        if first is not None and first < onset:
            onset = first
    early = lambda until: [e["msg"] for e in b.logs if e["node"] == node and e["ts"] and onset <= seconds(e["ts"]) < until and not is_injection(e["msg"])
                           and str(e.get("level") or "").upper() in ("ERROR", "WARN", "WARNING", "FATAL", "CRITICAL")] if node else []
    trigger, how = _the_change(touching, errors, onset, early)
    root = lead if shows else None
    lead_reading = next((r for r in out if r.node == node), None)
    hoards = bool(lead_reading) and any(HOARDS.search(m) for m in lead_reading.out)
    reason_of_its_own = bool(node) and (said.get(node, Said()).own >= 1 or bool(errors) or node in grew or hoards)  # its own new error lines, or memory, disk or handles it takes
    sure = clear and not asker and reason_of_its_own
    if trigger:  # the change to that service that its own words or its timing single out: the change is the cause, the service is where it shows
        root = case.suspects[f"change:{trigger['id']}"]
        root.tests["T1"] = (SUPPORTS, how)
        lead.explained_by = root.id
        sure = clear and not asker and how.startswith("its own error lines")
    monitor = None if shows else _monitor_change(case, started)
    if monitor:  # nothing is wrong at any service, and the alerting itself was changed just before: the alert, not the system, is the likely fault
        sid = f"change:{monitor['id']}"
        root = case.suspects[sid] = Suspect(sid, "change", monitor["target"], monitor["at"], monitor["summary"], b.cite("change", monitor), sub=monitor.get("kind"), cid=monitor["id"],
                                            verdict="PLAUSIBLE", strong=0, support=1, tests=dict(T1=(SUPPORTS, "made shortly before the alert"),
                                                                                                 T10=(SUPPORTS, "it changed the alerting or monitoring, and no service shows trouble")))
    finding = Finding("LIKELY_CAUSE" if (lead and shows) or monitor else "INSUFFICIENT_EVIDENCE", root, LEAD if sure else BELOW_MEDIUM - 0.05 * (not out),
                      missing=[] if touching else ["change history, runs and data: telemetry shows where the fault sits, not why, and nothing can be undone on a copy"])
    if root is not None and not sure and not monitor:
        finding.open_reasons.append(f"{node} is where the trouble shows; nothing in its own records says why it started there, so it may be felt there and caused elsewhere")
    if monitor:
        finding.open_reasons.append(f"no service shows trouble, and the change {monitor['id']} ({str(monitor.get('summary') or '')[:80]}) altered the alerting itself shortly before the alert fired: the alert may be wrong, not the system")
    if asker:
        finding.open_reasons.append(f"named because {asker} alone now asks a callee again after a good answer in {again[asker]:.0%} of its requests, more than before, "
                                    "so the extra load starts there; the readings alone would not name it, so it is not certain")
    if second:
        finding.open_reasons.append(f"a second, separate cause is likely as well: {second[0]} {second[1]}, which the named service does not explain; check both")
    if lead and not shows and _busy_day(b.telemetry, started, ways, said):
        finding.open_reasons.append("more requests reached nearly every service, all by about the same share, and none failed, waited clearly longer or wrote new errors: a busy period, not a fault of one service")
    if lead and not shows:
        finding.open_reasons.append("nothing clearly wrong: no request or log line points at a service and no measure doubled; a reading out of its usual range alone names no cause")
    if trigger:
        finding.open_reasons.append(f"the change {trigger['id']} to {trigger['target']} ({str(trigger.get('summary') or '')[:80]}) is named as the cause: {how}; nothing could be undone on a copy to prove it")
    if [c for c in touching if c is not trigger]:
        listed = "; ".join(f"the change {c['id']} to {c['target']} at {c['at']} ({str(c.get('summary') or '')[:80]})" for c in touching if c is not trigger)
        finding.open_reasons.append(f"{listed} also touched the service the evidence points to; "
                                    f"{'its own error lines state another reason' if errors and not trigger else 'neither its words nor its time single it out'}: listed, not named")
    if second_changes:
        finding.open_reasons.append(f"{listed_changes(second_changes)} changed {second[0]}, the second cause, shortly before its trouble: listed to check, not named")
    if elsewhere:
        finding.open_reasons.append(f"{len(elsewhere)} recorded change{'s' * (len(elsewhere) > 1)} ({', '.join(c['id'] for c in elsewhere[:5])}) touch other services than the one the evidence points to, or came too early; none is taken as the cause")
    if case.places:
        finding.open_reasons.append(f"not sure between {', '.join(n for n, _ in case.places)}")
    if not touching:
        finding.open_reasons.append("no recorded change touched it, so the place is known and the reason is not")
    return finding, [r.node for r in order]


HOARDS = re.compile(r"mem|heap|rss|disk|swap|inode|handle|(^|_)fd|thread|goroutine", re.I)  # resources a service takes for itself: more load alone rarely explains them
PASSED_ON = re.compile(r"upstream|target|\bfrom\b|returned|answered|calling|call to|rpc error|connect|unavailable|refused by", re.I)
MONITOR_FIRES = True  # report 4: name a monitoring change only when it could have made this alert fire
BY_VALUE = True  # report 5: a recorded new value repeated in the errors names the change
BY_MECHANISM = True  # report 4: what a change did, not the words in its title, decides whether it is the cause
TIME_NAMES = False  # a lone change just before, with nothing said against it, is named as the cause (False: listed as the first thing to check)
TRIGGER = 1800  # seconds: a change to the faulty service this soon before its trouble began may be named by its time alone, when nothing contradicts it
NEAR_CHANGE = 24 * 3600  # seconds before the trouble in which a change to the faulty service is a suspect; its time may be wrong
LATE = 6 * 3600  # seconds after: a change recorded this late may still be the cause, if its clock or its record is off
MONITORING = re.compile(r"\b(alert\w*|monitor\w*|threshold\w*|probe\w*|scrape\w*|exporter\w*|dashboard\w*|paging|pager|slo|sli|synthetic\w*|health ?check\w*)\b", re.I)


DENIED_CALLER = True


def _denied_caller(case: Case, server: str, started: float) -> tuple[str, str] | None:
    """When a service's own new errors only say that it denied access, it is doing its job: the fault is in what it was sent. If exactly one
    caller's requests to it are denied, that caller's key, token or rights are wrong, and the caller is the cause. When many callers are denied,
    the server's own access rules changed, and the server stays the cause."""
    from .mechanism import failures, fit
    own = _own_errors(case, server, started)
    if not own or failures(own) != {"access"}:
        return None
    mine, _ = _changes_near(case, server, started)
    if any(fit(c, {"access"}) == 2 and started - RIVAL_WINDOW <= seconds(str(c["at"])) <= started + AFTER_SKEW for c in mine):
        return None  # desk T3: the server's own access rules changed near the start: the refusals are its own doing, not one caller's key
    callers: dict[str, int] = {}
    for e in case.b.logs:
        if not e["ts"] or seconds(e["ts"]) < started or not e["node"] or e["node"] == server or is_injection(e["msg"]):
            continue
        if re.search(rf"\b{re.escape(server)}\b", e["msg"]) and "access" in failures([e["msg"]]):
            callers[e["node"]] = callers.get(e["node"], 0) + 1
    if len(callers) != 1:
        return None
    (caller, n), = callers.items()
    return caller, f"{server} denies access in its own new errors, and {caller} alone is denied when it calls {server} ({n} lines): {caller}'s key or rights are wrong, {server} only refuses them"


def _own_errors(case: Case, node: str, started: float) -> list[str]:
    """The service's own error and warning lines since the trouble began that are new, or at least three times as frequent as before, and that
    name no other service: what the service itself says went wrong."""
    others = {s.service for s in case.b.spans} | {e["node"] for e in case.b.logs if e["node"]}
    others.discard(node)
    before: dict[str, float] = {}
    after: dict[str, float] = {}
    text: dict[str, str] = {}
    first = last = None
    for e in case.b.logs:
        if not e["ts"]:
            continue
        at = seconds(e["ts"])
        first, last = min(first or at, at), max(last or at, at)
        if e["node"] != node or str(e.get("level") or "").upper() not in ("ERROR", "WARN", "WARNING", "FATAL", "CRITICAL") or is_injection(e["msg"]):
            continue
        shape = re.sub(r"\d+", "#", e["msg"][:200])
        n = e["count"] if isinstance(e.get("count"), int) and e["count"] > 0 else 1
        if at < started:
            before[shape] = before.get(shape, 0) + n
        elif not (PASSED_ON.search(e["msg"]) and any(re.search(rf"\b{re.escape(o)}\b", e["msg"]) for o in others if o)):  # a failure passed on from another service is not its own
            after[shape] = after.get(shape, 0) + n
            text.setdefault(shape, e["msg"])
    if first is None:
        return []
    span_before, span_after = max(started - first, 1.0), max(last - started, 1.0)
    rose = [s for s, n in after.items() if s not in before or n / span_after >= 3 * before[s] / span_before]
    return [text[s] for s in sorted(rose, key=lambda s: -after[s])][:20]


def listed_changes(cs: list[dict]) -> str:
    return "; ".join(f"the change {c['id']} at {c['at']} ({str(c.get('summary') or '')[:80]})" for c in cs)


def _first(r: Reading, out: list[Reading]) -> bool:
    """Report 7: "first to leave its usual range" only for a node with a reading out of range, at a time of its own, before every other listed node."""
    return bool(r.out) and r.since is not None and all(o is r or (o.since is not None and o.since > r.since) for o in out[:LISTED])


def _the_change(touching: list[dict], errors: list[str], onset: float, early=None) -> tuple[dict | None, str]:
    """Which change to the service is the cause. What a change did comes first: it must be able to produce the kind of failure that the service's
    own new errors show, and be the only change near the trouble that is. Shared words only add to that, never decide alone (report 4: a harmless
    deploy sharing the error's words was blamed, a guilty one in other words was missed). Time alone names nothing when NAME_BY_TIME is off."""
    from .mechanism import echoed, failures, fit
    after = lambda c: seconds(str(c["at"])) > onset + AFTER_SKEW
    if AFTER_ONSET:  # review F1: a repair made after the trouble began is the answer to it, not its cause; it is listed, never named
        touching = [c for c in touching if not (after(c) and (REMEDY.search(str(c.get("summary") or "")) or MITIGATES.search(str(c.get("summary") or ""))))]
    found, how = _which_change(touching, errors, onset)
    repair_after = lambda c: seconds(str(c["at"])) > onset and REMEDY.search(str(c.get("summary") or ""))  # review R3: a fix logged in the first minutes is never sure
    if found is not None and AFTER_ONSET and early and seconds(str(found["at"])) > onset:
        before = early(seconds(str(found["at"])))  # desk T2: errors written between the start and the change's record
        v = echoed(found, errors)
        same = [m for m in before if failures([m]) & failures(errors)]  # review R1: only earlier failures of the same kind count, not any warning
        if same and v and not any(str(v).lower() in m.lower() for m in same):  # they don't carry its value: the trouble was there before it
            return None, ""
        if before and not v and failures(before) & failures(errors) and fit(found, failures(errors)) != 2:
            return None, ""  # report 11: failures of the same kind came before it, and it can't make them: it didn't start them (one that can make them may be logged late)
    if found is not None and AFTER_ONSET and (seconds(str(found["at"])) > onset or repair_after(found)):  # recorded after the start (desk T2: even by a minute): its clock may be off, but that is not shown, so never sure
        how = f"recorded {max(1, round((seconds(str(found['at'])) - onset) / 60))} minutes after the trouble began there, so only if its recorded time is wrong; {how}"
    return found, how


RIVAL_UPGRADE = True
SILENT_RIVAL = True
VALUE_YIELDS = True
NAME_BOTH = True
TITLE_FAR = True
RIVAL_WINDOW = 4 * 3600  # review R1: an upgrade three hours before is still a rival; a runtime's fault can wait for the right request
LONE_UPGRADE = False  # report 6 asked to name a lone upgrade; on the guard set it blamed harmless near upgrades (near 90 to 51 of 99), a coin toss without a value that ties it, so it is listed
AFTER_ONSET = True
FIRST_ERRORS = True
RARE_NUMBER = True
AFTER_SKEW = 600  # seconds: a change recorded this soon after the start may be one logged a little late
MITIGATES = re.compile(r"^\W*(rais\w*|increas\w*|bump\w*|scal\w* (up|out)|restart\w*|reboot\w*|fail ?over\w*|drain\w*|disabl\w*|turn\w* off|switch\w* off|"
                       r"pause\w*|block\w*|throttl\w*|put\w* back|set\w* .{0,40}\bback\b|return\w* to|go\w* back|downgrad\w*|pin\w* .{0,30}\b(previous|old|last good)\b|"
                       r"re-?enabl\w*|add\w* (capacity|replicas|nodes|headroom))", re.I)  # report 8: a repair that says what was done, not "fix"
REMEDY = re.compile(r"\b(fix\w*|hotfix\w*|revert\w*|roll ?back\w*|restor\w*|mitigat\w*|workaround|undo\w*|recover\w*|patch\w*|"
                    r"(rais|increas|lift|shorten|reduc|lower)\w* .{0,40}\b(after|because of|due to)\b)", re.I)


def _which_change(touching: list[dict], errors: list[str], onset: float) -> tuple[dict | None, str]:
    from .mechanism import acts, echoed, failures, fit, keys
    from .words import bond
    if errors:
        if not BY_MECHANISM:
            return _by_words(touching, errors)
        kinds = failures(errors)
        scored = [(fit(c, kinds), c) for c in touching] if kinds else [(None, c) for c in touching]
        broad = [c for f, c in scored if f == 1 and onset - RIVAL_WINDOW <= seconds(str(c["at"])) <= onset + AFTER_SKEW]
        if SILENT_RIVAL:  # review R1: a change just before the start whose record says nothing of what it did ("Release 4.2.0") could have done anything too
            broad += [c for f, c in scored if f is None and onset - TRIGGER <= seconds(str(c["at"])) <= onset + AFTER_SKEW]
        echo = [(c, v) for c in touching if (v := echoed(c, errors))] if BY_VALUE else []
        if len(echo) == 1:  # report 5: a particular value the change brought in, repeated by the errors, outweighs any title
            c, v = echo[0]
            others = [r for r in broad if r is not c] + [o for f, o in scored if f == 2 and o is not c and onset - 2 * 3600 <= seconds(str(o["at"])) <= onset + AFTER_SKEW]
            said = f"its own error lines since the trouble began repeat {v!r}, the value this change brought in ({errors[0][:80]})"
            weak = kinds and fit(c, kinds) != 2  # desk T4: a name, an id or a host repeated, from a change whose kind can't make these failures
            able = [o for f, o in scored if f == 2 and o is not c and onset - 2 * 3600 <= seconds(str(o["at"])) <= onset + LATE]
            if weak and able and NAME_BOTH:  # the change that can make these failures comes first; the repeated value is listed beside it
                return able[0], _both(able[0], [c, *able[1:]], "what it did can cause the failures in its own error lines")
            if weak and not others:  # alone: named, but a repeated name is not proof, so never sure
                return c, f"the errors since the trouble began repeat {v!r}, the value this change brought in, though what it did isn't known to cause them ({errors[0][:80]})"
            if others and NAME_BOTH:  # report 9: two changes that could both have done it are both named, with the check that tells them apart; never sure
                return c, _both(c, others, said)
            if RIVAL_UPGRADE and others:
                return None, ""
            return c, said
        loose = [(c, v) for c in touching if (v := echoed(c, errors, loose=True)) and onset - TRIGGER <= seconds(str(c["at"])) <= onset] if BY_VALUE and not echo and RARE_NUMBER else []
        if len(loose) == 1 and not [r for r in broad if r is not loose[0][0]]:
            c, v = loose[0]  # report 10: a rare number the change brought in, repeated by its errors without the setting's name: a lead, never sure
            return c, f"the errors since the trouble began repeat {v!r}, a rare number this change brought in shortly before, though they don't name the setting ({errors[0][:80]})"
        if not kinds:
            return None, ""
        able = [c for f, c in scored if f == 2]
        away = lambda c: abs(onset - seconds(str(c["at"])))
        if NAME_BOTH and len(able) > 1:  # report 9: the nearest of two changes that could do it is named, the other beside it with the check that tells them apart
            near = sorted((c for c in able if onset - 2 * 3600 <= seconds(str(c["at"])) <= onset + LATE), key=away)
            if near:
                rivals = [r for r in broad if r not in able and away(r) < away(near[0])]
                if not rivals:
                    return near[0], _both(near[0], [*near[1:], *(c for c in able if c not in near)], "what it did can cause the failures in its own error lines, and it is the nearest such change to the start")
        rivals = [r for r in broad if r not in able]
        if able and rivals and RIVAL_UPGRADE:  # review F2: an upgrade or migration near the trouble could do anything
            if NAME_BOTH and len(able) == 1 and all(away(r) > away(able[0]) for r in rivals):  # report 9: the one that fits is nearer than the rival: named, never sure
                return able[0], _both(able[0], rivals, "what it did can cause the failures in its own error lines")
            return None, ""
        if len(able) > 1:  # two changes that could both do it: the place is named, the changes are listed to check
            near = [c for c in able if onset - 2 * 3600 <= seconds(str(c["at"])) <= onset + LATE]
            able = near if len(near) == 1 else []
        if not able and len(broad) == 1 and LONE_UPGRADE and onset - TRIGGER <= seconds(str(broad[0]["at"])) <= onset + AFTER_SKEW:
            c = broad[0]  # report 6: an upgrade, migration or rewrite, the only change near the trouble, can produce any failure: named, never sure
            return c, f"the only change to it in the half hour before, an upgrade or rewrite that can produce any failure, though nothing ties it to these errors ({errors[0][:80]})"
        if len(able) != 1:
            return None, ""
        c = able[0]
        words = max(bond(str(c.get("summary") or ""), e) for e in errors)
        if not (onset - 2 * 3600 <= seconds(str(c["at"])) <= onset + LATE) and words < 1:  # long before, and nothing but its kind ties it to the errors
            return None, ""
        how = (f"its own error lines since the trouble began show {', '.join(sorted(kinds))} failures, and this change, the only one to it that could cause such failures, "
               f"{'also speaks of the same thing' if words >= 1 else 'is the one near the trouble'} ({errors[0][:80]})")
        if TITLE_FAR and seconds(str(c["at"])) < onset - TRIGGER and acts(dict(summary=keys(c))) is None:  # a fit read from the title alone, long before the trouble: a lead, never sure
            return c, "what its title says it did can cause " + how.split("and this change, ", 1)[1] + "; it was made well before the trouble began"
        return c, how if words >= 1 else "what it did can cause " + how.split("and this change, ", 1)[1]
    near = [c for c in touching if onset - TRIGGER <= seconds(str(c["at"])) <= onset + 60]
    if len(near) == 1 and TIME_NAMES:
        c = near[0]
        return c, f"made {max(0, onset - seconds(str(c['at']))) / 60:.0f} minutes before the trouble began there, the only change to it then; its own records state no other reason"
    return None, ""


def _both(c: dict, others: list[dict], said: str) -> str:
    """Report 9: both named, and the check that tells them apart. Worded so that the answer is never sure."""
    o = others[0]
    title = lambda x: str(x.get("summary") or "")[:60]
    return (f"two changes could have done it: this one ({said}), and {o.get('id')} ({title(o)}){' and others' if len(others) > 1 else ''}; "
            f"check {c.get('id')} first, by undoing it on one instance: if the errors stay, look at {o.get('id')}")


def _by_words(touching: list[dict], errors: list[str]) -> tuple[dict | None, str]:
    """Round 3's rule, kept to compare: the change whose title shares most words with the service's own new errors."""
    from .words import bond
    scored = [(max(bond(str(c.get("summary") or ""), e) for e in errors), c) for c in touching]
    agree = [(s, c) for s, c in scored if s >= 1]
    if not agree:
        return None, ""
    top = max(s for s, _ in agree)
    best = [c for s, c in agree if s == top]
    strong = "its own error lines since the trouble began speak of the same thing as this change" if top >= 2 else "one word of its own new error lines is also in this change, a weak link"
    return best[0], f"{strong} ({errors[0][:80]})"


def _monitor_change(case: Case, started: float) -> dict | None:
    """A change to alerting or monitoring itself in the two hours before the alert, when it is the only such change."""
    fired = seconds(str(case.alert["fired_at"]))
    found = [c for c in case.b.changes or [] if MONITORING.search(f"{c.get('summary') or ''} {c.get('target') or ''} {c.get('file') or ''}")
             and fired - 2 * 3600 <= seconds(str(c["at"])) <= fired]
    if MONITOR_FIRES:  # report 4: a change that only mentions monitoring is not one that made this alert fire
        found = [c for c in found if _could_fire(c, case.alert)]
    return found[0] if len(found) == 1 else None


ALERT_EDIT = re.compile(r"\b(threshold\w*|alert(ing)? rule\w*|rule\w*|condition\w*|sensitiv\w*|evaluation\w*|window\w*|for \d+ ?(s|m|min|minutes|seconds)\b|"
                        r"severit\w*|percent\w*|percentile|p9\d|budget|burn rate|baseline|limit\w*|trigger\w*|fire\w*|page\w* when)\b", re.I)
ALERT_ACT = re.compile(r"\b(lower\w*|rais\w*|tighten\w*|loosen\w*|chang\w*|set\w*|add\w*|new|enabl\w*|turn\w* on|reduc\w*|increas\w*|decreas\w*|shorten\w*|replac\w*|switch\w*)\b", re.I)


def _could_fire(change: dict, alert: dict) -> bool:
    """Whether a change to monitoring could have made this alert fire: it changes when an alert fires (a threshold, a rule, a window), and what it
    changes is about this alert (its words or its name), or it names no other alert."""
    from .words import bond
    text = str(change.get("summary") or "")
    if not (ALERT_EDIT.search(text) and ALERT_ACT.search(text)):
        return False
    about = " ".join(str(alert.get(k) or "") for k in ("name", "summary", "description", "metric", "title", "labels"))
    return not about.strip() or bond(text, about) >= 1 or str(alert.get("name") or "~").lower() in text.lower()


def _changes_near(case: Case, node: str | None, started: float) -> tuple[list[dict], list[dict]]:
    """Recorded changes split in two: those made to the service the evidence points to, in the hours before the trouble began, and all others.
    The place comes from the evidence first; a change counts only where it could touch that place at that time."""
    changes = list(case.b.changes or [])
    if not changes:
        return [], []
    near = []
    for c in changes:
        at = seconds(str(c["at"]))
        names = {str(c.get("target") or "").lower(), *(str(r).lower() for r in c.get("reaches") or [])}
        touches = node is not None and (node.lower() in names or re.search(rf"\b{re.escape(node.lower())}\b", str(c.get("summary") or "").lower()) is not None)
        if touches and started - NEAR_CHANGE <= at <= started + LATE:
            near.append(c)
    return near, [c for c in changes if c not in near]


SECOND_FROM_PLACES = True
OWN_MANY = 10  # new error lines of its own that a second place needs before it is called a second cause


def _second_place(case: Case, said: dict[str, Said], out: list[Reading], named: str) -> tuple[str, str] | None:
    """When the evidence cannot choose between two places, the other one is a second cause of its own if it writes many new errors of its own,
    few of them about the named one, and its readings did not move after the named one's on borrowed trouble alone."""
    lead = next((r for r in out if r.node == named), None)
    for n, _ in case.places:
        if n == named:
            continue
        s, r = said.get(n, Said()), next((x for x in out if x.node == n), None)
        if s.own >= OWN_MANY and s.blames.get(named, 0) * 2 <= s.own and r is not None and lead is not None and not _behind(r, lead):
            return n, f"writes {s.own:.0f} new errors of its own, few of them about {named}, and its trouble did not start after {named}'s"
    return None


SECOND_CHANGES = True  # list the second cause's own recent changes beside it


def _second_cause(spans, started: float, ways: dict[str, Path], named: str | None, known: set[str]) -> tuple[str, str] | None:
    """Two faults can start together. Another service counts as a second cause only where its own work holds a large part of the lost time,
    or failures start there, and this is new: its own failures or its own time grew against before. A service that only asks the named one
    and fails with it is a symptom, not a second cause."""
    if not named:
        return None
    def own(n: str, after: bool) -> tuple[float, float]:
        got = [s for s in spans if s.service == n and (s.start >= started) == after]
        return (sum(s.failed and not s.refused for s in got) / len(got), sorted(s.seconds for s in got)[len(got) // 2]) if got else (0.0, 0.0)
    traces: dict[str, list] = {}
    for s in spans:
        traces.setdefault(s.trace, []).append(s)
    with_named = lambda n: [x for x in traces.values() if any(s.service == n and s.failed and s.start >= started for s in x)]
    on_named = lambda n: sum(1 for x in with_named(n) if any(s.service == named and s.failed for s in x))
    best = None
    for n, p in ways.items():
        if n == named or n not in known:
            continue
        work, fails = max(p.gained, p.stalls), p.begins
        if max(work, fails) < 1 / 3 or (work < 1 / 3 and (named in p.whom or on_named(n) >= len(with_named(n)) / 2)):  # it asks the named one, or fails with it: a symptom
            continue
        if named in p.whom and not _slow_without(n, named, traces, started):  # it asks the named one: only time lost where the named one answered well is its own
            continue
        (fb, tb), (fa, ta) = own(n, False), own(n, True)
        new = (fails >= 1 / 3 and fa >= 0.1 and fa > 2 * fb + 0.02) or (work >= 1 / 3 and tb > 0 and ta >= 2 * tb)
        if new and (best is None or max(work, fails) > best[1]):
            best = (n, max(work, fails), "does most of the standing still" if work >= fails else "is where failures start")
    return (best[0], best[2]) if best else None


def _slow_without(n: str, named: str, traces: dict[str, list], started: float) -> bool:
    """Is n slow even in the requests where the named service answered well? Then its lost time is its own, not the named one's."""
    before = sorted(s.seconds for x in traces.values() for s in x if s.service == n and s.start < started)
    clean = sorted(s.seconds for x in traces.values() if any(c.service == named and not c.failed for c in x) and not any(c.service == named and c.failed for c in x)
                   for s in x if s.service == n and s.start >= started)
    return len(before) >= 5 and len(clean) >= 5 and clean[len(clean) // 2] >= 2 * before[len(before) // 2]


BUSY, EVERYWHERE, EVENLY, CALM = log(1.3), 0.8, log(1.3), log(1.5)  # load up by 30% at four services in five, within 30% of each other, and no wait up by half


def _busy_day(t, started: float, ways: dict[str, Path], said: dict[str, Said]) -> bool:
    """More requests at nearly every service, all by about the same share, while no service fails more, waits clearly longer, or writes
    new error lines: the load came from outside and every service carried it. No one service is the cause, so none is named."""
    if t is None or any(max(p.gained, p.late, p.begins, p.missing, p.cut, p.stalls, p.spoils, p.refused) >= 1 / 3 or p.asks for p in ways.values()):
        return False
    if any(s.trouble or s.down for s in said.values()):
        return False
    cut = next((i for i, x in enumerate(t.times) if x >= started), len(t.times))
    rises: dict[str, dict[str, float]] = {}
    for column, values in t.series.items():
        node, measure = split_name(column)
        before, after = [v for v in values[:cut] if v is not None], [v for v in values[cut:] if v is not None]
        if len(before) < 3 or len(after) < 3:
            continue
        b, a = sum(before) / len(before), sum(after) / len(after)
        kind = "load" if "workload" in measure or "request" in measure else "error" if "error" in measure else "wait" if "latency" in measure or "duration" in measure else None
        if kind == "error" and a > b + max(0.1 * b, 0.05):
            return False
        if kind in ("load", "wait") and b > 0:
            rises.setdefault(node, {})[kind] = log(max(a, 1e-9) / b)
    load = [r["load"] for r in rises.values() if "load" in r]
    if len(load) < 3 or sum(x >= BUSY for x in load) < EVERYWHERE * len(rises) or any(r.get("wait", 0.0) >= CALM for r in rises.values()):
        return False
    up = [x for x in load if x >= BUSY]
    return max(up) - min(up) <= EVENLY


def _listen(case: Case, started: float) -> dict[str, Said]:
    """The log lines, counted. A line that tries to give instructions is evidence of nothing but itself."""
    b = case.b
    lines = [(seconds(e["ts"]), e["node"], e["level"], e["msg"], max(e["count"], 0) if isinstance(e.get("count"), int) else 1) for e in b.logs if e["ts"] and not is_injection(e["msg"])]
    return listen(lines, started, {n for _, n, _, _, _ in lines if n} | {split_name(c)[0] for c in (b.telemetry.series if b.telemetry else ())} | {s.service for s in b.spans} | set(b.jobs))


def _heard(said: dict[str, Said], node: str) -> list[str]:
    s = said.get(node, Said())
    own, by = s.own, sorted(n for n, s in said.items() if n != node and s.blames.get(node, 0) > 0)
    return [f"{own:.0f} new errors of its own in the log"] * (own >= 1) + [f"blamed in the new errors of {len(by)} other{'s' * (len(by) > 1)}"] * bool(by) + ["was stopped, killed or cut off"] * bool(s.down) + ["was started"] * bool(s.up) + [f"writes {exp(s.louder):.1f} times as many lines as before without reporting trouble"] * bool(s.louder)


def _held(grew: dict[str, float], node: str) -> list[str]:
    return [f"holds on to more and more: {exp(grew[node]):.1f} times its usual memory or disk at the end"] if node in grew else []


def _seen(ways: dict[str, Path], node: str) -> list[str]:
    """What the requests show, where it is at least a tenth of the whole."""
    p = ways.get(node, Path())
    said = ((p.gained, "of the time that requests lose is lost in its own work"), (p.late, "of the time that requests lose passes after its answers"), (p.begins, "of the failed requests fail first here"),
            (p.missing, "of the failed requests fail where it should have been reached"), (p.refused, "of the failed requests fail where it asks and is refused"),
            (p.stalls, "of the time in which requests stand still far longer than ever is lost in its own work"), (p.spoils, "of the failed requests fail at different askers right after it answered"),
            (p.cut, "of the failed requests fail because it alone does not reach a service that others reach"), (p.closed, "of the failed requests fail because it refuses everybody who asks"))
    return [f"each of its requests asks others {exp(p.asks):.1f} times as often as before"] * bool(p.asks) + [f"{share:.0%} {what}" for share, what in said if share >= 0.1]


def _behind(r: Reading, lead: Reading) -> bool:
    """It moved later than the lead, and not on resources of its own."""
    return not r.own and lead.since is not None and (r.since is None or r.since >= lead.since)


def _clock(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
