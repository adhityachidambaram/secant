import { expect, it } from "vitest";
import type { Incident } from "../types/api.ts";
import type { CausalEdge, CausalGraph, CausalNode } from "./graph.ts";
import { asOf, clockOf, momentsOf } from "./graph-time.ts";

const box = (id: string, kind: CausalNode["kind"], mark: CausalNode["mark"] = "ok"): CausalNode => ({ id, kind, mark, title: id, note: "", layer: 0, onPath: true, verdict: null, suspect: null, x: 0, y: 0 });
const feeds = (from: string, to: string, hot = false): CausalEdge => ({ id: `${from}>${to}`, from, to, kind: "feeds", hot, path: "" });
const graph: CausalGraph = {
  nodes: [box("raw", "source"), box("load", "job", "root"), box("orders", "table", "hit"), box("report", "report", "abnormal"), box("notes", "table"), box("change:c1", "change", "root")],
  edges: [feeds("raw", "load"), feeds("load", "orders", true), feeds("orders", "report", true), { ...feeds("change:c1", "load"), kind: "changed", hot: true }], hidden: 0, width: 1, height: 1,
};
const day = (time: string) => `2026-12-21T${time}:00`;
const incident = { picture: {
  report: "report", alert: { fired_at: day("05:00"), kind: null, metric: null, observed: 7, expected: 9 }, changes: [{ id: "change:c1", at: "2026-12-20T17:00:00", summary: "New price list", target: "load" }, { id: "change:hidden", at: day("01:00"), summary: "Not drawn", target: "x" }],
  runs: [{ job: "load", status: "SUCCESS", start: day("02:00"), end: day("02:30"), error: "" }, { job: "report", status: "SUCCESS", start: day("03:00"), end: day("03:10"), error: "" }],
} } as unknown as Incident;
const at = (time: string) => asOf(graph, incident, day(time)), of = (g: CausalGraph, id: string) => g.nodes.find((n) => n.id === id);

it("stops at every moment the evidence gives a time for, and only for what is drawn", () => {
  expect(momentsOf(incident, graph).map((m) => m.says)).toEqual(['A change was made, "New price list"', "Load started", "Load finished", "Report started", "Report finished", "Alert on report, which said 7"]);
});

it("shows a box from the end of its step on, and says what is not there yet", () => {
  const running = at("02:10");
  expect([of(running, "raw")?.mark, of(running, "load")?.note, of(running, "orders")?.note, of(running, "report")?.note]).toEqual(["ok", "Running", "Not written yet", "Had not run yet"]);
  expect(of(at("01:00"), "raw")?.note).toBe("Not read yet");
  expect(of(at("02:30"), "orders")?.mark).toBe("hit");
});

it("lets the damage travel no further than it had come", () => {
  const hot = (time: string) => at(time).edges.filter((e) => e.hot).map((e) => e.id);
  expect(hot("02:10")).toEqual([]);
  expect(hot("02:30")).toEqual(["load>orders", "change:c1>load"]);
  expect(hot("03:10")).toEqual(["load>orders", "orders>report", "change:c1>load"]);
});

it("leaves out a change before it was made, and says where no time is known", () => {
  const before = asOf(graph, incident, "2026-12-20T09:00:00");
  expect(of(before, "change:c1")).toBeUndefined();
  expect(before.edges.some((e) => e.from === "change:c1")).toBe(false);
  expect(clockOf(graph, incident).get("notes")).toBeNull();
  expect(of(at("05:00"), "notes")?.note).toBe("When is not known");
});

it("is the whole picture without a time", () => expect(asOf(graph, incident, null)).toBe(graph));
