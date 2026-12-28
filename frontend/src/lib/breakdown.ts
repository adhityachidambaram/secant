// What the evidence of one run holds, made ready to be drawn. Nothing here judges anything.
import type { Breakdown, FileStatus, MomentKind, Part, PartState } from "../types/api.ts";
import { TALL, WIDE, place } from "./graph.ts";
import { count, list } from "./words.ts";

export const FILE_STATUS: Record<FileStatus, string> = {
  processed: "Read", "partially processed": "Read in part", corrupted: "Damaged", unsupported: "Can't be read", irrelevant: "Not needed", "needs a person": "Needs a person",
};
export const PART_STATE: Record<PartState, string> = { ok: "Nothing unusual", failed: "Failed", skipped: "Did not run", abnormal: "Unusual", unknown: "Not known" };
export const MOMENT: Record<MomentKind, string> = { alert: "Alerts", change: "Changes", run: "Runs", failure: "Failed runs", error: "Error lines", reading: "Readings" };
export const isOff = (p: Part): boolean => p.state === "failed" || p.state === "abnormal" || p.state === "skipped";

export const sizeOf = (bytes: number): string => (bytes < 1000 ? count(bytes, "byte") : bytes < 1e6 ? `${(bytes / 1e3).toFixed(bytes < 1e4 ? 1 : 0)} KB` : `${(bytes / 1e6).toFixed(bytes < 1e8 ? 1 : 0)} MB`);

// One or two sentences on top of the page.
export function inWords(b: Breakdown): string {
  const files = b.files.length + b.more_files, unused = b.files.filter((f) => !["processed", "irrelevant"].includes(f.status)).length, off = b.parts.filter(isOff).length;
  const read = `${count(files, "file")}${unused ? `, ${unused} of them not usable in full` : ""}`;
  if (b.refused) return `${read}. No incident could be made of them.`;
  return `${read}. They tell of ${list([count(b.parts.length, "part"), count(b.moments.length + b.more_moments, "moment")])}${off ? `; ${off === 1 ? "one part is" : `${off} parts are`} not as usual` : ""}.`;
}

export interface Box extends Part { x: number; y: number }
export interface PartsMap { boxes: Box[]; lines: { id: string; path: string; hot: boolean; back: boolean }[]; alone: Part[]; hidden: number; width: number; height: number }

// How far each part stands from the start of the links. A ring of calls is cut where it closes.
function layers(ids: string[], links: [string, string][]): Map<string, number> {
  const from = new Map<string, string[]>(), found = new Map<string, number>(), open = new Set<string>();
  for (const [a, b] of links) from.set(b, [...(from.get(b) ?? []), a]);
  const depth = (id: string): number => {
    const known = found.get(id);
    if (known !== undefined) return known;
    open.add(id);
    const above = (from.get(id) ?? []).filter((a) => !open.has(a)).map((a) => depth(a) + 1);
    open.delete(id);
    const own = Math.max(0, ...above);
    found.set(id, own);
    return own;
  };
  ids.forEach(depth);
  return found;
}

// The linked parts in columns. A big platform shows first what is not as usual and what stands right beside it.
export function partsMap(b: Pick<Breakdown, "parts" | "links">, all = false, most = 24): PartsMap {
  const ids = new Set(b.parts.map((p) => p.id)), links = b.links.filter(([from, to]) => ids.has(from) && ids.has(to) && from !== to), linked = new Set(links.flat());
  const off = new Set(b.parts.filter(isOff).map((p) => p.id)), near = new Set([...off, ...links.filter(([from, to]) => off.has(from) || off.has(to)).flat()]);
  const every = b.parts.filter((p) => linked.has(p.id)), some = all || every.length <= most || !off.size ? every : every.filter((p) => near.has(p.id)), shown = new Set(some.map((p) => p.id));
  const kept = links.filter(([from, to]) => shown.has(from) && shown.has(to)), column = layers([...shown], kept), used = [...new Set(column.values())].sort((x, y) => x - y);
  const boxes: Box[] = some.map((p) => ({ ...p, layer: used.indexOf(column.get(p.id) ?? 0), x: 0, y: 0 })), at = new Map(boxes.map((p) => [p.id, p]));
  const forward = kept.filter(([from, to]) => (at.get(from)?.layer ?? 0) < (at.get(to)?.layer ?? 0)), { height, paths } = place(boxes, forward);
  const lines = kept.map(([from, to]) => {
    const [p, q] = [at.get(from), at.get(to)], known = paths.get(`${from}>${to}`), hot = off.has(from) && off.has(to);
    if (known || !p || !q) return { id: `${from}>${to}`, path: known ?? "", hot, back: false };
    const [x1, y1, x2, y2] = [p.x + WIDE / 2, p.y + (p.y <= q.y ? TALL : 0), q.x + WIDE / 2, q.y + (p.y <= q.y ? 0 : TALL)];
    return { id: `${from}>${to}`, path: `M${x1} ${y1}C${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}`, hot, back: true };
  });
  return { boxes, lines, alone: b.parts.filter((p) => !linked.has(p.id)), hidden: every.length - some.length, width: Math.max(WIDE, ...boxes.map((p) => p.x + WIDE)), height };
}

// The course of a reading inside a frame of the given size, with the place of its usual level.
export function sparkline(points: [number, number][], usual: number, wide: number, tall: number): { path: string; usual: number; x: (t: number) => number } {
  const values = [...points.map(([, v]) => v), usual], low = Math.min(...values), high = Math.max(...values), start = points[0]?.[0] ?? 0, span = (points.at(-1)?.[0] ?? 0) - start || 1;
  const x = (t: number) => Number((Math.min(1, Math.max(0, (t - start) / span)) * wide).toFixed(1)), y = (v: number) => Number((tall - ((v - low) / (high - low || 1)) * tall).toFixed(1));
  return { path: points.map(([t, v], i) => `${i ? "L" : "M"}${x(t)} ${y(v)}`).join(""), usual: y(usual), x };
}
