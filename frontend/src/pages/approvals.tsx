import { ArrowRight, Siren } from "lucide-react";
import { useEffect } from "react";
import { Link } from "react-router";
import { DecisionForm } from "@/components/decide/decision-form";
import { IncidentRail } from "@/components/decide/incident-rail";
import { Signatures } from "@/components/decide/signatures";
import { EvidenceProvider } from "@/components/investigation/evidence-context";
import { SeverityChip, StatusChip } from "@/components/investigation/marks";
import { Button } from "@/components/ui/button";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { RiskChip, Steps, Tried, noPlan } from "@/components/warroom/action";
import { CauseLine } from "@/components/warroom/opening";
import { useIncident, useIncidents } from "@/hooks/queries";
import { useChosen } from "@/hooks/use-chosen";
import { courtOf, headline, isCalm, speaker } from "@/lib/incident";
import { BAND, chance, finding, sentence } from "@/lib/words";
import type { Incident, IncidentLine } from "@/types/api";

const WEIGHT = { CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3, INFO: 4 };

export default function Approvals() {
  const { data, isPending, isError, error, refetch } = useIncidents(), all = data ?? [], waiting = all.filter((i) => i.status === "waiting").toSorted((a, b) => WEIGHT[a.severity] - WEIGHT[b.severity]), decided = all.filter((i) => i.status !== "waiting").toSorted((a, b) => b.updated_at.localeCompare(a.updated_at)), { id, choose } = useChosen([...waiting, ...decided], (i) => i.status === "waiting");
  useEffect(() => { document.title = "Approval Console | Secant"; }, []);
  if (isPending) return <Skeleton rows={9} />;
  if (isError && !data) return <Failed problem={error} retry={() => void refetch()} />;
  return (
    <article className="space-y-5">
      <PageHead shape="seal" title="Approval Console" about="Secant stops here. An approver opens the evidence, decides, and signs with a reason. Approving records a decision; it doesn't start anything on the platform." />
      {!id ? <section className="panel"><Empty title="Nothing waits for a decision" action={<Button asChild><Link to="/">Go to the Command Center</Link></Button>}>Every incident Secant finds is put here, because it can't act on one by itself.</Empty></section> : (
        <div className="grid items-start gap-5 xl:grid-cols-[19rem_minmax(0,1fr)]">
          <IncidentRail label="Incidents to decide on" selected={id} onSelect={choose} groups={[{ title: "Waiting", none: "Nothing waits.", incidents: waiting }, { title: "Decided", none: "Nothing was decided yet.", incidents: decided }]} />
          <Chosen key={id} id={id} next={waiting.find((i) => i.id !== id)} onNext={choose} />
        </div>
      )}
    </article>
  );
}

function Chosen({ id, next, onNext }: { id: string; next: IncidentLine | undefined; onNext: (id: string) => void }) {
  const { data, isPending, error, refetch } = useIncident(id);
  if (isPending) return <section className="panel"><Skeleton rows={9} /></section>;
  if (!data) return <section className="panel"><Failed problem={error} retry={() => void refetch()} /></section>;
  return <EvidenceProvider incident={data}><Review key={`${data.id}@${data.version}`} incident={data} next={next} onNext={onNext} /></EvidenceProvider>;
}

function Review({ incident, next, onNext }: { incident: Incident; next: IncidentLine | undefined; onNext: (id: string) => void }) {
  const plan = incident.package.remediation_recommendation, court = courtOf(incident), { say } = speaker(incident), at = encodeURIComponent(incident.id), decided = incident.status !== "waiting", p = court.calibrated_p;
  return (
    <div className="min-w-0 space-y-5">
      <section className="panel p-4">
        <div className="flex flex-wrap items-center gap-2"><SeverityChip severity={incident.severity} /><StatusChip status={incident.status} /><span className="font-mono text-xs text-soft">{incident.id}</span><Button asChild className="ml-auto"><Link to={`/incidents/${at}`}><Siren />War Room</Link></Button></div>
        <h2 className="mt-2 text-xl">{headline(incident)}</h2>
        <div className="mt-1.5"><CauseLine incident={incident} /></div>
        <p className="mt-1 text-sm text-soft">{finding(incident.verdict, incident.band)}{!(isCalm(incident) && incident.band === "LOW") && `, ${BAND[incident.band]}`}{typeof p === "number" && `. Of the test incidents with an answer like this, ${chance(p)} had it right`}.</p>
      </section>
      <div className="grid items-start gap-5 2xl:grid-cols-2">
        <Panel title={plan?.steps.length ? "What you would approve" : "No repair to approve"} about={plan?.steps.length ? "The prepared plan, word for word." : undefined} aside={plan && <RiskChip plan={plan} />}>
          {plan?.steps.length ? (
            <div className="space-y-4">
              {plan.only_if && <p className="rounded-md border border-amber/40 bg-amber/8 px-3 py-2 text-sm">{sentence(plan.only_if)}</p>}
              <Steps incident={incident} plan={plan} patches={false} />
              <Tried incident={incident} plan={plan} />
              {plan.risks.length > 0 && <div className="border-t border-line pt-3"><h3 className="text-base">Risks and consequences</h3><ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-soft marker:text-faint">{plan.risks.map((r) => <li key={r}>{say(r)}</li>)}</ul></div>}
              <Button variant="link" asChild><Link to={`/remediation?incident=${at}`}>Read the full recommendation</Link></Button>
            </div>
          ) : <p className="text-soft">{noPlan(incident)}</p>}
        </Panel>
        <Panel title={decided ? "The decision" : "Review and decide"} about={decided ? undefined : "The evidence first, then your decision and the reason for it."}>
          {decided ? (
            <div className="space-y-4">
              <Signatures decisions={incident.decisions} />
              {["approved", "not_fixed", "fixed"].includes(incident.status) && <p className="text-soft">A person carries out the plan outside Secant, and Secant checks the new data afterwards. <Link to={`/remediation?incident=${at}`} className="text-cyan underline-offset-3 hover:underline">Follow the repair</Link></p>}
              {next && <Button size="md" onClick={() => onNext(next.id)}>Next one that waits<ArrowRight /></Button>}
            </div>
          ) : (
            <><DecisionForm incident={incident} />{incident.decisions.length > 0 && <div className="mt-5 border-t border-line pt-4"><h3 className="mb-2 text-base">Earlier decisions</h3><Signatures decisions={incident.decisions} /></div>}</>
          )}
        </Panel>
      </div>
    </div>
  );
}
