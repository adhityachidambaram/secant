import { Link } from "react-router";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { cn } from "@/lib/cn";
import { RUN, ago, count } from "@/lib/words";
import { useConsole } from "@/stores/console";
import type { Health, Project } from "@/types/api";

export function PlatformStatus({ health, lost, projects }: { health: Health | undefined; lost: boolean; projects: Project[] }) {
  const start = useConsole((s) => s.setStarting), latest = projects.toSorted((a, b) => (b.last_run?.created_at ?? "").localeCompare(a.last_run?.created_at ?? "")).slice(0, 4);
  const rows: [string, string, boolean][] = [
    ["Service", lost ? "Doesn't answer" : health ? "Answers" : "Asking", lost],
    ["Reach", health ? (health.level > 1 ? "Level 2: finds the cause and prepares a repair" : "Level 1: finds the cause") : "", false],
    ["Access to the platform", "Read-only", false],
    ["Queue", health ? (health.runs_waiting ? `${count(health.runs_waiting, "run")} waiting` : "Empty") : "", false],
  ];
  return (
    <Panel title="Platform status" aside={<Button variant="ghost" onClick={() => start(true)}>{count(projects.length, "project")}</Button>}>
      <dl className="space-y-2">{rows.map(([name, value, bad]) => <div key={name} className="flex items-baseline justify-between gap-4"><dt className="text-sm text-soft">{name}</dt><dd className={cn("text-right text-sm font-medium", bad && "text-amber")}>{value}</dd></div>)}</dl>
      {latest.length > 0 && <ul className="mt-4 space-y-2 border-t border-line pt-3">{latest.map((p) => <li key={p.id} className="flex items-baseline justify-between gap-3 text-sm"><span className="truncate">{p.name}</span>{p.last_run ? <Link to={`/runs/${p.last_run.id}`} className="shrink-0 text-xs text-soft underline-offset-3 hover:text-cyan hover:underline">{RUN[p.last_run.state]}, {ago(p.last_run.created_at)}</Link> : <span className="shrink-0 text-xs text-faint">Not looked at yet</span>}</li>)}</ul>}
    </Panel>
  );
}
