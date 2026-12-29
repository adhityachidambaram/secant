// What an incident's package says, worked into the pieces the screens show. Nothing is made up here: every value comes from the package or the picture beside it.
import type { Change, CourtPackage, Incident, SuspectRecord, SuspectVerdict } from "../types/api.ts";
import { DECISION, RANK, amount, apart, count, day, list, metric, nameOf, names, percent, plain, readable, sentence } from "./words.ts";

export const courtOf = (incident: Incident): Partial<CourtPackage> => incident.package.court ?? {};
export const isCalm = (incident: Incident): boolean => incident.verdict === "FALSE_ALARM";
export const isLead = (incident: Incident): boolean => names(incident.verdict) && incident.band === "LOW";

export interface Truth { value: number | null; known: boolean; word: string; within: number }
export function truthOf(incident: Incident): Truth {
  const reference = courtOf(incident).reference, known = Boolean(reference?.kind.startsWith("independent"));
  return { value: reference?.value ?? incident.picture.alert.expected, known, word: known ? "ledger" : "usual level", within: reference?.within ?? 0.005 };
}

export const agrees = (value: number | null, truth: Truth): boolean => value !== null && truth.value !== null && Math.abs(value - truth.value) <= truth.within * Math.abs(truth.value);

export const speaker = (incident: Incident) => {
  const ids = Object.keys(courtOf(incident).suspects ?? {}), { changes } = incident.picture;
  return {
    say: (text: string | null | undefined): string => sentence(readable(plain(text, ids, changes))),
    name: (id: string): string => nameOf(id, changes),
  };
};

export function headline(incident: Incident): string {
  const { picture, verdict, package: pack } = incident, { alert } = picture, truth = truthOf(incident), reference = courtOf(incident).reference;
  const what = metric(alert.metric ?? picture.report), date = day(incident.day);
  if (verdict === "FALSE_ALARM") return incident.band === "LOW" ? `${what} for ${date}: no fault found` : `${what} for ${date} is ${reference && !truth.known ? "back at its usual level" : "right after all"}`;
  if (alert.observed === null) return `The report for ${date} was not built`;
  const gap = alert.observed - (truth.value ?? 0);
  if (!truth.value || Math.abs(gap) <= 0.0005 * Math.abs(truth.value)) return pack.diagnosis.symptom_summary ? speaker(incident).say(pack.diagnosis.symptom_summary) : `Something is off on ${date}`;
  return `${what} for ${date} is ${amount(Math.abs(gap))} ${gap < 0 ? "below" : "above"} the ${truth.word}`;
}

export interface Described { id: string; name: string; summary: string; file: string | null; change: Change | null }
export function describe(incident: Incident, id: string): Described {
  const change = incident.picture.changes.find((c) => c.id === id) ?? null, called = nameOf(id, incident.picture.changes), court = courtOf(incident);
  const summary = change?.summary ?? plain(court.suspects?.[id]?.summary ?? (id === court.root ? court.lead?.summary : ""));
  return { id, name: called, summary, file: change?.file && !called.endsWith(change.file) ? change.file : null, change };
}

export function causesOf(incident: Incident): string[] {
  const court = courtOf(incident);
  if (!names(incident.verdict)) return [];
  return court.causes?.length ? court.causes : court.root ? [court.root] : [];
}

export interface Experiment {
  key: string;
  kind: "reported" | "change" | "table" | "together";
  label: string;
  about: string;
  suspects: string[];
  total: number | null;
  cause: boolean;
  estimate: number;
  agrees: boolean;
  off: number | null;
}

// One row for the number as reported, one for every undo that was replayed on its own, and one for all causes together.
export function experimentsOf(incident: Incident): Experiment[] {
  const court = courtOf(incident), { repair } = court, truth = truthOf(incident), { changes } = incident.picture;
  if (!repair?.alone.length) return [];
  const start = court.attribution?.baseline ?? incident.picture.alert.observed, guilty = new Set(names(incident.verdict) ? repair.members : []);
  const row = (one: Omit<Experiment, "agrees" | "off">): Experiment => ({ ...one, agrees: !one.estimate && agrees(one.total, truth), off: one.total === null || !truth.value ? null : (one.total - truth.value) / Math.abs(truth.value) });
  const alone = repair.alone.map((u) => {
    const change = changes.find((c) => c.id === u.suspects[0]), ofChange = u.suspects.length > 0;
    return row({
      key: u.undo, kind: ofChange ? "change" : "table", suspects: u.suspects, total: u.total, cause: guilty.has(u.undo), estimate: u.within_pct,
      label: ofChange ? `Without ${list(u.suspects.map((s) => nameOf(s, changes)))}` : `Rows of ${u.undo} repaired`,
      about: ofChange ? (change?.summary ?? "") : readable(u.what.startsWith(`${u.undo} `) ? u.what.slice(u.undo.length + 1) : u.what),
    });
  }).sort((a, b) => Number(b.cause) - Number(a.cause) || Math.abs((b.total ?? 0) - (start ?? 0)) - Math.abs((a.total ?? 0) - (start ?? 0)));
  const reported = row({ key: "reported", kind: "reported", label: "As reported", about: "", suspects: [], total: start, cause: false, estimate: 0 });
  const together = repair.members.length > 1 && row({
    key: "together", kind: "together", label: repair.members.length === 2 ? "Both together" : "All of these together", about: list(repair.members.map((m) => (m.includes(":") ? nameOf(m, changes) : `rows of ${m}`))),
    suspects: repair.members, total: repair.value, cause: true, estimate: court.attribution?.estimated_within_pct ?? 0,
  });
  return [reported, ...alone, ...(together ? [together] : [])];
}

