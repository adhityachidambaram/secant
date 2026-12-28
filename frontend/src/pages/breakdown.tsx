import { BreakdownView } from "@/components/breakdown";
import { IncidentHead } from "@/components/incident-head";
import { Failed, Skeleton } from "@/components/ui/states";
import { useIncidentPage } from "@/hooks/use-incident-page";

export default function BreakdownPage() {
  const { query, setVersion } = useIncidentPage("Decomposition");
  if (query.isPending) return <Skeleton rows={9} />;
  if (query.isError) return <Failed problem={query.error} retry={() => void query.refetch()} />;
  return (
    <article className="space-y-5">
      <IncidentHead incident={query.data} page="Decomposition" shape="pieces" about="What Secant took from the evidence before it judged anything: every file, every part, what happened when, and what stays open." onVersion={setVersion} />
      <BreakdownView run={query.data.run_id} />
    </article>
  );
}
