// The causal graph as it stood at one moment. A box counts from the time the package gives for it: a step from the end of its run, a table from the end
// of the step that wrote it, a source from the first step that read it, a change from when it was made. Where no time is known, the box says so.
import type { Incident } from "../types/api.ts";
import type { CausalGraph, CausalNode } from "./graph.ts";
import { amount, count, instant, list, sentence } from "./words.ts";

export interface Moment { at: string; says: string }

const has = (time: string | null | undefined): time is string => Boolean(time) && Number.isFinite(instant(time ?? ""));

export function momentsOf(incident: Incident, graph: CausalGraph): Moment[] {
  const { changes, runs, alert, report } = incident.picture, drawn = new Set(graph.nodes.map((n) => n.id)), at = new Map<number, { at: string; says: string[] }>();
  const add = (time: string | null | undefined, says: string) => {
    if (!has(time)) return;
    const known = at.get(instant(time)) ?? { at: time, says: [] };
    if (!known.says.includes(says)) known.says.push(says);
    at.set(instant(time), known);
  };
  for (const c of changes) if (drawn.has(c.id)) add(c.at, `a change was made, "${c.summary}"`);
  for (const r of runs) if (drawn.has(r.job)) {
    if (has(r.end)) add(r.start, `${r.job} started`);
    add(r.end ?? r.start, r.status === "SUCCESS" ? `${r.job} finished` : r.status === "SKIPPED" ? `${r.job} was skipped` : `${r.job} ended as ${r.status.toLowerCase()}`);
  }
  add(alert.fired_at, `alert on ${report}${alert.observed === null ? "" : `, which said ${amount(alert.observed)}`}`);
  return [...at.entries()].sort(([a], [b]) => a - b).map(([, m]) => ({ at: m.at, says: sentence(m.says.length > 3 ? `${list(m.says.slice(0, 2))}, and ${count(m.says.length - 2, "more thing")}` : list(m.says)) }));
}

// From when each box counts, in milliseconds. null: the package gives no time for it.
export function clockOf(graph: CausalGraph, incident: Incident): Map<string, number | null> {
  const { changes, runs, alert, report } = incident.picture, run = new Map(runs.map((r) => [r.job, r])), feeds = graph.edges.filter((e) => e.kind === "feeds");
  const time = (iso: string | null | undefined) => (has(iso) ? instant(iso) : null), begun = (job: string) => time(run.get(job)?.start), ended = (job: string) => time(run.get(job)?.end ?? run.get(job)?.start), known = (found: (number | null)[]) => found.filter((t) => t !== null);
  return new Map(graph.nodes.map((n): [string, number | null] => {
    if (n.kind === "change") return [n.id, time(changes.find((c) => c.id === n.id)?.at)];
    if (run.has(n.id)) return [n.id, ended(n.id)];
    if (n.id === report) return [n.id, time(alert.fired_at)];
    const written = known(feeds.filter((e) => e.to === n.id).map((e) => ended(e.from)));
    if (written.length) return [n.id, Math.max(...written)];
    const used = n.kind === "source" || n.kind === "shared" ? known(graph.edges.filter((e) => e.from === n.id).map((e) => begun(e.to))) : [];
    return [n.id, used.length ? Math.min(...used) : null];
  }));
}

export function asOf(graph: CausalGraph, incident: Incident, at: string | null): CausalGraph {
  if (!has(at)) return graph;
  const now = instant(at), from = clockOf(graph, incident), runs = new Map(incident.picture.runs.map((r) => [r.job, r])), there = (id: string) => { const t = from.get(id) ?? null; return t !== null && t <= now; };
  const says = (n: CausalNode): string => {
    if ((from.get(n.id) ?? null) === null) return "When is not known";
    const run = runs.get(n.id);
    return has(run?.start) && instant(run.start) <= now ? "Running" : run ? "Had not run yet" : n.kind === "source" ? "Not read yet" : "Not written yet";
  };
  const nodes = graph.nodes.filter((n) => there(n.id) || (n.kind !== "change" && n.kind !== "shared")).map((n): CausalNode => (there(n.id) ? n : { ...n, mark: "unknown", note: says(n) })), drawn = new Set(nodes.map((n) => n.id));
  return { ...graph, nodes, edges: graph.edges.filter((e) => drawn.has(e.from) && drawn.has(e.to)).map((e) => (e.hot && !(there(e.from) && there(e.to)) ? { ...e, hot: false } : e)) };
}
