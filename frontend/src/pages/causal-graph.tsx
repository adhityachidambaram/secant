import { useMemo, useState } from "react";
import { useSearchParams } from "react-router";
import { CausalMap } from "@/components/graph/causal-map";
import { Inspector } from "@/components/graph/inspector";
import { GraphLegend } from "@/components/graph/nodes";
import { IncidentHead } from "@/components/incident-head";
import { EvidenceProvider } from "@/components/investigation/evidence-context";
import { Button } from "@/components/ui/button";
import { Segmented } from "@/components/ui/segmented";
import { Failed, Skeleton } from "@/components/ui/states";
import { useEvidencePieces } from "@/hooks/use-evidence";
import { useIncidentPage } from "@/hooks/use-incident-page";
import { graphOf, type Shared } from "@/lib/graph";
import { causesOf } from "@/lib/incident";
import { count } from "@/lib/words";
import type { Incident } from "@/types/api";

export default function CausalGraphPage() {
  const { query, setVersion } = useIncidentPage("Causal Graph");
  if (query.isPending) return <Skeleton rows={9} />;
  if (query.isError) return <Failed problem={query.error} retry={() => void query.refetch()} />;
  return <EvidenceProvider incident={query.data}><Graph key={`${query.data.id}@${query.data.shown_version}`} incident={query.data} onVersion={setVersion} /></EvidenceProvider>;
}

type Changes = "tested" | "all" | "none";
const CENSUS = ["census"];

function Graph({ incident, onVersion }: { incident: Incident; onVersion: (v: number) => void }) {
  const [changes, setChanges] = useState<Changes>("tested"), [all, setAll] = useState(false), [search, setSearch] = useSearchParams(), { pieces } = useEvidencePieces(incident, CENSUS), seen = pieces.size;
  const shared = useMemo<Shared[]>(() => [...pieces.values()].flatMap((p) => { const d = p.detail as { shared?: string; jobs?: string[] } | null; return d?.shared && d.jobs ? [{ id: d.shared, jobs: d.jobs }] : []; }), [seen]);
  const graph = useMemo(() => graphOf(incident, { all, changes, shared }), [incident, all, changes, shared]), cause = causesOf(incident)[0], first = graph.nodes.find((n) => n.id === cause) ?? graph.nodes.find((n) => n.mark === "root") ?? graph.nodes.find((n) => n.kind === "report");
  const asked = search.get("node"), selected = asked === "none" ? null : graph.nodes.some((n) => n.id === asked) ? asked : (first?.id ?? null), node = graph.nodes.find((n) => n.id === selected), select = (id: string | null) => setSearch((s) => { s.set("node", id ?? "none"); return s; }, { replace: true }), much = incident.picture.nodes.length > 24;
  return (
    <article className="space-y-4">
      <IncidentHead incident={incident} page="Causal Graph" shape="links" about="The pipeline as the platform declares it, with the suspects tied to the steps they touch. Choose a box to see its evidence." onVersion={onVersion}
        aside={<div className="flex flex-wrap items-center gap-2"><Segmented label="Which suspects to draw" value={changes} onChange={setChanges} options={[{ value: "tested", label: "Suspects that matter" }, { value: "all", label: "All suspects" }, { value: "none", label: "Pipeline only" }]} />{much && <Button onClick={() => setAll(!all)}>{all ? "Only the way to the report" : "Whole pipeline"}</Button>}</div>} />
      <div className="grid items-start gap-4 min-[1700px]:grid-cols-[minmax(0,1fr)_25rem]">
        <section className="panel relative overflow-hidden" aria-label="Causal graph">
          <CausalMap graph={graph} selected={selected} onSelect={select}><GraphLegend />{graph.hidden > 0 && <p className="mt-1.5 text-xs text-faint">{count(graph.hidden, "more box", "more boxes")} left out: suspects that no replay or shared failure touched, or steps off the way to the report.</p>}</CausalMap>
        </section>
        <section aria-label="Chosen box" className="panel min-w-0 p-4 min-[1700px]:max-h-[calc(100dvh-13rem)] min-[1700px]:overflow-y-auto">
          {node ? <Inspector incident={incident} graph={graph} node={node} onSelect={select} /> : <p className="text-soft">Choose a box to see what was measured there, which tests touched it and which records back it.</p>}
        </section>
      </div>
    </article>
  );
}
