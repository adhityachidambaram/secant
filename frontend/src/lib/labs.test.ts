import { expect, it } from "vitest";
import type { LessKnown, VersionGroup, Without } from "../types/api.ts";
import { besides } from "./benchmarks.ts";
import { lessSaid } from "./replay.ts";

const row = (key: string, outcome: LessKnown["outcome"]): LessKnown => ({ key, what: key, outcome, verdict: "ROOT_CAUSE", root: "change:a", band: "LOW", says: "" });
const asked = (rows: LessKnown[], more: Partial<Without> = {}): Without => ({ state: "done", version: 1, planned: rows.length, at: null, engine: "x", repeated: true, engine_changed: false, rows, ...more });
const group = (name: string, right: number, n = 10): VersionGroup => ({ name, n, right, settled_right: 0, settled_wrong: 0, innocent_blamed: 0, median_seconds: 1, slowest_seconds: 2 });

it("says what an answer stands on, the bad news included", () => {
  expect(lessSaid(asked([row("all", "same"), row("logs", "same"), row("jobs", "none"), row("runs", "weaker")]))).toBe("Asked again with everything, it gives the same plan to the last character. 1 of 3 sources could be missing without a change. Whatever is left out, it never firmly blames something else.");
  expect(lessSaid(asked([row("all", "same"), row("logs", "misled")]))).toContain("Without 1 of them it would firmly blame something else.");
  expect(lessSaid(asked([row("all", "weaker")], { repeated: false }))).toContain("should not happen");
  expect(lessSaid(asked([row("all", "weaker")], { repeated: false, engine_changed: true }))).toContain("another version of Secant. This one says: same cause, less sure.");
});

it("compares only groups both versions have, the biggest difference first", () => {
  const seen = besides({ groups: [group("a", 5), group("b", 5), group("all", 10, 20), group("only here", 1)] }, { groups: [group("a", 6), group("b", 1), group("all", 7, 20)] });
  expect(seen.map((g) => [g.name, Math.round(100 * g.more)])).toEqual([["b", -40], ["a", 10]]);
});
