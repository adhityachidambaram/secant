// The causal graph of one incident: the pipeline as the platform declares it, and the suspects tied to it. Every line has a source in the package.
import type { Incident, NodeState, SuspectVerdict } from "../types/api.ts";
import { causesOf, courtOf } from "./incident.ts";

export type NodeKind = "source" | "table" | "job" | "report" | "change" | "shared";
export type Mark = "root" | "abnormal" | "hit" | "ok" | "unknown";
export interface CausalNode {
  id: string;
  kind: NodeKind;
  mark: Mark;
  title: string;
  note: string;
  layer: number;
  onPath: boolean;
  verdict: SuspectVerdict | null;
  suspect: string | null;
  x: number;
  y: number;
}
export type EdgeKind = "feeds" | "changed" | "explains" | "uses";
export interface CausalEdge { id: string; from: string; to: string; kind: EdgeKind; hot: boolean; path: string }
export interface CausalGraph { nodes: CausalNode[]; edges: CausalEdge[]; hidden: number; width: number; height: number }

export const WIDE = 196, TALL = 56;
const ACROSS = 44, APART = 18, LANE = 12, BAND = 40;

const STATE: Record<NodeState, string> = { ok: "Nothing unusual", abnormal: "Unusual that day", failed: "Failed", skipped: "Did not run", unknown: "Not measured" };
export const TESTED = ["T5", "T8", "T9", "T4", "LINK"];

export interface Shared { id: string; jobs: string[] }
export interface GraphOptions { all?: boolean; changes?: "tested" | "all" | "none"; shared?: Shared[] }

const markOf = (n: { root: boolean; hit: boolean; state: NodeState }): Mark =>
  n.root ? "root" : n.state === "abnormal" || n.state === "failed" ? "abnormal" : n.hit ? "hit" : n.state === "ok" ? "ok" : "unknown";

