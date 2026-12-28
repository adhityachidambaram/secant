import { useEffect } from "react";
import { Link } from "react-router";
import { Activity } from "@/components/command/activity";
import { Method } from "@/components/command/method";
import { NewestIncident } from "@/components/command/newest";
import { Outcomes } from "@/components/command/outcomes";
import { PlatformStatus } from "@/components/command/platform";
import { StatusStrip } from "@/components/command/status-strip";
import { StartHere, TryIt } from "@/components/command/try-it";
import { IncidentTable } from "@/components/incident-table";
import { Universe } from "@/components/scene/universe";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { useAssets, useDemo, useHealth, useIncidents, useMeNow, useProjects, useRuns } from "@/hooks/queries";
import { islands } from "@/lib/universe";
import { count } from "@/lib/words";

export default function CommandCenter() {
  const incidents = useIncidents(), runs = useRuns(), projects = useProjects(), assets = useAssets(), health = useHealth(), { data: demo } = useDemo(), me = useMeNow();
  const all = incidents.data ?? [], waiting = all.filter((i) => i.status === "waiting"), resolved = all.filter((i) => ["fixed", "approved", "not_fixed", "rejected", "sent_back"].includes(i.status)).toSorted((a, b) => b.updated_at.localeCompare(a.updated_at)), newest = waiting[0] ?? all[0];
  useEffect(() => { document.title = `${waiting.length ? `${waiting.length} waiting, ` : ""}Command Center | Secant`; }, [waiting.length]);
  if (incidents.isPending) return <Skeleton rows={9} />;
  if (incidents.isError && !incidents.data) return <Failed problem={incidents.error} retry={() => void incidents.refetch()} />;
  const around = islands(projects.data ?? [], runs.data ?? [], all, assets.data ?? []), works = (runs.data ?? []).some((r) => r.state === "running" || r.state === "queued"), may = me.may.includes("check");
  return (
    <article className="space-y-5">
      <section className="panel overflow-hidden" aria-labelledby="top">
        <header className="px-5 pt-4"><h1 id="top" className="text-2xl">Command Center</h1><p className="mt-0.5 text-soft">Root cause by experiment, not by suspicion.</p></header>
        <Universe islands={around} works={works} className="h-44 md:-mt-3 md:h-96" />
        <StatusStrip incidents={all} runs={runs.data ?? []} signals={(assets.data ?? []).reduce((n, a) => n + a.open_signals, 0)} />
      </section>
      <Method />
      {incidents.isError && <p role="alert" className="text-amber">Secant can't be reached, so this page may be out of date.</p>}
      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
        {newest ? <NewestIncident key={newest.id} id={newest.id} waiting={newest.status === "waiting"} /> : <section className="panel grid place-items-center"><Empty title="Nothing has gone wrong yet">{demo ? "Break something in the sample company. The investigation starts by itself, and its result appears here." : "Incidents appear here as soon as an investigation finds one."}</Empty></section>}
        {may && (demo ? <TryIt about={demo} /> : <StartHere />)}
      </div>
      <Panel flush title={waiting.length ? `${count(waiting.length, "incident waits", "incidents wait")} for a decision` : "Nothing waits for a decision"} aside={all.length > 0 && <Button asChild><Link to="/incidents">All incidents</Link></Button>}>
        {waiting.length ? <IncidentTable incidents={waiting.slice(0, 5)} decide={me.may.includes("decide")} /> : <p className="p-4 text-soft">Every incident found so far has been decided.</p>}
      </Panel>
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1.35fr)_minmax(0,1fr)]">
        <Activity runs={runs.data ?? []} incidents={all} />
        <div className="space-y-5"><Outcomes incidents={all} runs={runs.data ?? []} /><PlatformStatus health={health.data} lost={health.isError} projects={projects.data ?? []} /></div>
      </div>
      {resolved.length > 0 && <Panel flush title="Recently decided" about="Approved, sent back, or repaired and checked."><IncidentTable incidents={resolved.slice(0, 5)} /></Panel>}
    </article>
  );
}
