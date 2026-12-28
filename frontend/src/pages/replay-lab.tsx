import { useSearchParams } from "react-router";
import { UndoRuler } from "@/components/charts/undo-ruler";
import { IncidentHead } from "@/components/incident-head";
import { EvidenceProvider } from "@/components/investigation/evidence-context";
import { Environment } from "@/components/replay/environment";
import { ExperimentDetail } from "@/components/replay/experiment-detail";
import { LessKnown } from "@/components/replay/less-known";
import { Worlds } from "@/components/replay/worlds";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton } from "@/components/ui/states";
import { ExperimentPanel } from "@/components/warroom/experiment";
import { useIncidentPage } from "@/hooks/use-incident-page";
import { conclusion, experimentsOf, truthOf } from "@/lib/incident";
import type { Incident } from "@/types/api";

export default function ReplayLab() {
  const { query, setVersion } = useIncidentPage("Replay Lab");
  if (query.isPending) return <Skeleton rows={9} />;
  if (query.isError) return <Failed problem={query.error} retry={() => void query.refetch()} />;
  return <EvidenceProvider incident={query.data}><Lab key={`${query.data.id}@${query.data.shown_version}`} incident={query.data} onVersion={setVersion} /></EvidenceProvider>;
}

function Lab({ incident, onVersion }: { incident: Incident; onVersion: (v: number) => void }) {
  const rows = experimentsOf(incident), truth = truthOf(incident), [search, setSearch] = useSearchParams(), reported = rows[0], chosen = rows.find((r) => r.key === search.get("experiment") && r.kind !== "reported") ?? rows.find((r) => r.agrees && r.kind !== "reported") ?? rows.find((r) => r.cause) ?? rows[1];
  return (
    <article className="space-y-5">
      <IncidentHead incident={incident} page="Replay Laboratory" shape="twins" about="The same report, rebuilt again and again on a copy, each time with one suspect taken out. If the number comes back, that suspect broke it." onVersion={onVersion} />
      <Environment incident={incident} />
      {!reported || !chosen ? <ExperimentPanel incident={incident} /> : (
        <>
          <Panel title="The experiments" about="Choose one to see the query before and after, and what it proves."><UndoRuler rows={rows} truth={truth} selected={chosen.key} onSelect={(key) => key !== "reported" && setSearch((s) => { s.set("experiment", key); return s; }, { replace: true })} /><p className="mt-3 border-t border-line pt-3 font-medium">{conclusion(incident, rows)}</p></Panel>
          <Panel title={chosen.label} about={chosen.about || undefined}><ExperimentDetail key={chosen.key} incident={incident} one={chosen} reported={reported} /></Panel>
          <Worlds incident={incident} />
        </>
      )}
      <LessKnown incident={incident} />
    </article>
  );
}
