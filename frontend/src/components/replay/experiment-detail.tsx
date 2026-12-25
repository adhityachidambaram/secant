import { Copy, Database, FlaskConical, Scale } from "lucide-react";
import type { ReactNode } from "react";
import { Diff } from "@/components/investigation/diff";
import { Cite } from "@/components/investigation/evidence-context";
import { OutcomeMark } from "@/components/investigation/marks";
import { cn } from "@/lib/cn";
import { type Experiment, courtOf, offText, speaker, truthOf } from "@/lib/incident";
import { believed, beliefIn, queriesOf, readingOf } from "@/lib/replay";
import { TESTS, amount, moment, sentence, signed } from "@/lib/words";
import type { Incident } from "@/types/api";
import { QueryCompare } from "./compare";

const Side = ({ icon, title, note, value, below, tone }: { icon: ReactNode; title: string; note: string; value: string; below: ReactNode; tone: string }) => (
  <div className="min-w-0 bg-panel px-4 py-3.5"><p className={cn("flex items-center gap-2 text-sm font-medium", tone)}>{icon}{title}</p><p className="text-xs text-faint">{note}</p><p className="num wide mt-2 text-2xl font-semibold">{value}</p><p className="text-sm text-soft">{below}</p></div>
);

// One undo, from the query it touched to what it proves. Left is production as it was copied, right is the copy with one thing taken out.
export function ExperimentDetail({ incident, one, reported }: { incident: Incident; one: Experiment; reported: Experiment }) {
  const court = courtOf(incident), truth = truthOf(incident), { name } = speaker(incident), change = incident.picture.changes.find((c) => c.id === one.key), pair = change ? queriesOf(incident, change.id) : null, reading = readingOf(incident, one), belief = beliefIn(incident, one, court.repair?.members ?? []), moved = one.total !== null && reported.total !== null ? one.total - reported.total : null;
  const legitimate = court.repair?.legitimate[one.key], record = one.cause ? court.evidence?.findLast((e) => e.kind === "replay") : undefined, sentenceOf = one.agrees ? `The number comes back. ${one.kind === "together" ? "Taken together, these are the cause." : "This is what broke it."}` : typeof legitimate === "number" && Math.abs(legitimate) > 0.005 && one.kind === "change" && !one.cause ? `This change moves the number by ${amount(Math.abs(legitimate))}, and the ledger has the same move. It is a real change of the business, so it stays.` : one.cause ? (one.estimate ? "An estimate: the rows were rebuilt from earlier days, so the number lands near the truth and not on it." : "Needed for the repair, but not enough on its own.") : "The number doesn't come back, so this isn't what broke it.";
  return (
    <div className="space-y-5">
      <div className="grid gap-px overflow-hidden rounded-md border border-line bg-line md:grid-cols-3">
        <Side icon={<Database className="size-4" aria-hidden />} title="Original" note="What production reported" tone="text-cyan" value={reported.total === null ? "no report" : amount(reported.total)} below={offText(reported, truth)} />
        <Side icon={<FlaskConical className="size-4" aria-hidden />} title="Counterfactual" note={`On the copy, ${one.label.replace(/^(Without|Rows of|Both|All)/, (w) => w.toLowerCase())}`} tone="text-violet" value={one.total === null ? "does not build" : amount(one.total)} below={moved === null ? "" : `${signed(Math.round(moved * 100) / 100)} against the original`} />
        <Side icon={<Scale className="size-4" aria-hidden />} title={truth.known ? "Independent ledger" : "Usual level"} note={truth.known ? "Kept by another system" : "No ledger here: from earlier days"} tone="text-green" value={truth.value === null ? "not known" : amount(truth.value)} below={<span className={cn(one.agrees && "font-medium text-green")}>{one.total === null ? "nothing to compare" : one.agrees ? (truth.known ? "The copy agrees with it" : "The copy is in its usual range") : `The copy is ${offText(one, truth)}`}</span>} />
      </div>
      <p className={cn("border-l-2 pl-3 text-lg", one.agrees ? "border-green font-medium" : "border-edge")}>{sentenceOf}{record && <Cite id={record.id} className="ml-2 align-middle" />}</p>
      {change && (
        <section>
          <h3 className="text-base">What was taken out</h3>
          <p className="mt-0.5 mb-2 text-soft"><q>{change.summary}</q>, {name(change.id)}, made {moment(change.at)} in {change.file ?? change.target}</p>
          {pair ? <QueryCompare pair={pair} /> : change.diff.length > 0 ? <Diff lines={change.diff} /> : <p className="text-sm text-soft">The platform keeps no text of this change.</p>}
        </section>
      )}
      {one.kind === "table" && <section><h3 className="text-base">What was repaired on the copy</h3><p className="mt-0.5 text-soft">{one.key}: {one.about}.{one.estimate > 0 && ` This is an estimate, within ${amount(one.estimate)}% when it was measured on healthy days.`}</p></section>}
      {one.kind === "together" && <section><h3 className="text-base">What was undone together</h3><p className="mt-0.5 text-soft">{sentence(one.about)}.</p></section>}
      {(reading.length > 0 || belief) && (
        <section>
          <h3 className="text-base">How Secant reads it</h3>
          <ul className="mt-1.5 space-y-2">
            {reading.map((r, i) => <li key={i} className="flex gap-2.5"><OutcomeMark outcome={r.outcome} className="mt-1" /><span><span className="text-soft">{TESTS[r.test]?.[1]}</span> {sentence(r.why)}</span></li>)}
            {belief && <li className="flex gap-2.5"><Copy className="mt-1 size-4 shrink-0 text-violet" aria-hidden /><span>Among all combinations weighed, this one holds {believed(belief.belief)} of the belief.</span></li>}
          </ul>
        </section>
      )}
    </div>
  );
}