export function offText(one: Experiment, truth: Truth): string {
  if (one.total === null) return one.kind === "reported" ? "no report" : "does not build";
  if (one.off === null) return "";
  if (one.agrees && one.kind !== "reported") return truth.known ? "agrees with the ledger" : "in its usual range";
  return `${one.estimate ? "about " : ""}${percent(Math.abs(one.off))} ${one.off > 0 ? "over" : "under"}`;
}

// What the experiments show, in one sentence.
export function conclusion(incident: Incident, rows: Experiment[]): string {
  const truth = truthOf(incident), causes = rows.filter((r) => r.cause && r.kind !== "together"), together = rows.find((r) => r.kind === "together"), tried = rows.filter((r) => r.kind !== "reported" && r.kind !== "together").length;
  const best = together ?? causes[0], aim = truth.known ? "the ledger" : "its usual level";
  if (!best || best.total === null) return `${count(tried, "undo", "undos")} tried on the copy. None brings the number back on its own.`;
  const how = best.kind === "together" ? `Only with ${best.about} repaired together` : best.kind === "table" ? `With the rows of ${best.key} repaired` : `With ${list(best.suspects.map((s) => nameOf(s, incident.picture.changes)))} undone`;
  const lands = best.agrees ? `, which agrees with ${aim}` : truth.value === null ? "" : `, against ${amount(truth.value)} in ${aim}`;
  const others = rows.filter((r) => r.kind !== "reported" && !r.cause);
  const alone = others.length > 0 && !others.some((r) => r.agrees) ? ` ${others.length === 1 ? "The other undo doesn't" : `None of the other ${others.length} undos does`}.` : "";
  return `${how}, the report says ${amount(best.total)}${lands}.${best.agrees ? alone : ""}`;
}

export interface Suspect extends SuspectRecord { id: string; label: string; about: string }
export function suspectsOf(incident: Incident): Suspect[] {
  const court = courtOf(incident), { say } = speaker(incident), { changes } = incident.picture;
  return Object.entries(court.suspects ?? {}).map(([id, s]) => ({
    ...s, id, label: sentence(nameOf(id, changes)), about: changes.find((c) => c.id === id)?.summary ?? plain(s.summary),
    why: s.why && say(s.why), reasons: Object.fromEntries(Object.entries(s.reasons).map(([test, why]) => [test, say(why)])),
  })).sort((a, b) => Number(b.id === court.root) - Number(a.id === court.root) || RANK.indexOf(a.verdict) - RANK.indexOf(b.verdict) || (b.p ?? 0) - (a.p ?? 0));
}

// Why everybody else was set aside, grouped by how: the strongest test decided it.
export function setAside(incident: Incident): Suspect[] {
  const causes = new Set(causesOf(incident)), order: SuspectVerdict[] = ["CLEARED", "SYMPTOM", "NOT_TESTABLE", "UNPLACED"];
  const replayed = (s: Suspect) => ("T5" in s.tests ? 2 : "T8" in s.tests || "T9" in s.tests ? 1 : 0);
  return suspectsOf(incident).filter((s) => !causes.has(s.id) && order.includes(s.verdict)).sort((a, b) => replayed(b) - replayed(a) || order.indexOf(a.verdict) - order.indexOf(b.verdict));
}

// What keeps the answer from being surer. An empty list means nothing the engine looked at speaks against it.
export function doubts(incident: Incident): string[] {
  const court = courtOf(incident), truth = truthOf(incident), { say, name } = speaker(incident), found: string[] = [], root = court.root ? court.suspects?.[court.root] : undefined;
  for (const [test, outcome] of Object.entries(root?.tests ?? {})) if (outcome !== "SUPPORTS") found.push(say(root?.reasons[test]));
  const left = court.attribution?.explained_pct, residual = court.repair?.residual;
  if (typeof residual === "number" && Math.abs(residual) > truth.within * Math.abs(truth.value ?? 0)) found.push(court.repair?.exact === false ? `The repaired rows are an estimate. They land ${amount(Math.abs(residual))} from ${truth.known ? "the ledger" : "the usual level"}` : `${amount(Math.abs(residual))} of the gap stays unexplained${typeof left === "number" ? ` (${percent(left / 100)} is explained)` : ""}`);
  const others = [...(court.others_confirmed ?? []), ...(court.others_plausible ?? [])];
  if (others.length) found.push(`Still possible: ${list(others.map(name))}`);
  if (court.closure && !court.closure.passed) found.push(...court.closure.reasons.map(say));
  found.push(...(court.confidence_caps ?? []).map((c) => say(c.why)));
  return [...new Set(found.filter(Boolean))];
}

