import { Chip } from "@/components/ui/chip";
import { DECISION, here } from "@/lib/words";
import type { PastDecision } from "@/types/api";

const TONE = { approve: "green", reject: "neutral", send_back: "neutral" } as const;

// Who decided what, on exactly which version of the plan, and why.
export function Signatures({ decisions }: { decisions: PastDecision[] }) {
  return (
    <ol className="space-y-3">
      {decisions.toReversed().map((d) => (
        <li key={`${d.version}-${d.at}`} className="rounded-md border border-line bg-sunk px-3 py-2.5">
          <p className="flex flex-wrap items-center gap-2"><Chip tone={TONE[d.decision]}>{DECISION[d.decision]}</Chip><strong className="font-semibold">{d.reviewer}</strong><span className="text-sm text-faint">{here(d.at)}</span></p>
          <p className="mt-1.5 break-words whitespace-pre-wrap">{d.reason}</p>
          <p className="mt-1 text-xs text-faint">Version {d.version}, plan <span className="font-mono">{d.plan_hash.slice(0, 12)}</span></p>
        </li>
      ))}
    </ol>
  );
}
