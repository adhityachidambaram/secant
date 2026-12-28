import { Shapes, Siren } from "lucide-react";
import { useEffect } from "react";
import { Link, useParams } from "react-router";
import { SignalChart } from "@/components/charts/signal-chart";
import { RunChip } from "@/components/investigation/marks";
import { StageRail } from "@/components/investigation/stage-rail";
import { TestMatrix } from "@/components/investigation/test-matrix";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton, Working } from "@/components/ui/states";
import { useDemoAnswer } from "@/hooks/queries";
import { useLiveCase, useRun } from "@/hooks/use-run";
import { cn } from "@/lib/cn";
import { liveStages } from "@/lib/stages";
import { type StepLine, lastWord, stepLines } from "@/lib/steps";
import { count, day, here, nameOf, sentence } from "@/lib/words";
import type { RunEvent } from "@/types/api";

const LINE: Record<StepLine["tone"], string> = { plain: "", strong: "font-semibold", wait: "font-semibold text-amber", copy: "text-violet" };

export default function LiveRun() {
  const id = Number(useParams().id), { run, events, lost } = useRun(id), { signal, suspects } = useLiveCase(events), data = run.data, over = data !== undefined && !["queued", "running"].includes(data.state), sample = useDemoAnswer(id, data?.kind === "check").data;
  useEffect(() => { document.title = `Run ${id} | Secant`; }, [id]);
  if (run.isPending) return <Skeleton rows={7} />;
  if (run.isError || !data) return <Failed problem={run.error ?? new Error("this run is not known")} retry={() => void run.refetch()} />;
  const verdict = events.findLast((e) => e.stage === "verdict")?.detail as RunEvent["detail"] | undefined, known = signal?.alert.kind !== null && signal?.totals.some((t) => t.ledger !== null), lines = stepLines(events);
  return (
    <article className="space-y-5">
      <header className="space-y-3">
        <div className="flex flex-wrap items-center gap-2"><RunChip state={data.state} /><span className="text-sm text-soft">Run {id} on {data.project}, started {here(data.created_at)}</span></div>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1 basis-100">
            <h1 className="text-2xl">{data.kind === "verify" ? "Checking the repair of" : over ? "Investigated" : "Investigating"} {data.day ? day(data.day) : "the newest day"}</h1>
            {over && data.message && <p className="mt-1.5 max-w-[90ch] text-lg">{lastWord(data)}</p>}
            {sample && !over && <p className="mt-1.5 max-w-[90ch] text-soft">Just broken in the sample company: {sample.title.toLowerCase()}. Secant was not told.</p>}
          </div>
          <div className="flex flex-wrap gap-2">
            {data.kind === "check" && (events.some((e) => e.stage === "sorted") || data.state === "failed") && <Button size="md" asChild><Link to={`/runs/${id}/breakdown`}><Shapes />What the evidence holds</Link></Button>}
            {data.incident_id && over && <Button variant="primary" size="md" asChild><Link to={`/incidents/${encodeURIComponent(data.incident_id)}`}><Siren />Open the War Room</Link></Button>}
          </div>
        </div>
        {lost && <p role="alert" className="text-amber">The connection was lost. Reload the page to go on watching.</p>}
      </header>
      {data.kind === "check" && <StageRail stages={liveStages(data, events)} className="panel px-4 py-3.5" />}
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]">
        <Panel title="Steps" about="As they happen, with the seconds since the start.">
          {!events.length && !over && <Working className="p-0">{data.state === "queued" ? "Waiting for a free worker" : "Starting"}</Working>}
          <ol aria-live="polite" className="space-y-2.5">
            {lines.map((l) => (
              <li key={l.id} className="grid grid-cols-[3.2rem_1fr] gap-x-2"><time className="num pt-0.5 text-right text-xs text-faint">{l.seconds.toFixed(1)} s</time><div className="min-w-0"><p className={cn("break-words", LINE[l.tone])}>{l.text}</p>{l.items.length > 0 && <ul className="mt-1 space-y-0.5 text-sm text-soft">{l.items.map((i) => <li key={i} className="break-words">{i}</li>)}</ul>}</div></li>
            ))}
          </ol>
        </Panel>
        {data.kind === "check" && (
          <div className="space-y-5">
            {signal && <Panel title={over && !data.incident_id ? "The signal" : "The abnormal signal"} about={`${signal.report}, day by day`}><SignalChart totals={signal.totals} word={known ? "Ledger" : "Usual level"} within={0.005} /></Panel>}
            {suspects.length > 0 && (
              <Panel flush title={`${count(suspects.length, "suspect")}`} about="The sheet fills in while the tests run.">
                <TestMatrix cites={false} shown={8} answer={verdict ? { root: verdict.root as string | null, causes: verdict.causes as string[], answer: verdict.verdict as never, band: verdict.band as never } : undefined}
                  rows={suspects.map((s) => ({ ...s, label: sentence(nameOf(s.id)), about: "", reasons: {}, p: null, evidence: null, why: null, explained_by: null })).sort((a, b) => Number(b.id === verdict?.root) - Number(a.id === verdict?.root))} />
              </Panel>
            )}
            {over && data.state === "quiet" && <Panel title="Nothing to investigate"><p className="text-soft">Every table and the report look the way they usually do, so no suspect was put to the test and nobody is asked for a decision.</p></Panel>}
          </div>
        )}
      </div>
    </article>
  );
}
