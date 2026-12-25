import { SignalChart } from "@/components/charts/signal-chart";
import { Panel } from "@/components/ui/panel";
import { speaker, truthOf } from "@/lib/incident";
import { count, plain, readable } from "@/lib/words";
import type { Incident } from "@/types/api";

export function SignalPanel({ incident, className }: { incident: Incident; className?: string }) {
  const { picture } = incident, { say } = speaker(incident), truth = truthOf(incident), totals = picture.totals.map((t) => (t.day === picture.day && t.ledger === null && truth.value !== null ? { ...t, ledger: truth.value } : t)), rest = picture.findings.length - 4;
  return (
    <Panel className={className} title="The abnormal signal" about={truth.known ? "The report should follow the independent ledger, night after night." : "There is no ledger here, so the report is held against its usual level."}>
      <SignalChart totals={totals} word={truth.known ? "Ledger" : "Usual level"} within={truth.within} critical={incident.severity === "CRITICAL"} />
      {picture.findings.length > 0 && (
        <div className="mt-4 border-t border-line pt-3">
          <h3 className="text-base">{count(picture.findings.length, "thing")} out of the ordinary that night</h3>
          <ul className="mt-1.5 space-y-1 text-sm text-soft">
            {picture.findings.slice(0, 4).map((f, i) => <li key={i} className="flex gap-2"><span aria-hidden className="mt-2 size-1 shrink-0 rounded-full bg-amber" /><span className="min-w-0 break-words">{f.why.includes(f.where) ? say(f.why) : <><span className="font-medium text-ink">{f.where}</span>: {readable(plain(f.why))}</>}</span></li>)}
            {rest > 0 && <li className="pl-3 text-faint">and {rest} more, marked in the Causal Graph</li>}
          </ul>
        </div>
      )}
    </Panel>
  );
}
