import { Activity, BookOpen, Boxes, ClipboardList, FileSearch, FileStack, FlaskConical, Gauge, Gavel, type LucideIcon, Network, Shapes, Siren, Trophy, Users, Waypoints, Wrench } from "lucide-react";
import type { Permission } from "@/types/api";

export interface NavItem { to: string; label: string; icon: LucideIcon; end?: boolean; about: string }
export interface NavGroup { title: string | null; items: NavItem[]; right?: Permission }

export const OPERATE: NavGroup = { title: null, items: [
  { to: "/", label: "Command Center", icon: Gauge, end: true, about: "What needs somebody now" },
  { to: "/incidents", label: "Incidents", icon: ClipboardList, end: true, about: "Every incident, with search" },
  { to: "/intake", label: "Universal Intake", icon: FileStack, about: "Hand in files, or say what happened" },
  { to: "/map", label: "Infrastructure Map", icon: Waypoints, about: "Your servers, and what needs what" },
  { to: "/signals", label: "Signal Observatory", icon: Activity, about: "Live readings of your servers" },
] };
export const investigate = (id: string): NavGroup => {
  const at = `/incidents/${encodeURIComponent(id)}`;
  return { title: "Selected incident", items: [
    { to: at, label: "War Room", icon: Siren, end: true, about: "The whole incident on one page" },
    { to: `${at}/breakdown`, label: "Decomposition", icon: Shapes, about: "What the evidence holds, and where" },
    { to: `${at}/graph`, label: "Causal Graph", icon: Network, about: "How the fault travelled" },
    { to: `${at}/evidence`, label: "Evidence", icon: FileSearch, about: "Every record behind the answer" },
    { to: `${at}/replay`, label: "Replay Lab", icon: FlaskConical, about: "Each undo, before and after" },
  ] };
};
export const DECIDE: NavGroup = { title: "Decide", items: [
  { to: "/remediation", label: "Remediation", icon: Wrench, about: "Repairs that are prepared" },
  { to: "/approvals", label: "Approvals", icon: Gavel, about: "What waits for a signature" },
] };
export const PROOF: NavGroup = { title: "Proof", items: [
  { to: "/benchmarks", label: "Benchmark Lab", icon: Trophy, about: "What was measured, and on what" },
  { to: "/playbooks", label: "Playbooks", icon: BookOpen, about: "Known failures and past incidents" },
] };
export const MANAGE: NavGroup = { title: "Manage", right: "manage", items: [
  { to: "/people", label: "People", icon: Users, about: "Who may sign in, and with which role" },
  { to: "/audit", label: "Audit log", icon: Boxes, about: "Everything that was done here" },
] };
