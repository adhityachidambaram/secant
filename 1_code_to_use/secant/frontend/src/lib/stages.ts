import type { Incident, ReasoningTrace, Run, RunEvent } from "../types/api.ts";
import { approvalOf, courtOf, isCalm } from "./incident.ts";
import { BAND, DECISION, RUN, amount, count, finding, list, moment, nameOf, names, sentence } from "./words.ts";

export interface StageFact { key: "observe" | "investigate" | "diagnose" | "recommend" | "stop"; state: "done" | "now" | "waits" | "ahead" | "skipped"; fact: string; more?: string }

// The five stages of a finished investigation, each with what it found.
export function stagesOf(incident: Incident): StageFact[] {
  const court = courtOf(incident), { alert, findings } = incident.picture, unusual = findings.length, plan = incident.package.remediation_recommendation, replays = court.usage?.replays ?? 0, approval = approvalOf(incident);
  const suspects = Object.keys(court.suspects ?? {}).length, tests = Object.values(court.suspects ?? {}).reduce((n, s) => n + Object.keys(s.tests).length, 0);
  return [
    { key: "observe", state: "done", fact: alert.observed === null ? "The report is missing" : unusual ? `${count(unusual, "thing")} out of the ordinary` : `Reported ${amount(alert.observed)}`, more: alert.fired_at ? `Alert ${moment(alert.fired_at)}` : undefined },
    { key: "investigate", state: "done", fact: `${count(suspects, "suspect")} on the list`, more: `${count(court.evidence?.length ?? 0, "piece")} of evidence, ${count(tests, "test")}` },
    { key: "diagnose", state: "done", fact: `${finding(incident.verdict, incident.band)}${incident.band === "LOW" ? "" : `, ${BAND[incident.band]}`}`, more: replays ? `${count(replays, "replay")} on a read-only copy` : "Nothing to replay for this kind of failure" },
    plan?.steps.length
      ? { key: "recommend", state: "done", fact: `${count(plan.steps.length, "step")} prepared${plan.risk ? `, ${plan.risk.level.toLowerCase()} risk` : ""}`, more: plan.replay ? (plan.replay.passes ? "Tried on the copy: it works" : "Tried on the copy: not enough") : "Not carried out" }
      : { key: "recommend", state: "skipped", fact: "No repair proposed", more: isCalm(incident) ? "There is nothing to repair" : incident.package.scope_level === 1 ? "Level 1 stops at the cause" : "No cause is settled well enough" },
    { key: "stop", state: incident.status === "waiting" ? "waits" : "done", fact: approval.word, more: incident.status === "waiting" ? "Secant can't go further by itself" : undefined },
  ];
}

export interface InvestigationStep { key: string; title: string; note: string; at: string | null; person: boolean; done: boolean }
const TOOL: Record<string, string> = {
  get_metrics: "measurements", get_lineage: "the pipeline map", get_logs: "logs", get_metadata: "table layouts", fetch_git_diffs: "commits", read_source_data: "source rows", read_config: "settings", search_incidents: "past incidents",
};

