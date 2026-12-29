import type { Explanation, Incident, LessOutcome, Outcome, Without } from "../types/api.ts";
import { type Experiment, courtOf, speaker } from "./incident.ts";
import { count, list, nameOf, percent } from "./words.ts";

export interface QueryPair { job: string; without: string; withIt: string; kept: boolean }

// The two full queries, when the engine kept them. In its record `before` is the query without the change and `after` the one with it.
export function queriesOf(incident: Incident, change: string): QueryPair | null {
  for (const v of courtOf(incident).verification ?? []) {
    if ((v.id === `gone:${change}` || v.id === `kept:${change}`) && typeof v.before === "string" && typeof v.after === "string") return { job: String(v.job ?? ""), without: v.before, withIt: v.after, kept: String(v.id).startsWith("kept") };
  }
  return null;
}

export interface LineOf { text: string; mark: "same" | "gone" | "new" }
// Lines of two versions of a query side by side: the longest common run of lines stays, the rest is marked.
export function compareLines(before: string, after: string): { left: LineOf[]; right: LineOf[] } {
  const a = before.split("\n"), b = after.split("\n"), size = a.map(() => new Array<number>(b.length + 1).fill(0));
  size.push(new Array<number>(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) (size[i] as number[])[j] = a[i] === b[j] ? 1 + (size[i + 1]?.[j + 1] ?? 0) : Math.max(size[i + 1]?.[j] ?? 0, size[i]?.[j + 1] ?? 0);
  const left: LineOf[] = [], right: LineOf[] = [];
  let i = 0, j = 0;
  while (i < a.length || j < b.length) {
    if (i < a.length && j < b.length && a[i] === b[j]) { left.push({ text: a[i++] ?? "", mark: "same" }); right.push({ text: b[j++] ?? "", mark: "same" }); }
    else if (j >= b.length || (i < a.length && (size[i + 1]?.[j] ?? 0) >= (size[i]?.[j + 1] ?? 0))) left.push({ text: a[i++] ?? "", mark: "gone" });
    else right.push({ text: b[j++] ?? "", mark: "new" });
  }
  return { left, right };
}

// What the engine itself said about an undo, and how much belief it puts on it.
export function readingOf(incident: Incident, one: Experiment): { test: string; outcome: Outcome; why: string }[] {
  const court = courtOf(incident), { say } = speaker(incident), owner = one.suspects.length ? one.suspects : Object.keys(court.suspects ?? {}).filter((id) => "T8" in (court.suspects?.[id]?.tests ?? {}) && (court.suspects?.[id]?.reasons.T8 ?? "").includes(one.key));
  return owner.flatMap((id) => (["T5", "T8"] as const).flatMap((test) => { const s = court.suspects?.[id], outcome = s?.tests[test]; return outcome ? [{ test, outcome, why: say(s?.reasons[test]) }] : []; }));
}

const asOne = (members: string[]): string => members.toSorted().join("+");
export const beliefIn = (incident: Incident, one: Experiment, members: string[]): Explanation | null => courtOf(incident).repair?.explanations.find((e) => asOne(e.undone) === asOne(one.kind === "together" ? members : [one.key]) && e.total === one.total) ?? null;
export const nameWorld = (incident: Incident, undone: string[]): string => (undone.length ? list(undone.map((u) => (u.includes(":") ? `${nameOf(u, incident.picture.changes)} undone` : `rows of ${u} repaired`))) : "nothing undone");
export const believed = (belief: number): string => (belief >= 0.995 ? "over 99%" : belief < 0.005 ? "under 1%" : percent(Math.round(belief * 100) / 100));

// What became of the answer when one source was left out. Less sure with less evidence is how it should be; only the last one is a fault.
export const LESS: Record<LessOutcome, [words: string, tone: "green" | "cyan" | "neutral" | "amber" | "red"]> = {
  same: ["The same answer", "green"], weaker: ["Same cause, less sure", "cyan"], stronger: ["Same cause, more sure", "cyan"], none: ["Names no cause", "neutral"],
  place: ["Only where it broke", "neutral"], other: ["Another lead", "amber"], misled: ["Another cause, stated firmly", "red"],
};
export function lessSaid({ rows, repeated, engine_changed: changed }: Without): string {
  const [all, ...less] = rows, held = less.filter((r) => r.outcome === "same" || r.outcome === "stronger").length, wrong = less.filter((r) => r.outcome === "misled").length;
  if (!all) return "Nothing came back.";
  const again = repeated ? "Asked again with everything, it gives the same plan to the last character." : changed ? `The stored answer was made by another version of Secant. This one says: ${LESS[all.outcome][0].toLowerCase()}.` : "Asked again with everything, it does not give the same plan. That should not happen.";
  if (!less.length) return again;
  return `${again} ${held} of ${count(less.length, "source")} could be missing without a change. ${wrong ? `Without ${wrong} of them it would firmly blame something else.` : "Whatever is left out, it never firmly blames something else."}`;
}