export interface Unknowns { open: string[]; absent: string[]; set: CourtPackage["suspect_set"]; checks: CourtPackage["next_checks"]; flags: string[] }
export function unknownsOf(incident: Incident): Unknowns {
  const court = courtOf(incident), { say } = speaker(incident), { package: pack, picture } = incident;
  const missing = [...new Set([...(picture.source.not_available ?? []), ...(court.missing_evidence ?? pack.diagnosis.missing_evidence)])], absent = missing.filter((m) => m.length < 40 && !/[(:]/.test(m));
  const open = [...(court.closure?.passed === false ? court.closure.reasons : []), ...(court.confidence_caps ?? []).map((c) => c.why), ...missing.filter((m) => !absent.includes(m)).map((m) => `missing: ${m}`), ...pack.diagnosis.tool_failures.map((f) => `${f.tool_name} failed: ${f.reason}`)];
  return { open: [...new Set(open.map(say))], absent, set: court.suspect_set ?? null, checks: court.next_checks ?? [], flags: pack.injection_flags };
}

export interface PlatformEvent { at: string; until: string | null; kind: "cause" | "change" | "cleared" | "run" | "failure" | "due" | "alert"; title: string; note: string; evidence: string | null; apart: string; ids: string[] }
// What happened on the platform, oldest first: commits, the nightly run, the deadline and the alert.
export function eventsOf(incident: Incident): PlatformEvent[] {
  const { picture } = incident, court = courtOf(incident), fired = picture.alert.fired_at, causes = new Set(causesOf(incident)), commits = new Map<string, Change[]>();
  for (const c of picture.changes) commits.set(c.commit ?? c.id, [...(commits.get(c.commit ?? c.id) ?? []), c]);
  const events: Omit<PlatformEvent, "apart">[] = [...commits.values()].flatMap((group) => {
    const guilty = group.find((c) => causes.has(c.id)), one = guilty ?? group[0];
    if (!one) return [];
    return [{
      at: one.at, until: null, kind: guilty ? "cause" as const : group.every((c) => c.verdict === "CLEARED") ? "cleared" as const : "change" as const, title: one.summary, ids: group.map((c) => c.id),
      note: `${sentence(one.commit ? `commit ${one.commit.slice(0, 10)}` : nameOf(one.id))}, ${group.length > 1 ? count(group.length, "file") : one.file ?? one.target}`, evidence: court.suspects?.[one.id]?.evidence ?? null,
    }];
  });
  const runs = picture.runs.filter((r) => r.start).toSorted((a, b) => (a.start ?? "").localeCompare(b.start ?? "")), first = runs[0];
  if (first?.start) {
    const bad = runs.filter((r) => !["SUCCESS", "SKIPPED"].includes(r.status)), ends = runs.map((r) => r.end ?? r.start ?? "").toSorted();
    events.push({ at: first.start, until: ends.at(-1) ?? null, kind: bad.length ? "failure" : "run", title: bad.length ? `The run failed at ${list(bad.map((r) => r.job))}` : `The run: ${count(runs.length, "job")}, all finished`, note: bad[0]?.error ?? "", evidence: null, ids: [] });
  }
  const sla = court.severity?.sla;
  if (sla?.due) events.push({ at: sla.due, until: null, kind: "due", title: sla.breached ? "Deadline missed" : "Deadline met", note: sentence(sla.detail.split("; ").at(-1)), evidence: null, ids: [] });
  if (fired) events.push({ at: fired, until: null, kind: "alert", title: `Alert on ${picture.report}`, note: picture.alert.observed === null ? "The report is missing" : `Reported ${amount(picture.alert.observed)}`, evidence: null, ids: [] });
  return events.map((e) => ({ ...e, apart: apart(e.at, fired) })).sort((a, b) => a.at.localeCompare(b.at));
}

export type Approval = { word: string; about: string; tone: "amber" | "green" | "neutral" };
export function approvalOf(incident: Incident): Approval {
  const last = incident.decisions.at(-1), signed = last ? `${DECISION[last.decision]} by ${last.reviewer}` : "";
  switch (incident.status) {
    case "waiting": return { word: "Waiting for a person", about: "Nothing has been carried out. An approver reads the evidence and signs.", tone: "amber" };
    case "approved": return { word: signed || "Approved", about: "A person carries out the plan outside Secant. Then Secant reads the day again.", tone: "green" };
    case "fixed": return { word: "Fixed and checked", about: "The plan was carried out by a person, and every planned check passes on the new data.", tone: "green" };
    case "not_fixed": return { word: "Not fixed yet", about: "The last check of the new data did not pass.", tone: "amber" };
    default: return { word: signed || "Decided", about: last?.reason ?? "", tone: "neutral" };
  }
}
