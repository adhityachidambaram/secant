import { BellRing, CheckCheck, CircleSlash, LoaderCircle, type LucideIcon, Moon } from "lucide-react";
import { Link } from "react-router";
import { Panel } from "@/components/ui/panel";
import { cn } from "@/lib/cn";
import { lastWord } from "@/lib/steps";
import { RUN, ago, day, finding, here, inShort } from "@/lib/words";
import type { IncidentLine, Run, RunState } from "@/types/api";

const LOOK: Record<RunState, [LucideIcon, string]> = { queued: [LoaderCircle, "text-violet"], running: [LoaderCircle, "text-violet"], quiet: [Moon, "text-green"], incident: [BellRing, "text-amber"], verified: [CheckCheck, "text-green"], failed: [CircleSlash, "text-amber"] };

export function Activity({ runs, incidents }: { runs: Run[]; incidents: IncidentLine[] }) {
  const known = new Map(incidents.map((i) => [i.id, i]));
  return (
    <Panel title="Activity" about="Every investigation and every check of a repair, the newest first.">
      {!runs.length ? <p className="text-soft">Nothing has run yet.</p> : (
        <ol className="scroll-thin max-h-96 overflow-y-auto pr-1">
          {runs.slice(0, 30).map((r) => {
            const [Icon, color] = LOOK[r.state], found = r.state === "incident" ? known.get(r.incident_id ?? "") : undefined;
            return (
              <li key={r.id} className="relative grid grid-cols-[1.5rem_1fr_auto] gap-x-3 pb-3.5 last:pb-0 before:absolute before:top-6 before:bottom-0 before:left-[0.72rem] before:w-px before:bg-line last:before:hidden">
                <span className="grid size-6 place-items-center rounded-full border border-edge bg-panel"><Icon className={cn("size-3.5", color, (r.state === "running" || r.state === "queued") && "turns")} aria-hidden /></span>
                <div className="min-w-0"><Link to={r.incident_id && r.kind === "check" && r.state === "incident" ? `/incidents/${encodeURIComponent(r.incident_id)}` : `/runs/${r.id}`} className="line-clamp-2 underline-offset-3 hover:text-cyan hover:underline">{found ? inShort(found.headline) : r.message ? inShort(lastWord(r)) : RUN[r.state]}</Link><p className="truncate text-xs text-faint">{r.kind === "verify" ? "Check of a repair" : found ? finding(found.verdict, found.band) : RUN[r.state]}, {r.project}{r.day && `, ${day(r.day, false)}`}</p></div>
                <time className="num pt-0.5 text-xs whitespace-nowrap text-faint" title={here(r.created_at)}>{ago(r.created_at)}</time>
              </li>
            );
          })}
        </ol>
      )}
    </Panel>
  );
}
