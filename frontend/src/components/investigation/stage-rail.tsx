import { FileSearch, FlaskConical, Hand, type LucideIcon, Radar, Wrench } from "lucide-react";
import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export type StageState = "done" | "now" | "waits" | "ahead" | "skipped";
export interface Stage { key: "observe" | "investigate" | "diagnose" | "recommend" | "stop"; state: StageState; fact: ReactNode; more?: ReactNode }

const ABOUT: Record<Stage["key"], [string, LucideIcon]> = { observe: ["Observe", Radar], investigate: ["Investigate", FileSearch], diagnose: ["Diagnose", FlaskConical], recommend: ["Recommend", Wrench], stop: ["Stop", Hand] };
const LOOK: Record<StageState, string> = {
  done: "border-edge bg-raised text-ink", now: "border-violet bg-violet/15 text-violet", waits: "border-amber bg-amber/15 text-amber", ahead: "border-line bg-sunk text-faint", skipped: "border-dashed border-edge bg-transparent text-faint",
};

// Observe, investigate, diagnose, recommend, stop: how far Secant is, and what each stage found. The last one always belongs to a person.
export function StageRail({ stages, className }: { stages: Stage[]; className?: string }) {
  return (
    <ol aria-label="Stages of the investigation" className={cn("grid gap-y-3 sm:grid-cols-5", className)}>
      {stages.map((s, i) => {
        const [name, Icon] = ABOUT[s.key], last = i === stages.length - 1;
        return (
          <li key={s.key} aria-current={s.state === "now" || s.state === "waits" ? "step" : undefined} className="relative flex gap-3 sm:block sm:pr-4">
            {!last && <span aria-hidden className={cn("absolute top-4 right-1 left-10 hidden h-px sm:block", s.state === "done" ? "bg-edge" : "bg-line")} />}
            <span className={cn("relative grid size-8 shrink-0 place-items-center rounded-full border", LOOK[s.state])}><Icon className={cn("size-4", s.state === "now" && "breathes")} aria-hidden /></span>
            <div className="min-w-0 sm:mt-2">
              <p className={cn("wide text-sm font-semibold", s.state === "ahead" && "text-faint", s.state === "waits" && "text-amber")}>{name}</p>
              <div className={cn("mt-0.5 text-sm leading-snug", s.state === "ahead" ? "text-faint" : "text-soft")}>{s.fact}</div>
              {s.more && <div className="mt-0.5 text-xs text-faint">{s.more}</div>}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
