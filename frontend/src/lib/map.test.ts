import { expect, it } from "vitest";
import type { Asset, AssetKind, ServerSignal } from "../types/api.ts";
import { ISO, seen } from "./lowpoly.ts";
import { arrange, building, healthOf, layers, lineOf, reach, restsOn } from "./map.ts";

const asset = (id: number, uses: number[] = [], more: Partial<Asset> = {}): Asset => ({ id, name: `s${String(id).padStart(2, "0")}`, kind: "server", note: "", added_at: "", state: "live", last_at: null, latest: [], open_signals: 0, uses, ...more });
const signal = (asset_id: number, opened_at: string, closed_at: string | null, method: ServerSignal["method"] = "limit") => ({ asset_id, opened_at, closed_at, method }) as ServerSignal;
// web 1 and 2 need api 3, which needs database 4 and queue 5; 6 stands alone
const SHOP = [asset(1, [3]), asset(2, [3]), asset(3, [4, 5]), asset(4), asset(5), asset(6)];

it("knows what a fault can reach and what a server rests on", () => {
  expect(reach(4, SHOP).toSorted()).toEqual([1, 2, 3]);
  expect(reach(1, SHOP)).toEqual([]);
  expect(restsOn(1, SHOP).toSorted()).toEqual([3, 4, 5]);
  const circle = [asset(1, [2]), asset(2, [3]), asset(3, [1])];
  expect(reach(1, circle).toSorted()).toEqual([2, 3]);
});

it("puts what is needed at the back, also when servers need each other in a circle", () => {
  const of = layers(SHOP);
  expect([1, 2, 3, 4, 5, 6].map((i) => of.get(i))).toEqual([2, 2, 1, 0, 0, 0]);
  expect([...layers([asset(1, [2]), asset(2, [1]), asset(3, [99])]).values()].every((n) => Number.isFinite(n) && n >= 0)).toBe(true);
  const { spots } = arrange(SHOP, []), up = (id: number) => seen(spots.find((s) => s.id === id)?.at ?? [0, 0, 0], ISO).up;
  expect(up(4)).toBeGreaterThan(up(3));
  expect(up(3)).toBeGreaterThan(up(1));
});

it("keeps every house apart and inside the picture, however many there are", () => {
  for (const n of [1, 2, 7, 20, 60]) {
    const { spots, wide, tall } = arrange(Array.from({ length: n }, (_, i) => asset(i, i > 3 ? [i % 4] : [])), []), flat = spots.map((s) => seen(s.at, ISO));
    expect(spots).toHaveLength(Math.min(n, 36));
    for (const p of flat) { expect(Math.abs(p.x)).toBeLessThan(wide / 2); expect(Math.abs(p.up)).toBeLessThan(tall / 2); }
    for (const [i, a] of flat.entries()) for (const b of flat.slice(i + 1)) expect(Math.abs(a.x - b.x) > 1.7 || Math.abs(a.up - b.up) > 1.2).toBe(true);
  }
});

it("reads the state of now from the servers and the state of then from the signals", () => {
  const then = Date.parse("2026-12-28T10:00:00Z"), kept = [signal(1, "2026-12-28T09:00:00Z", "2026-12-28T10:30:00Z"), signal(2, "2026-12-28T09:50:00Z", null, "silence"), signal(3, "2026-12-28T10:10:00Z", null)];
  expect([1, 2, 3].map((id) => healthOf(asset(id), kept, then).health)).toEqual(["odd", "silent", "well"]);
  expect(healthOf(asset(1, [], { open_signals: 2 }), []).says).toBe("2 signals");
  expect(healthOf(asset(1, [], { state: "never" }), []).health).toBe("waits");
  expect(healthOf(asset(1, [], { state: "silent", open_signals: 1 }), []).health).toBe("silent");
});

it("builds a house for every kind, and ends a line at the edge of a plate", () => {
  for (const kind of ["server", "virtual machine", "container", "database", "other"] as AssetKind[]) expect(building(kind, "well").every((f) => f.points.flat().every(Number.isFinite))).toBe(true);
  const l = lineOf([0, 0, 0], [6, 0, 0]);
  expect([l.from[0], l.to[0], l.turn]).toEqual([expect.closeTo(0.9), expect.closeTo(5.1), expect.closeTo(Math.PI / 2)]);
  expect(l.arrow[0]).toBeGreaterThan(3);
});
