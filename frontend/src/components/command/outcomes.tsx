import { Panel } from "@/components/ui/panel";
import { count, finding } from "@/lib/words";
import type { IncidentLine, Run } from "@/types/api";

// How the investigations here ended, as plain counts.
export function Outcomes({ incidents, runs }: { incidents: IncidentLine[]; runs: Run[] }) {
  const tally = new Map<string, number>(), add = (name: string) => tally.set(name, (tally.get(name) ?? 0) + 1);
  for (const i of incidents) add(finding(i.verdict, i.band));
  for (const r of runs) if (r.state === "quiet") add("Nothing unusual that day");
  const rows = [...tally.entries()].sort((a, b) => b[1] - a[1]), most = Math.max(1, ...rows.map(([, n]) => n)), total = rows.reduce((n, r) => n + r[1], 0);
  return (
    <Panel title="Diagnostic outcomes" about={total ? `How ${count(total, "investigation")} on this service ended.` : undefined}>
      {!rows.length ? <p className="text-soft">No investigation has ended yet.</p> : (
        <dl className="space-y-3">
          {rows.map(([name, n]) => <div key={name}><div className="flex items-baseline justify-between gap-3"><dt className="text-sm">{name}</dt><dd className="num font-semibold">{n}</dd></div><div aria-hidden className="mt-1 h-1.5 rounded-sm bg-sunk"><div className="h-full rounded-sm bg-[var(--chart-other)]" style={{ width: `${(100 * n) / most}%` }} /></div></div>)}
        </dl>
      )}
    </Panel>
  );
}
