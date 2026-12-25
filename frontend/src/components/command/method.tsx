import { FileSearch, FlaskConical, Hand, type LucideIcon, Radar, Wrench } from "lucide-react";
import { cn } from "@/lib/cn";

const STEPS: [LucideIcon, string, string, string][] = [
  [Radar, "Observe", "The number is off", "text-cyan"],
  [FileSearch, "Investigate", "Evidence and suspects", "text-cyan"],
  [FlaskConical, "Diagnose", "Undo each suspect on a copy", "text-violet"],
  [Wrench, "Recommend", "The smallest repair", "text-cyan"],
  [Hand, "Stop", "A person decides", "text-amber"],
];

// What Secant does, in the order it does it.
export const Method = () => (
  <ol aria-label="How Secant works" className="grid gap-px overflow-hidden rounded-md border border-line bg-line sm:grid-cols-5">
    {STEPS.map(([Icon, name, what, color], i) => (
      <li key={name} className={cn("flex items-center gap-2.5 bg-sunk px-3 py-2", i === 4 && "hatch")}><Icon className={cn("size-4.5 shrink-0", color)} aria-hidden /><span className="min-w-0 leading-tight"><span className="wide block text-sm font-semibold">{name}</span><span className="block text-xs text-soft">{what}</span></span></li>
    ))}
  </ol>
);
