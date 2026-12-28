import { Activity, CheckCheck, Gavel, type LucideIcon, OctagonAlert, Radar } from "lucide-react";
import { Link } from "react-router";
import { cn } from "@/lib/cn";
import type { IncidentLine, Run } from "@/types/api";

interface Cell { to: string; icon: LucideIcon; n: number; label: string; color: string }

// Counted from the incidents and runs the service answers with. Nothing here is a target or an estimate.
export function StatusStrip({ incidents, runs, signals }: { incidents: IncidentLine[]; runs: Run[]; signals: number }) {
  const open = (i: IncidentLine) => ["waiting", "approved", "not_fixed"].includes(i.status), cells: Cell[] = [
    { to: "/incidents?severity=CRITICAL", icon: OctagonAlert, n: incidents.filter((i) => i.severity === "CRITICAL" && open(i)).length, label: "critical and open", color: "text-red" },
    { to: "/signals", icon: Activity, n: signals, label: "signals open on servers", color: "text-amber" },
    { to: "/approvals", icon: Gavel, n: incidents.filter((i) => i.status === "waiting").length, label: "waiting for a decision", color: "text-amber" },
    { to: runs.find((r) => r.state === "running") ? `/runs/${runs.find((r) => r.state === "running")?.id}` : "/incidents", icon: Radar, n: runs.filter((r) => ["queued", "running"].includes(r.state)).length, label: "investigations under way", color: "text-violet" },
    { to: "/incidents?show=done", icon: CheckCheck, n: incidents.filter((i) => i.status === "fixed").length, label: "repaired and checked", color: "text-green" },
  ];
  return (
    <ul className="grid border-t border-line bg-sunk/70 grid-cols-2 divide-line max-lg:gap-px lg:grid-cols-5 lg:divide-x">
      {cells.map((c) => <li key={c.label}><Link to={c.to} className="flex h-full items-center gap-3 px-5 py-3 hover:bg-raised/50"><c.icon className={cn("size-4.5 shrink-0", c.n ? c.color : "text-faint")} aria-hidden /><span className={cn("num wide text-2xl font-semibold", !c.n && "text-faint")}>{c.n}</span><span className="text-sm leading-tight text-soft">{c.label}</span></Link></li>)}
    </ul>
  );
}
