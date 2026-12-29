import { CheckCircle2, CircleDashed, CircleDot, CircleHelp, CornerDownRight, type LucideIcon, MinusCircle, OctagonAlert, TriangleAlert } from "lucide-react";
import { Chip, type Tone } from "@/components/ui/chip";
import { cn } from "@/lib/cn";
import { OUTCOME, RUN, SEVERITY, STATUS, standing } from "@/lib/words";
import type { Outcome, RunState, Severity, Status, SuspectVerdict } from "@/types/api";

const SEVERITY_TONE: Record<Severity, Tone> = { CRITICAL: "red", HIGH: "amber", MEDIUM: "amber", LOW: "neutral", INFO: "neutral" };
export const SeverityChip = ({ severity }: { severity: Severity }) => (
  <Chip tone={SEVERITY_TONE[severity]}>{severity === "CRITICAL" ? <OctagonAlert aria-hidden /> : <TriangleAlert aria-hidden />}{SEVERITY[severity]}</Chip>
);

const STATUS_LOOK: Record<Status, [Tone, LucideIcon]> = { waiting: ["amber", CircleDot], approved: ["green", CheckCircle2], fixed: ["green", CheckCircle2], not_fixed: ["amber", TriangleAlert], rejected: ["neutral", MinusCircle], sent_back: ["neutral", CornerDownRight] };
export function StatusChip({ status }: { status: Status }) {
  const [tone, Icon] = STATUS_LOOK[status];
  return <Chip tone={tone}><Icon aria-hidden />{STATUS[status]}</Chip>;
}

const DOT: Record<Status, string> = { waiting: "bg-amber", not_fixed: "bg-amber", approved: "bg-cyan", fixed: "bg-green", rejected: "bg-faint", sent_back: "bg-faint" };
export const StatusDot = ({ status, className }: { status: Status; className?: string }) => <span role="img" aria-label={STATUS[status]} className={cn("inline-block size-2 shrink-0 rounded-full", DOT[status], className)} />;

const RUN_TONE: Record<RunState, Tone> = { queued: "neutral", running: "violet", quiet: "green", incident: "amber", verified: "green", failed: "amber" };
export const RunChip = ({ state }: { state: RunState }) => <Chip tone={RUN_TONE[state]}>{(state === "running" || state === "queued") && <span aria-hidden className="breathes size-1.5 rounded-full bg-current" />}{RUN[state]}</Chip>;

// Shape carries the meaning of a test's outcome; colour only repeats it.
export function OutcomeMark({ outcome, className }: { outcome: Outcome; className?: string }) {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" aria-hidden className={cn("inline-block shrink-0", outcome === "SUPPORTS" ? "text-amber" : outcome === "CLEARED" ? "text-green" : "text-faint", className)}>
      {outcome === "SUPPORTS" && <circle cx="8" cy="8" r="5" fill="currentColor" />}
      {outcome === "CLEARED" && <path d="M2.5 8h11" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" />}
      {outcome === "NOT_TESTABLE" && <circle cx="8" cy="8" r="4.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeDasharray="2 2.4" />}
      {outcome === "SYMPTOM" && <path d="M4 3.5 8.5 8 4 12.5M8.5 3.5 13 8l-4.5 4.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />}
    </svg>
  );
}
export const OutcomeLegend = () => (
  <ul className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-soft">
    {(Object.entries(OUTCOME) as [Outcome, string][]).map(([key, word]) => <li key={key} className="flex items-center gap-1.5"><OutcomeMark outcome={key} />{word}</li>)}
  </ul>
);

const VERDICT_LOOK: Record<SuspectVerdict, [Tone, LucideIcon]> = {
  CONFIRMED: ["red", CircleDot], PLAUSIBLE: ["amber", CircleHelp], OPEN: ["amber", CircleHelp], UNPLACED: ["neutral", CircleDashed], NOT_TESTABLE: ["neutral", CircleDashed], SYMPTOM: ["neutral", CornerDownRight], CLEARED: ["green", MinusCircle],
};
type Answer = Parameters<typeof standing>[2];
export function SuspectChip({ id, verdict, answer }: { id: string; verdict: SuspectVerdict | null; answer?: Answer }) {
  const guilty = answer?.causes?.includes(id) || id === answer?.root, [tone, Icon] = verdict ? VERDICT_LOOK[verdict] : (["violet", CircleDashed] as const);
  return <Chip tone={guilty ? (answer?.band === "LOW" ? "amber" : "red") : tone}><Icon aria-hidden />{standing(id, verdict, answer)}</Chip>;
}
