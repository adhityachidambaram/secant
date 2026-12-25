import { CheckCircle2, MinusCircle, Scale } from "lucide-react";
import { type ReactNode, useState } from "react";
import { Cite } from "@/components/investigation/evidence-context";
import { SuspectChip } from "@/components/investigation/marks";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { courtOf, doubts, isCalm, setAside, speaker } from "@/lib/incident";
import { BAND, chance, count, finding, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

const Part = ({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) => <section className="border-t border-line px-4 py-3 first:border-0"><h3 className="mb-2 flex items-center gap-2 text-base">{icon}{title}</h3>{children}</section>;

export function VerdictPanel({ incident, className }: { incident: Incident; className?: string }) {
  const court = courtOf(incident), { say } = speaker(incident), [all, setAll] = useState(false), against = doubts(incident), aside = setAside(incident), claims = court.claims ?? [], shown = all ? aside : aside.slice(0, 4);
  const root = court.root ? court.suspects?.[court.root] : undefined, passed = Object.values(root?.tests ?? {}).filter((t) => t === "SUPPORTS").length, p = court.calibrated_p;
  return (
    <Panel flush className={className} title="Causal verdict" about={`${finding(incident.verdict, incident.band)}, ${BAND[incident.band]}${typeof p === "number" ? `. Answers like this were right in ${chance(p)} of the test incidents` : ""}.`}>
      <Part icon={<CheckCircle2 className="size-4 text-green" aria-hidden />} title="What supports it">
        {claims.length ? (
          <ul className="space-y-2">
            {claims.map((c, i) => <li key={i} className="flex flex-wrap items-baseline gap-x-2 gap-y-1"><span className="max-w-[72ch]">{say(c.text)}</span><span className="flex gap-1">{c.cited.map((id) => <Cite key={id} id={id} />)}{c.status !== "VERIFIED" && <span className="text-xs text-amber">not verified</span>}</span></li>)}
          </ul>
        ) : <p className="text-soft">Nothing is claimed.</p>}
        {passed > 0 && <p className="mt-2 text-sm text-soft">It met {count(passed, "test")} that could have ruled it out.</p>}
      </Part>
      <Part icon={<Scale className="size-4 text-amber" aria-hidden />} title="What speaks against it, or limits it">
        {against.length ? <ul className="list-disc space-y-1 pl-5 text-soft marker:text-faint">{against.map((d) => <li key={d}>{sentence(d)}</li>)}</ul> : <p className="text-soft">Nothing that was looked at. {isCalm(incident) ? "" : "Every test on the named cause points the same way."}</p>}
      </Part>
      {aside.length > 0 && (
        <Part icon={<MinusCircle className="size-4 text-faint" aria-hidden />} title="Why it is not one of the others">
          <ul className="space-y-2">
            {shown.map((s) => <li key={s.id} className="grid gap-x-3 gap-y-0.5 sm:grid-cols-[8.5rem_1fr]"><span className="pt-0.5"><SuspectChip id={s.id} verdict={s.verdict} answer={{ root: court.root, causes: court.causes, answer: incident.verdict, band: incident.band }} /></span><span className="min-w-0"><span className="font-medium">{s.label}</span>{s.about && <span className="text-soft">, {s.about}</span>}<span className="block text-sm text-soft">{sentence(s.why?.replace(/^(Ruled out|Downstream|Not settled): /, ""))}</span></span></li>)}
          </ul>
          {aside.length > 4 && <Button variant="ghost" className="mt-2" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${aside.length - 4} more`}</Button>}
        </Part>
      )}
    </Panel>
  );
}
