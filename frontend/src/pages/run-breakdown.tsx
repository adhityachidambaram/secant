import { useEffect } from "react";
import { Link, useParams } from "react-router";
import { BreakdownView } from "@/components/breakdown";
import { RunChip } from "@/components/investigation/marks";
import { PageHead } from "@/components/scene/page-head";
import { Failed, Skeleton } from "@/components/ui/states";
import { useRun } from "@/hooks/use-run";

export default function RunBreakdown() {
  const id = Number(useParams().id), { run } = useRun(id);
  useEffect(() => { document.title = `Decomposition of run ${id} | Secant`; }, [id]);
  if (run.isPending) return <Skeleton rows={7} />;
  if (run.isError || !run.data) return <Failed problem={run.error ?? new Error("this run is not known")} retry={() => void run.refetch()} />;
  return (
    <article className="space-y-5">
      <PageHead shape="pieces" title="Decomposition" about="What Secant took from the evidence before it judged anything: every file, every part, what happened when, and what stays open."
        above={<p className="flex flex-wrap items-center gap-2 text-sm text-soft"><Link to={`/runs/${id}`} className="underline-offset-3 hover:text-cyan hover:underline">Run {id} on {run.data.project}</Link><RunChip state={run.data.state} /></p>} />
      <BreakdownView run={id} running={["queued", "running"].includes(run.data.state)} />
    </article>
  );
}