export function graphOf(incident: Incident, { all = false, changes = "tested", shared = [] }: GraphOptions = {}): CausalGraph {
  const { picture } = incident, court = courtOf(incident), suspects = court.suspects ?? {}, causes = new Set(causesOf(incident)), fed = new Set(picture.edges.map(([, to]) => to));
  const near = picture.nodes.filter((n) => all || picture.nodes.length <= 24 || n.on_path || n.root || n.hit), ids = new Set(near.map((n) => n.id));
  const layers = [...new Set(near.map((n) => n.layer))].sort((a, b) => a - b), nodes: CausalNode[] = near.map((n) => ({
    id: n.id, kind: n.kind === "table" && !fed.has(n.id) ? "source" : n.kind, mark: markOf(n), title: n.id, layer: layers.indexOf(n.layer), onPath: n.on_path, x: 0, y: 0,
    note: n.root ? "The fault entered here" : n.why ?? (n.hit ? "Built from the damage" : STATE[n.state]), suspect: suspects[`job:${n.id}`] ? `job:${n.id}` : suspects[`table:${n.id}`] ? `table:${n.id}` : null, verdict: suspects[`job:${n.id}`]?.verdict ?? null,
  }));

  const { height, paths } = place(nodes, picture.edges.filter(([a, b]) => ids.has(a) && ids.has(b))), at = new Map(nodes.map((n) => [n.id, n]));
  const lineage = picture.edges.filter(([a, b]) => ids.has(a) && ids.has(b)).map(([from, to]): CausalEdge => {
    const [a, b] = [at.get(from), at.get(to)], harmed = (n?: CausalNode) => n?.mark === "root" || Boolean(picture.nodes.find((p) => p.id === n?.id)?.hit);
    return { id: `${from}>${to}`, from, to, kind: "feeds", hot: harmed(a) && harmed(b), path: paths.get(`${from}>${to}`) ?? "" };
  });

  const explains = Object.entries(suspects).flatMap(([id, s]) => (s.explained_by ? [{ from: s.explained_by, to: id }] : []));
  const jobOf = (id: string): string | null => (id.startsWith("job:") && at.has(id.slice(4)) ? id.slice(4) : null);
  const wanted = (id: string, verdict: SuspectVerdict | null) => changes === "all" || causes.has(id) || (changes === "tested" && (["PLAUSIBLE", "OPEN", "CONFIRMED"].includes(verdict ?? "") || TESTED.some((t) => t in (suspects[id]?.tests ?? {})) || explains.some((e) => e.from === id)));
  const shown = changes === "none" ? [] : picture.changes.filter((c) => wanted(c.id, c.verdict));
  const outside = [...new Set([...shared.map((s) => s.id), ...Object.keys(suspects).filter((id) => !/^(change|job|table):/.test(id))])].filter((id) => changes !== "none" && (changes === "all" || wanted(id, suspects[id]?.verdict ?? null)));
  const extra: CausalNode[] = [], links: CausalEdge[] = [];
  const verdictMark = (id: string, verdict: SuspectVerdict | null): Mark => (causes.has(id) ? "root" : verdict === "PLAUSIBLE" || verdict === "OPEN" || verdict === "CONFIRMED" ? "abnormal" : "unknown");
  const targetsOf = (id: string): string[] => explains.filter((e) => e.from === id).flatMap((e) => jobOf(e.to) ?? []);

  for (const c of shown) {
    const verdict = c.verdict ?? suspects[c.id]?.verdict ?? null;
    extra.push({ id: c.id, kind: "change", mark: verdictMark(c.id, verdict), title: c.summary, note: c.target, layer: at.get(c.target)?.layer ?? at.get(targetsOf(c.id)[0] ?? "")?.layer ?? 0, onPath: false, verdict, suspect: c.id, x: 0, y: 0 });
  }
  for (const id of outside) {
    const jobs = shared.find((s) => s.id === id)?.jobs.filter((j) => at.has(j)) ?? [], verdict = suspects[id]?.verdict ?? null, own = Object.values(suspects).length ? targetsOf(id) : [];
    extra.push({ id, kind: "shared", mark: verdictMark(id, verdict), title: id.slice(id.indexOf(":") + 1), note: suspects[id]?.summary ?? "", layer: at.get(jobs[0] ?? own[0] ?? "")?.layer ?? 0, onPath: false, verdict, suspect: id, x: 0, y: 0 });
  }
  const above = new Map<number, number>();
  for (const n of extra) {
    const row = above.get(n.layer) ?? 0;
    above.set(n.layer, row + 1);
    n.x = n.layer * (WIDE + ACROSS);
    n.y = -BAND - TALL - row * (TALL + APART);
    at.set(n.id, n);
  }
  const tie = (from: string, to: string, kind: EdgeKind) => {
    const [a, b] = [at.get(from), at.get(to)];
    if (a && b && !links.some((l) => l.from === from && l.to === to)) links.push({ id: `${kind}:${from}>${to}`, from, to, kind, hot: a.mark === "root", path: gutter(a, b, links.length) });
  };
  for (const c of shown) if (at.has(c.target)) tie(c.id, c.target, "changed");
  for (const s of shared) for (const job of s.jobs) tie(s.id, job, "uses");
  for (const e of explains) {
    const job = jobOf(e.to), from = jobOf(e.from) ?? e.from;
    if (job && job !== from) tie(from, job, "explains");
    else if (at.has(e.to)) tie(from, e.to, "explains");
  }
  const total = picture.changes.length + outside.length, top = Math.min(0, ...extra.map((n) => n.y));
  return { nodes: [...nodes, ...extra], edges: [...lineage, ...links], hidden: picture.nodes.length - near.length + (changes === "none" ? 0 : total - extra.length), width: layers.length * (WIDE + ACROSS) - ACROSS, height: height - top };
}

