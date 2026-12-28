import { Link } from "react-router";
import { EvidenceProvider } from "@/components/investigation/evidence-context";
import { TestMatrix } from "@/components/investigation/test-matrix";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton } from "@/components/ui/states";
import { ActionPanel } from "@/components/warroom/action";
import { AfterPanel, canCheck } from "@/components/warroom/after";
import { ChainPanel } from "@/components/warroom/chain";
import { DeskPanel } from "@/components/warroom/desk";
import { ExperimentPanel } from "@/components/warroom/experiment";
import { Opening } from "@/components/warroom/opening";
import { QuestionsPanel } from "@/components/warroom/questions";
import { RecordsPanel } from "@/components/warroom/records";
import { SampleAnswer } from "@/components/warroom/sample-answer";
import { SectionNav } from "@/components/warroom/section-nav";
import { SignalPanel } from "@/components/warroom/signal";
import { EventsPanel, ProcessPanel } from "@/components/warroom/timeline";
import { VerdictPanel } from "@/components/warroom/verdict";
import { useIncidentPage } from "@/hooks/use-incident-page";
import { courtOf, suspectsOf } from "@/lib/incident";
import { stagesOf } from "@/lib/stages";
import { count } from "@/lib/words";
import type { Incident } from "@/types/api";

export default function WarRoom() {
  const { query, setVersion } = useIncidentPage("War Room");
  if (query.isPending) return <Skeleton rows={9} />;
  if (query.isError) return <Failed problem={query.error} retry={() => void query.refetch()} />;
  return <EvidenceProvider incident={query.data}><Room key={`${query.data.id}@${query.data.shown_version}`} incident={query.data} onVersion={setVersion} /></EvidenceProvider>;
}

function Room({ incident, onVersion }: { incident: Incident; onVersion: (version: number) => void }) {
  const court = courtOf(incident), suspects = suspectsOf(incident), after = canCheck(incident) || incident.checks_after.length > 0, id = encodeURIComponent(incident.id), at = "scroll-mt-26";
  const sections = [
    { id: "experiment", label: "Experiment" }, { id: "verdict", label: "Verdict and action" }, ...(after ? [{ id: "after", label: "After the repair" }] : []), ...(suspects.length ? [{ id: "suspects", label: "Suspects" }] : []),
    { id: "timeline", label: "Timeline" }, { id: "questions", label: "Open questions" }, { id: "desk", label: "People and links" }, { id: "records", label: "Records" },
  ];
  return (
    <article className="space-y-5">
      <Opening incident={incident} stages={stagesOf(incident)} onVersion={onVersion} decideAt={`/approvals?incident=${id}`} />
      <SectionNav sections={sections} />
      <div id="experiment" className={`${at} grid gap-5 xl:grid-cols-[minmax(0,1.62fr)_minmax(0,1fr)]`}>
        <ExperimentPanel incident={incident} />
        <SignalPanel incident={incident} />
      </div>
      <SampleAnswer incident={incident} />
      <div id="verdict" className={`${at} grid items-start gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]`}>
        <VerdictPanel incident={incident} />
        <ActionPanel incident={incident} />
      </div>
      {after && <div id="after" className={at}><AfterPanel incident={incident} /></div>}
      <ChainPanel incident={incident} />
      {suspects.length > 0 && (
        <Panel id="suspects" flush className={at} title={`${count(suspects.length, "suspect")}, all through the same tests`} about="A suspect stays only as long as no test rules it out. Open a row to read each reason." aside={<Button asChild><Link to={`/incidents/${id}/evidence`}>Open the Evidence Explorer</Link></Button>}>
          <TestMatrix rows={suspects} answer={{ root: court.root, causes: court.causes, answer: incident.verdict, band: incident.band }} />
        </Panel>
      )}
      <div id="timeline" className={`${at} grid items-start gap-5 lg:grid-cols-2`}>
        <ProcessPanel incident={incident} />
        <EventsPanel incident={incident} />
      </div>
      <div id="questions" className={at}><QuestionsPanel incident={incident} /></div>
      <div id="desk" className={at}><DeskPanel incident={incident} /></div>
      <div id="records" className={at}><RecordsPanel incident={incident} /></div>
    </article>
  );
}
