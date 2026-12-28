import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { MemoryRouter } from "react-router";
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { Folded } from "../components/scene/folded.tsx";
import { Flat, scaleFor } from "../components/scene/universe.tsx";
import type { IncidentLine, Project, Run } from "../types/api.ts";
import { folds } from "./backdrop.ts";
import { ISO, type Mesh, SHAPES, type Shape, type V, ball, box, drawn, island, lit, normalOf, seen } from "./lowpoly.ts";
import { shapeOf } from "./three-shape.ts";
import { islands } from "./universe.ts";

const run = (id: number, project: string, state: Run["state"]): Run => ({ id, kind: "check", project, incident_id: null, day: null, state, message: null, created_at: `2026-12-28T03:0${id}:00Z`, finished_at: null });
const project = (id: number, name: string, last: Run | null): Project => ({ id, name, added_at: "2026-12-01T00:00:00Z", last_run: last });
const incident = (id: string, of: string, status: IncidentLine["status"]) => ({ id, project: of, status }) as IncidentLine;
const spread = (mesh: Mesh) => mesh.flatMap((f) => f.points);

describe("folded shapes", () => {
  it("turns every face of a closed body outwards", () => {
    for (const mesh of [box([1, 2, 1], "coral"), ball(1)]) for (const f of mesh) {
      const m = f.points.reduce<V>((s, p) => [s[0] + p[0] / f.points.length, s[1] + (p[1] - (mesh.length === 6 ? 1 : 0)) / f.points.length, s[2] + p[2] / f.points.length], [0, 0, 0]), n = normalOf(f.points);
      expect(m[0] * n[0] + m[1] * n[1] + m[2] * n[2]).toBeGreaterThan(0);
    }
  });
  it("shows three sides of a box and hides the other three", () => expect(drawn(box([1, 1, 1], "mint"))).toHaveLength(3));
  it("builds a ball of 80 facets in many colours, none of which leads", () => {
    const hues = [...ball(1).reduce((n, f) => n.set(f.hue, (n.get(f.hue) ?? 0) + 1), new Map<string, number>()).values()];
    expect(hues.reduce((a, b) => a + b)).toBe(80);
    expect(hues.length).toBeGreaterThanOrEqual(7);
    expect(Math.max(...hues)).toBeLessThanOrEqual(20);
  });
  it("draws every page's shape inside its frame and without a broken number", () => {
    for (const shape of Object.keys(SHAPES) as Shape[]) {
      for (const p of spread(SHAPES[shape]())) { const s = seen(p, ISO); expect(Math.abs(s.x) * 25, shape).toBeLessThan(40); expect(Math.abs(s.up) * 25, shape).toBeLessThan(40); }
      expect(renderToStaticMarkup(createElement(Folded, { shape }))).not.toMatch(/NaN|undefined/);
    }
  });
  it("keeps colours valid from the darkest to the lightest side", () => { for (const light of [0, 0.3, 0.5, 1]) expect(lit("coral", light)).toMatch(/^#[0-9a-f]{6}$/); });
  it("hands the same facets to the graphics card", () => {
    const shape = shapeOf(ball(1)), place = shape.getAttribute("position");
    expect(place.count).toBe(240);
    expect([...place.array].every(Number.isFinite)).toBe(true);
    expect(shapeOf(SHAPES.plane()).getAttribute("position").count).toBe(24);
  });
});

describe("the first page's scene", () => {
  const projects = [project(1, "Kaveri", run(3, "Kaveri", "quiet")), project(2, "New one", null)];
  it("says only what the service answered", () => {
    const found = islands(projects, [run(4, "Kaveri", "running")], [incident("a", "Kaveri", "waiting"), incident("b", "Kaveri", "fixed")]);
    expect(found.map((x) => [x.name, x.says, x.beacon])).toEqual([["Kaveri", "Being investigated", "works"], ["Universal Intake", "1 investigation under way", "works"], ["New one", "Not looked at yet", "none"], ["Incidents", "1 open of 2", "waits"], ["Approvals", "1 waiting", "waits"], ["Benchmark Lab", "What was measured", "none"]]);
    expect(found[0]?.to).toBe("/runs/4");
  });
  it("stands without any project and never names more than it has places for", () => {
    expect(islands([], [], []).map((x) => x.id)).toEqual(["intake", "incidents", "approvals", "benchmarks"]);
    expect(islands(Array.from({ length: 9 }, (_, i) => project(i, `p${i}`, null)), [], [])).toHaveLength(8);
  });
  it.each([[720, 384], [1100, 384], [1560, 384]])("keeps every island and its label inside %i by %i, and apart from the others", (wide, tall) => {
    const scale = scaleFor(wide, tall), all = islands(Array.from({ length: 4 }, (_, i) => project(i, `p${i}`, null)), [], []);
    const labels = all.map((x) => { const p = seen([x.at[0], -0.3, x.at[2]], ISO); return { x: p.x * scale, y: -p.up * scale + 0.52 * scale }; });
    for (const [i, x] of all.entries()) for (const p of spread(island(i))) { const s = seen([p[0] + x.at[0], p[1] + x.at[1], p[2] + x.at[2]], ISO); expect(Math.abs(s.x) * scale).toBeLessThan(wide / 2); expect(Math.abs(s.up) * scale).toBeLessThan(tall / 2); }
    for (const l of labels) { expect(Math.abs(l.x) + 60).toBeLessThan(wide / 2); expect(l.y + 36).toBeLessThan(tall / 2); }
    for (const [i, a] of labels.entries()) for (const b of labels.slice(i + 1)) expect(Math.abs(a.x - b.x) > 118 || Math.abs(a.y - b.y) > 38, `${JSON.stringify(a)} ${JSON.stringify(b)}`).toBe(true);
  });
  it("draws a still picture for whoever has no 3D", () => {
    const html = renderToStaticMarkup(createElement(MemoryRouter, null, createElement(Flat, { islands: islands(projects, [], []), wide: 1100, tall: 384, scale: 60 })));
    expect(html.match(/<path/g)?.length).toBeGreaterThan(100);
    expect(html).not.toMatch(/NaN|undefined/);
  });
});

describe("the colours", () => {
  const css = readFileSync(new URL("../styles/tokens.css", import.meta.url), "utf8"), [dark = "", light = ""] = css.split(':root[data-theme="light"]');
  const read = (part: string) => Object.fromEntries([...part.matchAll(/--([\w-]+): (#[0-9a-f]{6})/g)].map((m) => [m[1], m[2]])) as Record<string, string>;
  const bright = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)).reduce((s, c, i) => s + c * ([0.2126, 0.7152, 0.0722][i] ?? 0), 0);
  const contrast = (a: string, b: string) => { const [x, y] = [bright(a), bright(b)].sort((m, n) => n - m) as [number, number]; return (x + 0.05) / (y + 0.05); };
  it.each([["dark", dark], ["light", light]])("keeps every text colour readable on every surface, %s", (_, part) => {
    const c = read(part);
    for (const text of ["ink", "soft", "faint", "cyan", "violet", "amber", "red", "green"]) for (const ground of ["bg", "sunk", "panel", "raised"]) expect(contrast(c[text] ?? "", c[ground] ?? ""), `${text} on ${ground}`).toBeGreaterThanOrEqual(4.5);
    expect(contrast(c["on-cyan"] ?? "", c.cyan ?? "")).toBeGreaterThanOrEqual(4.5);
  });
  it("covers the ground with folds that stay faint", () => { const all = folds(); expect(all).toHaveLength(132); expect(all.every((f) => f.opacity > 0 && f.opacity <= 0.75)).toBe(true); });
});
