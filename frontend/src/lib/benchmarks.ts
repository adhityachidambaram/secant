import type { Benchmarks, PartScore, Ranked, VersionGroup, WithoutTest } from "../types/api.ts";
import { TESTS } from "./words.ts";

// What each group of built incidents holds, in the words of docs/benchmarks.md.
export const GROUP: Record<string, [name: string, what: string]> = {
  classes: ["Nine classes of failure", "The failure classes of the brief, half of them hard"],
  "two faults": ["Two faults at once", "Two causes on one day"],
  "outage shapes": ["Shapes of outages", "65 shapes of real outages"],
  outages: ["Public outages", "18 public outages, rebuilt"],
  reworded: ["Outages, reworded", "The change and the error share no words"],
  "legitimate changes": ["A real change beside the fault", "An innocent change moves the number too"],
  hostile: ["Hostile input", "Planted orders, damaged files, secrets, huge logs"],
  "unseen class": ["An unknown kind", "A failure no playbook knows"],
  "false alarms": ["False alarms", "Nothing is wrong"],
  "weak evidence": ["Missing sources", "Whole sources are gone. The honest answer is \"not settled\""],
  "real project": ["A whole company", "Git, warehouse, runs, logs and ledger, read by the connectors"],
  "one kind of row": ["Damage to one kind of row", "A load damages only some of its rows"],
  "reworded by model": ["Reworded by a language model", "Six other descriptions of 12 outages"],
};
export const groupName = (name: string): string => GROUP[name]?.[0] ?? name;

const SPECIAL: Record<string, [name: string, what: string]> = { SETS: ["No search for sets", "Causes that only act together"], "every test": ["No test at all", "Blames the nearest failing change"] };
export const testName = ({ test }: WithoutTest): [name: string, what?: string] => (test === null ? ["The whole engine"] : SPECIAL[test] ?? [`Without "${TESTS[test]?.[0] ?? test}"`, TESTS[test]?.[1]]);

export const exact = (part: number): string => `${(100 * part).toFixed(1)}%`;
export const share = ({ n, right }: { n: number; right: number }): number => (n ? right / n : 0);
export const total = (rows: PartScore[]): PartScore => ({ name: "Together", n: rows.reduce((s, r) => s + r.n, 0), right: rows.reduce((s, r) => s + r.right, 0) });
export const together = (rows: Ranked[]): Ranked => rows.reduce((a, r) => ({ name: a.name, n: a.n + r.n, secant: a.secant + r.secant, secant_three: a.secant_three + r.secant_three, baro: a.baro + r.baro, baro_three: a.baro_three + r.baro_three }), { name: "Together", n: 0, secant: 0, secant_three: 0, baro: 0, baro_three: 0 });

// Settled means the answer came with medium or high confidence.
export const settled = (b: Benchmarks, ledger: boolean): { n: number; right: number } => { const s = ledger ? b.with_ledger : b.without_ledger; return { n: s.settled_right + s.settled_wrong, right: s.settled_right }; };

export const DETECTOR: Record<string, string> = { secant: "Secant", three_sigma: "Three times the spread", isolation_forest: "Isolation Forest", fixed_limit: "A limit of 90%" };
export const detectorName = (name: string): string => DETECTOR[name] ?? name;
// Two versions group by group, the biggest difference first. A group that only one of them has is left out, because nothing can be compared.
export const besides = <T extends VersionGroup>(a: { groups: T[] }, b: { groups: T[] }): { name: string; a: T; b: T; more: number }[] =>
  a.groups.flatMap((g) => { const other = b.groups.find((o) => o.name === g.name); return other && g.name !== "all" ? [{ name: g.name, a: g, b: other, more: share(other) - share(g) }] : []; }).sort((x, y) => Math.abs(y.more) - Math.abs(x.more));
