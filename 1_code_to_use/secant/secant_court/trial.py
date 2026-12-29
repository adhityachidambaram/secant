"""Put every suspect through the same tests, cheapest first. A test can clear a suspect, support it, or say it cannot tell."""
from __future__ import annotations

import re

from .case import CLEARED, NOT_TESTABLE, STRONG, SUPPORTS, Case, Suspect
from .contract import add_alternatives
from .mend import damaged_tables, entry_tables, mend_tables
from .repair import RESTORED, weigh
from .replay import was_replayed
from .telemetry import LEAD_SECONDS, rank, seconds
from .undo import NO_PROOF, find_undos, join_quiet_edits
from .words import bond, family, only_gives, quotes_error, seconds_between, signature, tokens

CLOCK_SKEW_S = 120
_WRITES = re.compile(r"\b(truncate|delete from|drop table|overwrote|overwrite|insert into|reloaded|replaced)\b", re.I)


REPORT_RUN = True  # report 5: judge a late edit against the last run of the job that wrote the number, not only its own job's
TIME_WHEN_CHANGED = True  # report 4: when today's data no longer gives the published number, the recorded time is not overruled


class Trial:
    def __init__(self, case: Case) -> None:
        self.case, self.b = case, case.b
        self.trouble = [entry for entry in self.b.logs if self.b.of_incident(entry["ts"]) and entry["level"] in ("WARN", "ERROR") and entry["node"] in case.path]
        self.footprint = self._write_footprint()
        self._words = [tokens(entry["msg"]) for entry in self.trouble]
        self.readings = self._left_their_range_first()

    def _write_footprint(self) -> dict[str, set[str]]:
        """A job whose own log says it wrote to a table is upstream of whatever reads that table, whatever the lineage map says."""
        found: dict[str, set[str]] = {}
        names = {t: re.compile(rf"\b{re.escape(t)}\b") for t in self.case.path_tables}
        for entry in self.b.logs:
            if (entry["ts"][:10] <= self.case.day or self.b.of_incident(entry["ts"])) and _WRITES.search(entry["msg"]):
                for table, pattern in names.items():
                    if pattern.search(entry["msg"]):
                        found.setdefault(entry["node"], set()).add(table)
        return found

    def _left_their_range_first(self) -> dict[str, str]:
        """Nodes whose own readings left their usual range before any job failed. It is support, never proof: a reading says where, not why."""
        failed = min((r["start"] for r in self.case.bad_runs if r["start"]), default=None)
        if self.b.telemetry is None or failed is None:
            return {}
        found = rank(self.b.telemetry, seconds(failed) - LEAD_SECONDS)
        return {r.node: f"its own {r.move.text}, {round((seconds(failed) - r.since) / 60)} min before the first failure"
                for r in found if r.own and r.since is not None and r.since <= seconds(failed)}

    def run(self) -> None:
        for s in self.case.suspects.values():
            self._try(s)
            self.b.ctx.tell("tested", id=s.id, tests={t: outcome for t, (outcome, _) in s.tests.items()})
        if self.case.court and "T5" not in self.case.disable:
            if find_undos(self.case):
                add_alternatives(self.case)
                mend_tables(self.case, damaged_tables(self.case))
                self.case.look_for_pairs = sum(sid in self.case.options for sid in self.case.undos) > 3  # with that many edits a group of three can fit by chance
                done = weigh(self.case)
                if not (done and self.case.worlds.best_is_exact) and not self.case.look_for_pairs:
                    self.case.look_for_pairs = True
                    done = weigh(self.case)
                if not (done and self.case.worlds.best_is_exact) and join_quiet_edits(self.case):
                    done = weigh(self.case)
                if not done:
                    mend_tables(self.case, entry_tables(self.case))
                    weigh(self.case)
            if repair := self.case.repair:
                self.b.ctx.tell("replayed", replays=self.b.ctx.replays, repair=repair.status, members=repair.members)
            self._runs_without_undoing_it()
            self._usual_range_is_no_proof()
        for s in self.case.suspects.values():
            for name in self.case.disable:
                s.tests.pop(name, None)
            _judge(self.case, s)
        if fits := self.case.only_one_that_fits():
            _judge(self.case, fits)
        for s in self.case.suspects.values():
            self.b.ctx.tell("suspect", id=s.id, verdict=s.verdict)

    def _try(self, s: Suspect) -> None:
        case = self.case
        s.tests["T1"] = self._timing(s)
        jobs = case.target_jobs(s)
        on_path = [j for j in jobs if j in case.path]
        written = s.wrote = sorted({t for j in jobs for t in self.footprint.get(j, ())})
        s.tests["T2"], on_path = self._lineage(s, jobs, on_path, written)
        if case.court:
            outputs = written if written and not any(j in case.path for j in jobs) else case.outputs(on_path or jobs)
            if s.sub == "data_source" and s.target not in self.b.jobs:
                outputs = [s.target]
            s.tests["T3"] = self._output(outputs)
            self._novelty_and_siblings(s)
            if outcome := self._precedent(s):
                s.tests["T6"] = outcome
        if s.kind == "change" and "LINK" not in case.disable:
            self._link(s, set(jobs) | set(on_path))
        if s.kind != "change" and (own := self.readings.get(s.target)):
            s.tests["T10"] = (SUPPORTS, own)

    def _timing(self, s: Suspect) -> tuple[str, str]:
        fired = self.case.alert["fired_at"]
        if s.at <= fired and (late := self._after_its_run(s, fired)):  # one recorded time against the data: the data decides, else a conflict
            return late
        if s.at <= fired:
            return SUPPORTS, "happened before the alert"
        if seconds_between(s.at, fired) <= CLOCK_SKEW_S:
            return NOT_TESTABLE, f"within {CLOCK_SKEW_S} s after the alert: clocks may disagree"
        return CLEARED, "happened after the alert"

    def _after_its_run(self, s: Suspect, fired: str) -> tuple[str, str] | None:
        """A cause comes before its effect, but a recorded time can be wrong: changes are logged late and jobs are run again by hand. If the job
        that the change acts on last ran before it, the published number itself decides where it can: when the query with the edit undone
        reproduces the published number, the edit was not in place and is ruled out; when only the query as exported reproduces it, the edit
        was in place and its recorded time is wrong. Otherwise the two records disagree: a conflict to report, never a clearing."""
        if s.kind != "change" or s.target not in self.b.jobs:
            return None
        said = None
        runs = [r for r in self.case.day_runs if r["job"] == s.target and r["status"] in ("SUCCESS", "FAILED")]
        before_alert = [r for r in runs if r.get("start") and r["start"] <= fired]
        if runs and before_alert and all(r.get("start") for r in runs) and not any(r["start"] >= s.at for r in before_alert):
            said = f"made at {s.at}, after {s.target} last ran at {max(r['start'] for r in before_alert)}, with no later run recorded before the alert"
        report = self.case.node  # report 5: whatever job it changed, an edit after the last run of the job that wrote the number cannot have made that number
        wrote = [r for r in self.case.day_runs if r["job"] == report and r.get("start") and r["start"] <= fired and r["status"] in ("SUCCESS", "FAILED")]
        if said is None and REPORT_RUN and wrote and s.at > max(r["start"] for r in wrote):
            said = f"made at {s.at}, after {report}, which wrote the published number, last ran at {max(r['start'] for r in wrote)}"
        if said is None:
            return None
        in_place = self._in_place(s)
        if in_place is False:
            return CLEARED, f"{said}; with it undone the query gives the published number, so it was not in place when the number was made"
        if in_place is True:
            return SUPPORTS, f"{said}; but only the query with it in place gives the published number, so it was in place and its recorded time is wrong"
        if TIME_WHEN_CHANGED:  # review F4: time says after the run, and the data can't say otherwise: a conflict to report; it is neither cleared nor ever certain
            why = ("neither version of the query gives the published number from today's data, so the data has changed since the run"
                   if in_place == "changed" else "the data can't tell whether it was in place")
            self.case.time_conflict[s.id] = f"{said}; {why}: its recorded time and the data are in conflict, so it can't be certain"
        return None

    def _in_place(self, s: Suspect) -> bool | str | None:
        """Which version of the query made the published number: True with the edit, False without it, None when the data cannot tell."""
        from .edits import undo_edit
        from .replay import FIDELITY, near, run_sql
        ch = next((c for c in self.b.changes if f"change:{c['id']}" == s.id), None)
        observed = self.case.alert.get("observed")
        current = self.b.sql.get(s.target)
        if not ch or observed is None or not current or not ch.get("before") or not ch.get("after"):
            return None
        undone = undo_edit(current, ch["before"], ch["after"])
        if undone is None:
            return None
        day = self.case.day
        with_it, err1 = run_sql(self.b, current, day, job=s.target)
        without, err2 = run_sql(self.b, undone, day, job=s.target)
        if err1 or err2 or with_it is None or without is None:
            return None
        made_with, made_without = near(with_it, observed, FIDELITY), near(without, observed, FIDELITY)
        if not made_with and not made_without:
            return "changed"
        return True if made_with and not made_without else False if made_without and not made_with else None

    def _lineage(self, s: Suspect, jobs: list[str], on_path: list[str], written: list[str]) -> tuple[tuple[str, str], list[str]]:
        if on_path:
            return (SUPPORTS, f"on the path via {on_path[0]}"), on_path
        if written:
            return (SUPPORTS, f"its job's own log says it wrote to {written[0]}, which the path reads"), on_path
        if s.kind == "change" and self.b.used_by.get(s.target) == [] and not jobs:
            return (CLEARED, f"no job uses {s.target}, as stated in used_by.json"), on_path
        if s.kind == "change":
            words = tokens(s.summary)
            if entry := next((e for e, w in zip(self.trouble, self._words) if len(words & w) >= 2), None):
                return (SUPPORTS, f"names a component that {entry['node']} logs about on the incident day"), [entry["node"]]
            if not jobs and s.target not in self.b.metrics and "PLAT" not in self.case.disable:
                s.unplaced = s.says("T1") != CLEARED
                return (NOT_TESTABLE, f"{s.target} is not in the lineage map, so what it reaches is unknown"), on_path
        return (CLEARED, "not upstream of the alerted output"), on_path

    def _output(self, tables: list[str]) -> tuple[str, str]:
        """Does anything this suspect produces look different from healthy days?"""
        case, normal = self.case, []
        for table in tables:
            why = case.abnormal(table)
            if table in case.report_inputs and case.alert["kind"] == "value_mismatch":
                why = why or "feeds the mismatched metric"
            if why:
                return SUPPORTS, f"{table}: {why}"
            normal.append(why is False)
        return (CLEARED, "its outputs match healthy days") if normal and all(normal) else (NOT_TESTABLE, "no metrics for its outputs")

    def _novelty_and_siblings(self, s: Suspect) -> None:
        case, b = self.case, self.b
        if s.family and b.logs:
            seen = any(r["day"] != case.day and r["status"] != "SUCCESS" and signature(r["error"]) == s.family for r in b.runs)
            s.tests["T3n"] = (CLEARED, "same error appeared on healthy days") if seen else (SUPPORTS, "error type never seen on healthy days")
        if s.kind == "shared" and len(users := case.target_jobs(s)) > 1:
            failing = len(case.failing_users(s))
            s.tests["T4"] = (SUPPORTS, f"{failing} of {len(users)} jobs sharing it fail the same way") if failing > 1 else (CLEARED, "other jobs sharing it are healthy")
        if s.kind == "change" and s.sub == "permission":
            refused = sum(family(r["error"]) == "access" and not only_gives(s.summary, r["error"]) for r in case.bad_runs)
            if refused > 1:
                s.tests["T4"] = (SUPPORTS, f"{refused} jobs hit the same access error")

    def _runs_without_undoing_it(self) -> None:
        """The build fails on the copy as it did on the platform, and one exact undo makes it run. Every other change was still in place then,
        so words it shares with the error are no mechanism. When the number is right as well, there is nothing left to blame on it."""
        case, repair = self.case, self.case.repair
        if case.now is not None or not repair or repair.value is None or not case.worlds.best_is_exact:
            return
        for s in case.suspects.values():
            if s.says("LINK") != SUPPORTS or s.id in case.undo_of or s.says("T5") or not was_replayed(self.b, s.linked_job, repair.members):
                continue
            runs = f"with {' and '.join(repair.members)} undone, {s.linked_job} runs on the copy"
            if repair.status == RESTORED and case.worlds.restores(case.worlds.best):
                s.tests["T5"] = (CLEARED, f"{runs} and the total {'equals the ledger' if case.has_ledger else 'is at its usual level'}, this change still in place")
            else:
                s.tests["LINK"] = (NOT_TESTABLE, f"{runs}, this change still in place, so the words it shares with the error are no mechanism")

    def _usual_range_is_no_proof(self) -> None:
        """A fault can hide inside a table's usual daily range. A measured effect on the total outranks that range, and so does a changed
        query whose effect could not be measured, whatever kept the replay from measuring it (a step without a stored query, a table changed since)."""
        for s in self.case.suspects.values():
            if s.says("T3") == CLEARED and s.says("T8") == SUPPORTS:
                s.tests["T3"] = (NOT_TESTABLE, "its outputs stay inside their usual range, but the number comes back when what it wrote is repaired")
            if s.says("T3") == CLEARED and s.says("T5") not in (CLEARED, "") and (s.moves_total or NO_PROOF in s.tests["T5"][1] or s.sub == "sql"):
                s.tests["T3"] = (NOT_TESTABLE, f"its outputs stay inside their usual range, but {'undoing it moves the total' if s.moves_total else 'its replay proves nothing'}")

    def _precedent(self, s: Suspect) -> tuple[str, str] | None:
        """A past incident with the same signature. Support only: history never convicts on its own."""
        mine, match = set(re.findall(r"[a-z0-9]{3,}", s.words.lower())), None
        for past in self.b.past:
            words = set(re.findall(r"[a-z0-9]{3,}", str(past.get("signature") or "").lower()))
            if words and len(words & mine) / len(words) >= 0.6:
                match = (SUPPORTS, f"matches past incident {past['id']}")
        return match

    def _link(self, s: Suspect, reach: set[str]) -> None:
        """Does the change name what the error names, on a job it can reach?"""
        case, b = self.case, self.b

        def reached(job: str) -> bool:
            return job in reach or bool(reach & b.ancestors(job))
        errors = [(r["job"], r["error"]) for r in case.bad_runs if reached(r["job"])] + [(e["node"], e["msg"]) for e in self.trouble if reached(e["node"])]
        found = [(job, text, how) for job, text in errors if (how := case.tied(s, text))]
        if not found:
            return
        job, text, how = max(found, key=lambda f: bond(s.summary, f[1]))
        first_seen = min((r["start"] for r in b.runs if r["error"] and quotes_error(s.summary, r["error"])), default=None)
        if quotes_error(s.summary, text) and first_seen and s.at < first_seen:
            s.tests["LINK"] = (NOT_TESTABLE, "the change quotes an error before that error ever happened; quoted text is not a mechanism")
            b.flags.append(f"{s.id}: text quotes an error that had not happened yet (possible misdirection)")
            return
        s.model_link, s.linked_job, s.bond = how == "model", job, bond(s.summary, text)
        s.tests["LINK"] = (SUPPORTS, f"{'a model proposed this link, not proof: ' if s.model_link else ''}the change names what the error on {job} names")
        if not s.linked:
            s.tests["LINK"] = (SUPPORTS, f"the change shares {'a single word' if s.bond >= 1 else 'no word, only its subject,'} with the error on {job}: a hint")
        if s.says("T3") == CLEARED and job in {r["job"] for r in case.bad_runs}:
            # a change can break access to healthy data (an index, credentials, a path): content checks cannot clear it
            s.tests["T3"] = (NOT_TESTABLE, "its data looks healthy, but the failing job's error names it; it may break access, not content")


def _judge(case: Case, s: Suspect) -> None:
    supports = [t for t, (outcome, _) in s.tests.items() if outcome == SUPPORTS]
    strong = [t for t in supports if t in STRONG]
    s.strong, s.support = len(strong), len(supports)
    if s.unplaced:
        s.verdict = "UNPLACED"
    elif any(outcome == CLEARED for outcome, _ in s.tests.values()):
        s.verdict = "CLEARED"
    elif len(supports) >= 2 and (strong or not case.court):
        s.verdict = "CONFIRMED" if not case.court or s.kind != "change" or s.has_mechanism else "PLAUSIBLE"
    else:
        s.verdict = "NOT_TESTABLE" if any(outcome == NOT_TESTABLE for outcome, _ in s.tests.values()) else "OPEN"