// Columns from the sources to the report. An edge that skips a column gets a lane of its own there, so it never runs behind a box.
export function place(nodes: Pick<CausalNode, "id" | "layer" | "x" | "y">[], edges: [string, string][]): { height: number; paths: Map<string, string> } {
  type Slot = { id: string; tall: number; x: number; y: number };
  const columns: Slot[][] = [], slot = new Map<string, Slot>(), layer = new Map(nodes.map((n) => [n.id, n.layer]));
  const add = (id: string, column: number, tall: number) => { const s = { id, tall, x: column * (WIDE + ACROSS), y: 0 }; (columns[column] ??= []).push(s); slot.set(id, s); };
  for (const n of nodes) add(n.id, n.layer, TALL);
  const ways = edges.map(([a, b]) => {
    const between: string[] = [];
    for (let i = (layer.get(a) ?? 0) + 1; i < (layer.get(b) ?? 0); i++) { const id = `${a}>${b}@${i}`; add(id, i, LANE); between.push(id); }
    return [a, ...between, b];
  });
  const before = new Map<string, string[]>();
  for (const way of ways) way.slice(1).forEach((id, i) => before.set(id, [...(before.get(id) ?? []), way[i] ?? ""]));
  const sum = (column: Slot[]) => column.reduce((s, n) => s + n.tall + APART, -APART), height = Math.max(TALL, ...columns.filter(Boolean).map(sum));
  for (const column of columns.filter(Boolean)) {
    const middle = (id: string) => { const s = slot.get(id); return s ? s.y + s.tall / 2 : height / 2; };
    const wish = new Map(column.map((n) => { const from = before.get(n.id) ?? []; return [n.id, from.length ? from.reduce((t, id) => t + middle(id), 0) / from.length : height / 2]; }));
    column.sort((a, b) => (wish.get(a.id) ?? 0) - (wish.get(b.id) ?? 0) || a.id.localeCompare(b.id));
    let y = (height - sum(column)) / 2;
    for (const s of column) { s.y = y; y += s.tall + APART; }
  }
  for (const n of nodes) { const s = slot.get(n.id); if (s) { n.x = s.x; n.y = s.y; } }
  const paths = new Map(ways.map((way) => [`${way[0]}>${way.at(-1)}`, way.slice(1).map((id, i) => {
    const p = slot.get(way[i] ?? ""), q = slot.get(id);
    if (!p || !q) return "";
    const [x1, y1, x2, y2] = [p.x + WIDE, p.y + p.tall / 2, q.x, q.y + q.tall / 2], bend = Math.max(18, (x2 - x1) / 2);
    return `${i ? "L" : "M"}${x1} ${y1}C${x1 + bend} ${y1} ${x2 - bend} ${y2} ${x2} ${y2}`;
  }).join("")]));
  return { height, paths };
}

// From a suspect above the pipeline, down the space beside the column, into the box it touches.
function gutter(a: CausalNode, b: CausalNode, nth: number): string {
  const gap = b.x - 12 - (nth % 3) * 7, y1 = a.y + TALL / 2, y2 = b.y + TALL / 2, r = 6;
  if (b.x > a.x + WIDE) return `M${a.x + WIDE} ${y1}H${gap - r}Q${gap} ${y1} ${gap} ${y1 + r}V${y2 - r}Q${gap} ${y2} ${gap + r} ${y2}H${b.x}`;
  return `M${a.x} ${y1}H${gap + r}Q${gap} ${y1} ${gap} ${y1 + r}V${y2 - r}Q${gap} ${y2} ${gap + r} ${y2}H${b.x}`;
}

// Everything a box was built from, and everything built from it.
export function reach(edges: CausalEdge[], start: string): Set<string> {
  const seen = new Set([start]);
  for (const [near, far] of [["to", "from"], ["from", "to"]] as const) {
    const open = [start];
    while (open.length) {
      const id = open.pop();
      for (const e of edges) if (e[near] === id && !seen.has(e[far])) { seen.add(e[far]); open.push(e[far]); }
    }
  }
  return seen;
}
