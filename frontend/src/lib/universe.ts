// What stands around the core on the first page. Every island is something that exists here, and what it says is counted from what the service answered.
import type { Asset, IncidentLine, Project, Run } from "../types/api.ts";
import { ISO, type V, ground } from "./lowpoly.ts";
import { RUN, count } from "./words.ts";

export type Beacon = "waits" | "works" | "well" | "off" | "none";
export interface Island { id: string; name: string; says: string; to: string; beacon: Beacon; at: V }

// Where they stand as the reader first sees them: left and right of the core in two staggered rows, so no island hides the words under another.
const PLACES: V[] = ([[-3.2, 0.95], [3.2, 0.95], [-5.1, -1.35], [5.1, -1.35], [-7.1, 0.95], [7.1, 0.95], [-1.75, -1.6], [1.75, -1.6]] as const).map(([x, up]) => ground(x, up, ISO));
export const MOST_PROJECTS = 4;

function ofProject(p: Project, runs: Run[], incidents: IncidentLine[]): Omit<Island, "at"> {
  const going = runs.find((r) => r.project === p.name && (r.state === "running" || r.state === "queued")), waits = incidents.filter((i) => i.project === p.name && i.status === "waiting").length, last = p.last_run, base = { id: `project-${p.id}`, name: p.name };
  if (going) return { ...base, says: "Being investigated", to: `/runs/${going.id}`, beacon: "works" };
  if (waits) return { ...base, says: `${count(waits, "incident")} waiting`, to: "/incidents", beacon: "waits" };
  if (!last) return { ...base, says: "Not looked at yet", to: "/", beacon: "none" };
  return { ...base, says: RUN[last.state], to: `/runs/${last.id}`, beacon: last.state === "failed" ? "off" : "well" };
}

function ofServer(a: Asset): Omit<Island, "at"> {
  const base = { id: `server-${a.id}`, name: a.name, to: `/signals?server=${a.id}` };
  if (a.state === "never") return { ...base, says: "Waits for its first reading", beacon: "none" };
  if (a.open_signals) return { ...base, says: `${count(a.open_signals, "signal")} open`, beacon: "waits" };
  return a.state === "silent" ? { ...base, says: "Sends nothing", beacon: "off" } : { ...base, says: "Nothing unusual", beacon: "well" };
}

export function islands(projects: Project[], runs: Run[], incidents: IncidentLine[], assets: Asset[] = []): Island[] {
  const open = incidents.filter((i) => ["waiting", "approved", "not_fixed"].includes(i.status)).length, waits = incidents.filter((i) => i.status === "waiting").length, going = runs.filter((r) => r.state === "running" || r.state === "queued").length, signals = assets.reduce((n, a) => n + a.open_signals, 0);
  const own: Omit<Island, "at">[] = [
    { id: "monitoring", name: "Monitoring", says: signals ? `${count(signals, "signal")} open` : assets.length ? `${count(assets.length, "server")} watched` : "No server yet", to: "/map", beacon: signals ? "waits" : assets.some((a) => a.state === "live") ? "well" : "none" },
    { id: "investigations", name: "Investigations", says: going ? `${going} under way` : incidents.length ? `${open} open of ${incidents.length}` : "Hand something in", to: "/incidents", beacon: going ? "works" : open ? "waits" : incidents.length ? "well" : "none" },
    { id: "approvals", name: "Fix and Approve", says: waits ? `${waits} waiting` : "Nothing waits", to: "/approvals", beacon: waits ? "waits" : "well" },
    { id: "proof", name: "Proof and Admin", says: "What was measured", to: "/benchmarks", beacon: "none" },
  ];
  const servers = assets.toSorted((a, b) => b.open_signals - a.open_signals || a.name.localeCompare(b.name)).slice(0, Math.max(MOST_PROJECTS / 2, MOST_PROJECTS - projects.length)).map(ofServer);
  const latest = [...servers, ...projects.toSorted((a, b) => (b.last_run?.created_at ?? "").localeCompare(a.last_run?.created_at ?? "")).slice(0, MOST_PROJECTS - servers.length).map((p) => ofProject(p, runs, incidents))];
  // Servers, projects and pages take turns, so both sides of the core are filled.
  const mixed = Array.from({ length: Math.max(own.length, latest.length) }, (_, i) => [latest[i], own[i]]).flat().filter((x) => x !== undefined);
  return mixed.map((x, i) => ({ ...x, at: PLACES[i] ?? [0, 0, 0] }));
}
