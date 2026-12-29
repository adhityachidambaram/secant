import { ArrowRight } from "lucide-react";
import { Link } from "react-router";
import { SignalChart } from "@/components/charts/signal-chart";
import { SeverityChip, StatusChip } from "@/components/investigation/marks";
import { Button } from "@/components/ui/button";
import { Failed, Skeleton } from "@/components/ui/states";
import { CauseLine } from "@/components/warroom/opening";
import { useIncident } from "@/hooks/queries";
import { headline, truthOf } from "@/lib/incident";
import { BAND, ago, finding } from "@/lib/words";

export function NewestIncident({ id, waiting }: { id: string; waiting: boolean }) {
  const { data, isPending, error } = useIncident(id);
  if (isPending) return <section className="panel"><Skeleton rows={8} /></section>;
  if (!data) return <section className="panel"><Failed problem={error} /></section>;
  const truth = truthOf(data), at = `/incidents/${encodeURIComponent(id)}`;
  return (
    <section className="panel flex flex-col gap-3 p-4" aria-labelledby="newest">
      <div className="flex flex-wrap items-center gap-2"><SeverityChip severity={data.severity} /><StatusChip status={data.status} /><span className="text-sm text-soft">{waiting ? "The newest one that waits" : "The newest incident"}, found {ago(data.opened_at)}</span></div>
      <div>
        <h2 id="newest" className="text-xl"><Link to={at} className="hover:text-cyan">{headline(data)}</Link></h2>
        <div className="mt-1.5"><CauseLine incident={data} /></div>
        <p className="mt-1 text-sm text-soft">{finding(data.verdict, data.band)}{data.band !== "LOW" && `, ${BAND[data.band]}`}</p>
      </div>
      <div className="flex-1"><SignalChart totals={data.picture.totals.map((t) => (t.day === data.picture.day && t.ledger === null ? { ...t, ledger: truth.value } : t))} word={truth.known ? "Ledger" : "Usual level"} within={truth.within} critical={data.severity === "CRITICAL"} height={168} /></div>
      <Button variant="primary" size="md" asChild className="self-start"><Link to={at}>Open the War Room<ArrowRight /></Link></Button>
    </section>
  );
}
