// Five dashboards. Each opens on its first part, and its other parts are tabs. Every page keeps the address it always had.
import { Activity, Gauge, Gavel, type LucideIcon, Siren, Trophy } from "lucide-react";
import type { Permission } from "../types/api.ts";

export interface Tab { to: string; label: string; end?: boolean; right?: Permission }
export interface Dashboard { to: string; label: string; icon: LucideIcon; about: string; tabs: Tab[]; also?: string[] }

export const DASHBOARDS: Dashboard[] = [
  { to: "/", label: "Command Center", icon: Gauge, about: "What needs somebody now", tabs: [] },
  { to: "/map", label: "Monitoring", icon: Activity, about: "Your servers, live, and what is connected", tabs: [{ to: "/map", label: "Server map" }, { to: "/signals", label: "Live signals" }, { to: "/connections", label: "Connections" }] },
  { to: "/intake", label: "Investigations", icon: Siren, about: "Hand something in, and see what was found", tabs: [{ to: "/intake", label: "Hand in", right: "check" }, { to: "/incidents", label: "All incidents", end: true }], also: ["/runs"] },
  { to: "/remediation", label: "Fix and Approve", icon: Gavel, about: "Repairs that are prepared, and who signs them", tabs: [{ to: "/remediation", label: "Repair plans" }, { to: "/approvals", label: "Approvals" }] },
  { to: "/benchmarks", label: "Proof and Admin", icon: Trophy, about: "What was measured, what is known, who did what", tabs: [{ to: "/benchmarks", label: "Benchmarks" }, { to: "/playbooks", label: "Playbooks" }, { to: "/people", label: "People", right: "manage" }, { to: "/audit", label: "Audit log", right: "manage" }] },
];

const under = (path: string, to: string): boolean => path === to || path.startsWith(`${to}/`);
export const dashboardOf = (path: string): Dashboard | null => DASHBOARDS.find((d) => (d.to === "/" ? path === "/" : [...d.tabs.map((t) => t.to), ...(d.also ?? [])].some((to) => under(path, to)))) ?? null;

// Where somebody with these rights lands: on the first part that is theirs.
export const opensOn = (d: Dashboard, may: Permission[]): string => d.tabs.find((t) => !t.right || may.includes(t.right))?.to ?? d.to;

export const viewsOf = (incident: string): Tab[] => {
  const at = `/incidents/${encodeURIComponent(incident)}`;
  return [{ to: at, label: "War Room", end: true }, { to: `${at}/breakdown`, label: "Breakdown" }, { to: `${at}/graph`, label: "Causal graph" }, { to: `${at}/evidence`, label: "Evidence" }, { to: `${at}/replay`, label: "Replay" }];
};
