import { Gavel, Siren } from "lucide-react";
import { type ReactNode, useEffect } from "react";
import { Link } from "react-router";
import { IncidentRail } from "@/components/decide/incident-rail";
import { Lane } from "@/components/decide/lane";
import { Cite, EvidenceProvider } from "@/components/investigation/evidence-context";
import { SeverityChip, StatusChip } from "@/components/investigation/marks";
import { Button } from "@/components/ui/button";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { RiskChip, Steps, Tried, noPlan } from "@/components/warroom/action";
import { AfterPanel } from "@/components/warroom/after";
import { CauseLine } from "@/components/warroom/opening";
import { useIncident, useIncidents } from "@/hooks/queries";
import { useChosen } from "@/hooks/use-chosen";
import { courtOf, headline, speaker, truthOf } from "@/lib/incident";
import { amount, list, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

export default function Remediation() {
  const { data, isPending, isError, error, refetch } = useIncidents(), all = data ?? [], open = all.filter((i) => ["waiting", "approved", "not_fixed"].includes(i.status)), over = all.filter((i) => !open.includes(i)), { id, choose } = useChosen([...open, ...over], () => true);
  useEffect(() => { document.title = "Remediation | Secant"; }, []);
  if (isPending) return <Skeleton rows={9} />;
  if (isError && !data) return <Failed problem={error} retry={() => void refetch()} />;
  return (
    <article className="space-y-5">
      <PageHead shape="nut" title="Remediation Center" about="What Secant recommends, and what became of it. Secant prepares a repair and tries it on the copy. Only people carry one out." />
      {!id ? <section className="panel"><Empty title="Nothing to repair" action={<Button asChild><Link to="/">Go to the Command Center</Link></Button>}>A recommendation appears here as soon as an investigation settles on a cause.</Empty></section> : (
        <div className="grid items-start gap-5 xl:grid-cols-[19rem_minmax(0,1fr)]">
          <IncidentRail label="Recommendations" selected={id} onSelect={choose} groups={[{ title: "Open", none: "Nothing is open.", incidents: open }, { title: "Closed", none: "Nothing is closed yet.", incidents: over }]} />
          <Chosen key={id} id={id} />
        </div>
      )}
    </article>
  );
}

function Chosen({ id }: { id: string }) {
  const { data, isPending, error, refetch } = useIncident(id);
  if (isPending) return <section className="panel"><Skeleton rows={9} /></section>;
  if (!data) return <section className="panel"><Failed problem={error} retry={() => void refetch()} /></section>;
  return <EvidenceProvider incident={data}><Recommendation incident={data} /></EvidenceProvider>;
}

const Block = ({ title, children }: { title: string; children: ReactNode }) => <section className="border-t border-line px-4 py-3 first:border-0"><h3 className="mb-1.5 text-base">{title}</h3>{children}</section>;

function Recommendation({ incident }: { incident: Incident }) {
  const plan = incident.package.remediation_recommendation, court = courtOf(incident), { say, name } = speaker(incident), truth = truthOf(incident), at = encodeURIComponent(incident.id), cited = [...new Set([...incident.must_open, ...(court.claims ?? []).flatMap((c) => c.cited)])], reported = incident.picture.alert.observed;
  return (
    <div className="min-w-0 space-y-5">
      <header>
        <div className="flex flex-wrap items-center gap-2"><SeverityChip severity={incident.severity} /><StatusChip status={incident.status} /><span className="font-mono text-xs text-soft">{incident.id}</span><span className="ml-auto flex flex-wrap gap-2"><Button asChild><Link to={`/incidents/${at}`}><Siren />War Room</Link></Button>{incident.status === "waiting" && <Button variant="primary" asChild><Link to={`/approvals?incident=${at}`}><Gavel />Review and decide</Link></Button>}</span></div>
        <h2 className="mt-2 text-xl">{headline(incident)}</h2>
      </header>
      <Lane incident={incident} />
      {plan?.steps.length ? (
        <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
          <Panel title="Proposed repair" about="Prepared, not carried out. These are instructions for the engineer who does it.">
            <div className="space-y-4">
              {plan.only_if && <p className="rounded-md border border-amber/40 bg-amber/8 px-3 py-2 text-sm">{sentence(plan.only_if)}</p>}
              <Steps incident={incident} plan={plan} />
            </div>
          </Panel>
          <Panel flush title="Reasons and risks" aside={<RiskChip plan={plan} />}>
            <Block title="Root cause"><CauseLine incident={incident} />{cited.length > 0 && <p className="mt-2 flex flex-wrap items-center gap-1.5 text-sm text-soft">Evidence {cited.map((id) => <Cite key={id} id={id} />)}</p>}</Block>
            <Block title="Expected outcome">
              <dl className="num mb-2 grid grid-cols-3 gap-px overflow-hidden rounded-md border border-line bg-line text-sm">
                {([["Reported now", reported === null ? "nothing" : amount(reported), "text-red"], ["Repaired", plan.replay?.result === null || !plan.replay ? "not tried" : amount(plan.replay.result), "text-violet"], [truth.known ? "Ledger" : "Usual level", truth.value === null ? "not known" : amount(truth.value), "text-green"]] as const).map(([label, value, color]) => <div key={label} className="bg-panel px-2.5 py-2"><dt className="text-xs text-faint">{label}</dt><dd className={`font-semibold ${color}`}>{value}</dd></div>)}
              </dl>
              <Tried incident={incident} plan={plan} />
            </Block>
            <Block title="Risks"><ul className="list-disc space-y-1 pl-5 text-sm text-soft marker:text-faint">{[...new Set([...plan.risks, ...(plan.risk?.reasons ?? [])])].map((r) => <li key={r}>{say(r)}</li>)}</ul></Block>
            {plan.keeps.length > 0 && <Block title="Leave alone"><p className="text-sm text-soft">{sentence(list(plan.keeps.map(name)))}. {plan.keeps.length === 1 ? "It was" : "They were"} tested and found innocent.</p></Block>}
            <Block title="How to take it back"><p className="text-sm text-soft">{say(plan.rollback_plan)}</p></Block>
          </Panel>
          <Panel title="How to tell that it worked" about="Secant runs exactly these checks after the repair." className="lg:col-span-2">
            <ol className="grid gap-x-8 gap-y-2 md:grid-cols-2">{plan.validation_plan.map((c, i) => <li key={c} className="grid grid-cols-[1.5rem_1fr]"><span className="num text-faint">{i + 1}</span><span>{say(c)}</span></li>)}</ol>
          </Panel>
        </div>
      ) : <Panel title="No repair proposed"><p className="text-soft">{noPlan(incident)}</p></Panel>}
      <AfterPanel incident={incident} />
    </div>
  );
}
