import { AlarmClock, BellRing, Check, CircleDot, GitCommitHorizontal, Hand, Moon, OctagonAlert } from "lucide-react";
import { useState } from "react";
import { Cite } from "@/components/investigation/evidence-context";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { Skeleton } from "@/components/ui/states";
import { useTrace } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { eventsOf, type PlatformEvent } from "@/lib/incident";
import { processOf } from "@/lib/stages";
import { count, here, instant, moment } from "@/lib/words";
import type { Incident } from "@/types/api";

const line = "relative grid grid-cols-[1.5rem_1fr_auto] gap-x-3 pb-4 last:pb-0 before:absolute before:top-6 before:bottom-0 before:left-[0.72rem] before:w-px before:bg-line last:before:hidden";
const spot = "grid size-6 place-items-center rounded-full border bg-panel [&_svg]:size-3.5";

export function ProcessPanel({ incident, className }: { incident: Incident; className?: string }) {
  const trace = useTrace(incident.id, incident.shown_version), steps = processOf(incident, trace.data), start = steps.find((s) => s.at)?.at;
  return (
    <Panel className={className} title="How the investigation went" about={start ? `Started ${here(start)}. Every step is in the hash-chained trace.` : undefined}>
      {trace.isPending ? <Skeleton rows={7} className="p-0" /> : (
        <ol>
          {steps.map((s) => (
            <li key={s.key} className={line}>
              <span className={cn(spot, s.person ? "border-amber text-amber" : s.key === "gate" ? "border-amber/60 text-amber" : s.key === "replay" || s.key === "verify" ? "border-violet/60 text-violet" : "border-edge text-cyan", !s.done && "border-dashed")}>{s.person || s.key === "gate" ? <Hand aria-hidden /> : <Check aria-hidden />}</span>
              <div className="min-w-0"><p className="font-medium">{s.title}</p>{s.note && <p className="text-sm break-words text-soft">{s.note}</p>}</div>
              <time className="num pt-0.5 text-xs text-faint">{s.at && start ? (s.person || s.key.startsWith("check") ? here(s.at) : `${((instant(s.at) - instant(start)) / 1000).toFixed(1)} s`) : ""}</time>
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}

const LOOK: Record<PlatformEvent["kind"], [typeof Check, string]> = {
  cause: [OctagonAlert, "border-red text-red"], change: [GitCommitHorizontal, "border-edge text-cyan"], cleared: [GitCommitHorizontal, "border-edge text-faint"], run: [Moon, "border-edge text-soft"], failure: [CircleDot, "border-amber text-amber"], due: [AlarmClock, "border-edge text-soft"], alert: [BellRing, "border-amber text-amber"],
};

export function EventsPanel({ incident, className }: { incident: Incident; className?: string }) {
  const events = eventsOf(incident), [all, setAll] = useState(false), hidden = Math.max(0, events.length - 8), shown = all ? events : events.filter((e, i) => i >= hidden || e.kind === "cause");
  return (
    <Panel className={className} title="What happened on the platform" about="Changes, the nightly run and the alert, in the platform's own time.">
      <ol>
        {shown.map((e, i) => {
          const [Icon, color] = LOOK[e.kind];
          return (
            <li key={`${e.at}${i}`} className={line}>
              <span className={cn(spot, color)}><Icon aria-hidden /></span>
              <div className="min-w-0"><p className={cn("break-words", e.kind === "cause" ? "font-semibold" : e.kind === "cleared" ? "text-soft" : "font-medium")}>{e.title}</p>{e.note && <p className="text-sm break-words text-soft">{e.kind === "cause" && <strong className="font-medium text-red">The cause. </strong>}{e.note}</p>}{e.evidence && e.kind === "cause" && <Cite id={e.evidence} className="mt-1" />}</div>
              <time className="num pt-0.5 text-right text-xs text-faint">{moment(e.at)}<span className="block">{e.apart}</span></time>
            </li>
          );
        })}
      </ol>
      {hidden > 0 && <Button variant="ghost" className="mt-3" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${count(hidden, "earlier event")}`}</Button>}
    </Panel>
  );
}
