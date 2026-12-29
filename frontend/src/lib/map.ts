// The watched servers as a map: who needs whom, how each one is, and what a fault can reach. Everything on it was entered by a person or read by a collector.
import type { Asset, AssetKind, ServerSignal } from "../types/api.ts";
import { type Hue, ISO, type Mesh, type V, box, cone, gem, ground, prism } from "./lowpoly.ts";
import { count } from "./words.ts";

export type Health = "well" | "odd" | "silent" | "waits";
export interface Spot { id: number; asset: Asset; health: Health; says: string; at: V }
export const HEALTH: Record<Health, string> = { well: "Nothing unusual", odd: "Has open signals", silent: "Sends nothing", waits: "No reading yet" };
export const MOST = 36;
const PER_ROW = 6, WIDE = 3.1, DEEP = 2.3;

const stands = (s: ServerSignal, at: number): boolean => Date.parse(s.opened_at) <= at && (!s.closed_at || Date.parse(s.closed_at) > at);
// How a server is, or was at an earlier moment. The past is read from the signals that were kept, so it knows what was unusual then, and not more.
export function healthOf(asset: Asset, signals: ServerSignal[], at: number | null = null): { health: Health; says: string } {
  const open = signals.filter((s) => s.asset_id === asset.id && (at === null ? !s.closed_at : stands(s, at))), odd = open.filter((s) => s.method !== "silence").length;
  if (at === null ? asset.state === "silent" : open.length > odd) return { health: "silent", says: HEALTH.silent };
  if (at === null && asset.state === "never") return { health: "waits", says: HEALTH.waits };
  const n = at === null ? asset.open_signals : odd;
  return n ? { health: "odd", says: count(n, "signal") } : { health: "well", says: HEALTH.well };
}

const walk = (start: number, next: (id: number) => number[]): number[] => {
  const seen = new Set([start]), way = [start];
  for (const id of way) for (const n of next(id)) if (!seen.has(n)) { seen.add(n); way.push(n); }
  return way.slice(1);
};
// Everything that needs this one, directly or through others: what a fault here can reach.
export const reach = (id: number, assets: Asset[]): number[] => walk(id, (x) => assets.filter((a) => a.uses.includes(x)).map((a) => a.id));
export const restsOn = (id: number, assets: Asset[]): number[] => walk(id, (x) => assets.find((a) => a.id === x)?.uses ?? []);

// 0 for what needs nothing, and one more than the highest it needs for everything else. A circle ends where it closes.
export function layers(assets: Asset[]): Map<number, number> {
  const of = new Map<number, number>(), known = new Map(assets.map((a) => [a.id, a]));
  const layer = (id: number, way: Set<number>): number => {
    const done = of.get(id);
    if (done !== undefined) return done;
    if (way.has(id)) return -1;
    const found = 1 + Math.max(-1, ...(known.get(id)?.uses ?? []).filter((u) => known.has(u)).map((u) => layer(u, new Set([...way, id]))));
    if (!way.size) of.set(id, found);
    return found;
  };
  for (const a of assets) layer(a.id, new Set());
  return of;
}

// Rows as the reader first sees them: what others need stands at the back, what needs others in front of it. A long row is broken.
export function arrange(assets: Asset[], signals: ServerSignal[], at: number | null = null): { spots: Spot[]; wide: number; tall: number } {
  const shown = assets.toSorted((a, b) => b.open_signals - a.open_signals || a.name.localeCompare(b.name)).slice(0, MOST), of = layers(shown), rows: Asset[][] = [];
  for (const layer of [...new Set(of.values())].sort((a, b) => a - b)) {
    const here = shown.filter((a) => of.get(a.id) === layer).toSorted((a, b) => a.name.localeCompare(b.name));
    for (let i = 0; i < here.length; i += PER_ROW) rows.push(here.slice(i, i + PER_ROW));
  }
  const wide = Math.max(1, ...rows.map((r) => r.length)) * WIDE, tall = Math.max(1, rows.length) * DEEP;
  const spots = rows.flatMap((row, r) => row.map((asset, i) => ({ id: asset.id, asset, ...healthOf(asset, signals, at), at: ground((i - (row.length - 1) / 2) * WIDE + (r % 2 ? WIDE / 4 : -WIDE / 4) * Number(rows.length > 1), (rows.length - 1) * DEEP / 2 - r * DEEP, ISO) })));
  return { spots, wide: wide + 1.8, tall: tall + 0.9 };
}

const PLATE: Record<Health, [Hue, Hue]> = { well: ["mint", "ice"], odd: ["orange", "coral"], silent: ["lavender", "deep"], waits: ["ice", "paper"] };
const BODY: Record<AssetKind, () => Mesh> = {
  server: () => [...box([0.62, 0.26, 0.5], "turquoise"), ...box([0.62, 0.26, 0.5], "ice", [0, 0.3, 0]), ...box([0.62, 0.26, 0.5], "cyan", [0, 0.6, 0])],
  "virtual machine": () => [...box([0.72, 0.12, 0.72], "ice"), ...box([0.44, 0.56, 0.44], ["cyan", "lavender"], [0, 0.16, 0])],
  container: () => [...box([0.4, 0.36, 0.4], "orange", [-0.22, 0, 0.12]), ...box([0.4, 0.36, 0.4], "coral", [0.24, 0, -0.08]), ...box([0.4, 0.36, 0.4], "pink", [0, 0.38, 0.02])],
  database: () => [...prism(8, 0.38, 0.24, ["pink", "lavender"]), ...prism(8, 0.38, 0.24, ["paper", "ice"], [0, 0.28, 0]), ...prism(8, 0.38, 0.24, ["pink", "lavender"], [0, 0.56, 0])],
  other: () => [...prism(5, 0.4, 0.3, ["mint", "ice"]), ...cone(5, 0.34, 0.6, ["turquoise", "mint"], [0, 0.3, 0])],
};
export const building = (kind: AssetKind, health: Health): Mesh => [...prism(6, 0.74, 0.22, PLATE[health], [0, -0.22, 0], 0.88), ...BODY[kind]()];
export const lamp = (health: Health): Mesh | null => (health === "odd" ? gem(0.16, 0.24, ["orange", "coral"]) : health === "silent" ? gem(0.14, 0.2, "deep") : null);

// A line ends at the edge of the two plates, not in the middle of the houses. The arrow stands nearer to what is needed.
export function lineOf(from: V, to: V): { from: V; to: V; arrow: V; turn: number } {
  const [dx, dz] = [to[0] - from[0], to[2] - from[2]], long = Math.hypot(dx, dz) || 1, cut = Math.min(0.9, long / 3), on = (d: number): V => [from[0] + (dx * d) / long, -0.12, from[2] + (dz * d) / long];
  return { from: on(cut), to: on(long - cut), arrow: on(cut + (long - 2 * cut) * 0.72), turn: Math.atan2(dx, dz) };
}