// How the investigation went, from its hash-chained trace: from the first look to the person who decided.
export function processOf(incident: Incident, trace: ReasoningTrace | undefined): InvestigationStep[] {
  const steps = trace?.steps ?? [], court = courtOf(incident), at = (test: (s: ReasoningTrace["steps"][number]) => boolean) => steps.find(test)?.timestamp ?? null, last = (start: string) => steps.findLast((s) => s.action.startsWith(start))?.timestamp ?? null;
  const read = [...new Set(steps.filter((s) => s.phase === "investigate" && s.tool_name).map((s) => TOOL[s.tool_name ?? ""] ?? (s.tool_name ?? "").replaceAll("_", " ")))], suspects = Object.entries(court.suspects ?? {});
  const replayed = suspects.filter(([, s]) => ["T5", "T8", "T9"].some((t) => t in s.tests)).length, gone = suspects.filter(([, s]) => s.verdict === "CLEARED").length, rows: InvestigationStep[] = [];
  const add = (key: string, title: string, note: string, when: string | null, person = false, done = true) => rows.push({ key, title, note, at: when, person, done });
  add("observe", "Observation", steps.find((s) => s.phase === "observe") ? sentence((steps.find((s) => s.phase === "observe")?.action ?? "").replace("classified:", "looks like ").replace(/\b\d\d_/, "").replaceAll("_", " ")) : "The alert was opened", at((s) => s.phase === "observe"));
  add("collect", "Evidence collected", `${read.length ? `Read ${list(read)}. ` : ""}${count(court.usage?.read_queries ?? 0, "read-only query", "read-only queries")} on the copy`, at((s) => s.phase === "investigate"));
  add("suspects", "Suspects identified", `${count(suspects.length, "suspect")} put on the list`, at((s) => s.action.startsWith("hypothesis_opened")));
  add("replay", "Replay experiments", court.usage?.replays ? `The report was rebuilt ${count(court.usage.replays, "time")}. ${count(replayed, "suspect")} undone or repaired on the copy` : "This kind of failure can't be replayed from stored queries", at((s) => /^test:.*:(T5|T8|T9):/.test(s.action)) ?? last("test:"));
  add("verify", "Causal checks", `${count(gone, "suspect")} ruled out, ${count(suspects.filter(([, s]) => s.verdict === "SYMPTOM").length, "suspect")} found to be downstream`, last("hypothesis_closed"));
  add("verdict", "Verdict", `${finding(incident.verdict, incident.band)}${names(incident.verdict) && court.root ? `: ${list((court.causes?.length ? court.causes : [court.root]).map((c) => nameOf(c, incident.picture.changes)))}` : ""}`, last("court:"));
  add("gate", "Stopped for a person", "Secant ends here. It has no way to change the platform", at((s) => s.phase === "gate"));
  for (const d of incident.decisions) add(`decision-${d.at}`, `${DECISION[d.decision]} by ${d.reviewer}`, d.reason, d.at, true);
  for (const c of incident.checks_after) add(`check-${c.run_id}`, "Checked again after the fix", c.status === "FIXED" ? "Every planned check passes on the new data" : c.status === "NOT_FIXED" ? "At least one planned check fails" : "Some checks could not be read", c.at);
  if (incident.status === "waiting") add("person", "A person decides", "Nobody has decided yet", null, true, false);
  return rows;
}

// The same five stages while a run is under way, read from the events it streams.
export function liveStages(run: Run, events: RunEvent[]): StageFact[] {
  const has = (...stages: string[]) => events.some((e) => stages.includes(e.stage)), last = (stage: string) => events.findLast((e) => e.stage === stage)?.detail, ended = !["queued", "running"].includes(run.state);
  const found = events.find((e) => e.stage === "scan" && Array.isArray(e.detail.found))?.detail.found as string[] | undefined, verdict = last("verdict") as { verdict: Incident["verdict"]; band: Incident["band"] } | undefined, replayed = last("replayed") as { replays: number } | undefined;
  const tested = new Set(events.filter((e) => e.stage === "tested").map((e) => String(e.detail.id))).size, quiet = run.state === "quiet", reached = [true, has("investigate", "tested", "route"), has("replayed", "weighed", "verdict"), has("verdict"), has("gate")], now = ended ? 5 : reached.lastIndexOf(true);
  const state = (i: number): StageFact["state"] => (quiet && i > 0 ? "skipped" : i < now || (ended && reached[i]) ? "done" : i === now ? "now" : "ahead");
  return [
    { key: "observe", state: state(0), fact: found ? (found.length ? `${count(found.length, "thing")} out of the ordinary` : "Nothing out of the ordinary") : "Reading the day" },
    { key: "investigate", state: state(1), fact: quiet ? "Not needed" : tested ? `${count(tested, "suspect")} on the list` : "Collects evidence" },
    { key: "diagnose", state: state(2), fact: quiet ? "Not needed" : verdict ? finding(verdict.verdict, verdict.band) : replayed ? `${count(replayed.replays, "replay")} so far` : "Undoes suspects on a copy", more: replayed && verdict ? `${count(replayed.replays, "replay")} on a read-only copy` : undefined },
    { key: "recommend", state: has("gate") ? "done" : state(3), fact: quiet ? "Not needed" : has("gate") ? "The package is ready" : "Prepares the smallest repair" },
    { key: "stop", state: quiet ? "skipped" : run.state === "incident" || has("gate") ? "waits" : "ahead", fact: quiet ? RUN.quiet : has("gate") ? "A person decides from here" : "Waits for a person" },
  ];
}
