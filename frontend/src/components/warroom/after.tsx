import { HardHat, ScanSearch } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { Wrong, Working } from "@/components/ui/states";
import { refresh, useDemoAnswer, useMeNow } from "@/hooks/queries";
import { useVerify } from "@/hooks/use-verify";
import { RESULT, here, sentence } from "@/lib/words";
import { demo } from "@/services/demo";
import { useToasts } from "@/stores/toasts";
import type { CheckResult, Incident, PastCheck } from "@/types/api";

const AFTER: Record<PastCheck["status"], string> = { FIXED: "Fixed: every planned check passes.", NOT_FIXED: "Not fixed yet.", CANNOT_TELL: "Some checks could not be read from the new data, so this is not settled." };
const TONE = { PASS: "green", FAIL: "red", CANNOT_TELL: "amber" } as const;

export const canCheck = (incident: Incident): boolean => ["approved", "not_fixed", "fixed"].includes(incident.status);

// The part that happens after the signature: somebody carries out the plan elsewhere, then Secant looks again.
export function AfterPanel({ incident, className }: { incident: Incident; className?: string }) {
  const me = useMeNow(), { begin, steps, busy, wrong } = useVerify(incident), sample = useDemoAnswer(incident.run_id).data, show = useToasts((s) => s.show), [playing, setPlaying] = useState(false), [failed, setFailed] = useState<string | null>(null), past = incident.checks_after.toReversed();
  if (!canCheck(incident) && !past.length) return null;
  const may = me.may.includes("check"), play = async () => {
    setPlaying(true);
    setFailed(null);
    try { show({ tone: "neutral", text: (await demo.repair(incident.id)).done }); await refresh(incident); } catch (problem) { setFailed(sentence((problem as Error).message)); } finally { setPlaying(false); }
  };
  return (
    <Panel className={className} title="After the repair" about="A person carries out the plan outside Secant. Then Secant copies the day again and runs the planned checks.">
      <div className="space-y-4">
        {canCheck(incident) && (may ? (
          <div className="flex flex-wrap items-center gap-2">
            {sample && incident.status !== "fixed" && <Button size="md" disabled={playing || busy} onClick={() => void play()}><HardHat />{playing ? "Repairing the sample company" : "Play the engineer: repair the sample company"}</Button>}
            <Button size="md" variant="primary" disabled={busy || playing} onClick={() => void begin()}><ScanSearch />{busy ? "Checking the new data" : "Check the fix"}</Button>
          </div>
        ) : <p className="text-soft">An investigator or approver can check the fix once it is carried out.</p>)}
        <Wrong>{wrong ?? failed}</Wrong>
        {busy && steps.length === 0 && <Working className="p-0">Copying the day again</Working>}
        {steps.length > 0 && <Results rows={steps.filter((s) => s.detail.action).map((s) => ({ what: String(s.detail.action), result: s.detail.result as CheckResult | undefined, why: s.detail.why as string | undefined }))} />}
        {!steps.length && past.map((c, i) => (
          <details key={c.run_id} open={i === 0}><summary className="mb-2"><strong className="font-medium">{AFTER[c.status]}</strong> <span className="text-xs text-faint">{here(c.at)}</span></summary><Results rows={c.checks} /></details>
        ))}
      </div>
    </Panel>
  );
}

const Results = ({ rows }: { rows: { what: string; result?: CheckResult; why?: string }[] }) => (
  <ul aria-live="polite" className="divide-y divide-line rounded-md border border-line">
    {rows.map((r, i) => <li key={i} className="grid gap-x-4 gap-y-0.5 px-3 py-2 sm:grid-cols-[minmax(0,1fr)_auto_minmax(0,1.4fr)]"><span>{sentence(r.what)}</span><span>{r.result && <Chip tone={TONE[r.result]}>{RESULT[r.result]}</Chip>}</span><span className="text-sm text-soft">{sentence(r.why)}</span></li>)}
  </ul>
);
