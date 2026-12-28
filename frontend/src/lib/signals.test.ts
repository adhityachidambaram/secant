import { expect, it } from "vitest";
import type { Asset, Course, ServerSignal } from "../types/api.ts";
import { commands, dots, lasted, rangeOf, reading } from "./signals.ts";
import { islands } from "./universe.ts";

const course = (points: [number, number][], more: Partial<Course> = {}): Course => ({ measure: "cpu", words: "Processor in use", unit: "%", limit: 95, usual: 12, points, ...more });
const asset = (id: number, more: Partial<Asset> = {}): Asset => ({ id, name: `web-${id}`, kind: "server", note: "", added_at: "", state: "live", last_at: null, latest: [], open_signals: 0, uses: [], ...more });

it("writes a reading the way a person would", () => {
  expect([reading(12.345, "%"), reading(9_000_000, "B/s"), reading(812, "B/s"), reading(0.25, "ms"), reading(1234, ""), reading(0, "%")]).toEqual(["12.3%", "9.0 MB/s", "812 B/s", "0.25 ms", "1,234", "0%"]);
});

it("breaks the line where readings stopped, and only there", () => {
  const seen = dots([[0, 1], [10, 2], [20, 3], [900, 4], [910, 5]]);
  expect(seen.filter((d) => d.v === null)).toHaveLength(1);
  expect(seen.map((d) => d.t)).toEqual([0, 10, 20, 460, 900, 910]);
  expect(dots([[5, 1]])).toEqual([{ t: 5, v: 1 }]);
  expect(dots([])).toEqual([]);
});

it("draws from zero, and a share never beyond a hundred", () => {
  expect(rangeOf(course([[0, 3], [1, 4]]))).toEqual([0, 20]);
  expect(rangeOf(course([[0, 99]]))).toEqual([0, 100]);
  expect(rangeOf(course([[0, 0]], { unit: "ms", usual: null }))).toEqual([0, 1]);
});

it("says whether a signal is over", () => {
  const s = { opened_at: "2026-12-28T03:00:00Z", closed_at: null } as ServerSignal, now = Date.parse("2026-12-28T03:30:00Z");
  expect(lasted(s, now)).toMatch(/^Noticed .*30/);
  expect(lasted({ ...s, closed_at: "2026-12-28T03:20:00Z" }, now)).toMatch(/^Over since .*10/);
});

it("shows the start command with this address and this key", () => {
  const said = commands("//secant:8420", "sck_abc").map((c) => c.text);
  expect(said).toHaveLength(2);
  expect(said.every((t) => t.includes("//secant:8420") && t.includes("sck_abc"))).toBe(true);
});

it("puts servers among the islands, those with signals first, and never crowds out the projects", () => {
  const many = [1, 2, 3, 4, 5].map((id) => asset(id, { open_signals: id === 4 ? 2 : 0, state: id === 1 ? "never" : "live" })), projects = [1, 2, 3].map((id) => ({ id, name: `p${id}`, added_at: "", last_run: null }));
  const seen = islands(projects, [], [], many);
  expect(seen.filter((x) => x.id.startsWith("server-")).map((x) => x.name)).toEqual(["web-4", "web-1"]);
  expect(seen.find((x) => x.name === "web-4")).toMatchObject({ says: "2 signals open", beacon: "waits", to: "/signals?server=4" });
  expect(seen).toHaveLength(8);
  expect(islands([], [], [], many).filter((x) => x.id.startsWith("server-"))).toHaveLength(4);
  expect(new Set(seen.map((x) => x.at.join())).size).toBe(8);
});
