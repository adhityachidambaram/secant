import { useEffect, useState } from "react";
import { BandsPanel, GroupsPanel, LedgerPanel, PartsPanel, TestsPanel } from "@/components/benchmarks/built";
import { ComparePanels, WatchPanels } from "@/components/benchmarks/more";
import { PublicPanels } from "@/components/benchmarks/public";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { Failed, Skeleton } from "@/components/ui/states";
import { useBenchmarks } from "@/hooks/queries";
import { count } from "@/lib/words";
import type { Benchmarks } from "@/types/api";

const NOTES = [
  "Synthetic incidents were built by the team that built Secant, from a seed that was not used while building it. They show how it does on new cases of these kinds.",
  "The external failures come as measurements only, without queries or a ledger. They test whether the faulty service is found among the others, not undo and replay. Source: RCAEval, Pham et al., WWW 2025, CC BY 4.0.",
  "\"Settled\" means an answer with medium or high confidence. Below that Secant calls it a lead and says what to check next.",
  "The share for each level of confidence is what the War Room quotes beside a verdict.",
];

export default function BenchmarkLab() {
  const { data, isPending, error, refetch } = useBenchmarks();
  useEffect(() => { document.title = "Benchmark Lab | Secant"; }, []);
  if (isPending) return <Skeleton rows={9} />;
  if (!data) return <Failed problem={error} retry={() => void refetch()} />;
  return <Lab data={data} />;
}

function Lab({ data }: { data: Benchmarks }) {
  const [part, setPart] = useState<"built" | "public" | "compare" | "watch">("built");
  return (
    <article className="space-y-5">
      <PageHead shape="steps" title="Benchmark Lab" about="How often Secant is right when the cause is known. Every number is read from the result files that come with this copy."
        aside={<Segmented label="What was measured" value={part} onChange={setPart} options={[{ value: "built", label: "Incidents we built" }, { value: "public", label: "Failures from others" }, { value: "compare", label: "Compare" }, { value: "watch", label: "Alarms and speed" }]} />} />
      <dl className="panel grid gap-px overflow-hidden bg-line sm:grid-cols-3 *:bg-panel *:px-4 *:py-2.5">
        <div><dt className="text-xs text-faint">Seed of the built incidents</dt><dd className="num font-medium">{data.seed}</dd></div>
        <div><dt className="text-xs text-faint">Engine that was measured</dt><dd className="font-mono text-sm">{data.engine}</dd></div>
        <div><dt className="text-xs text-faint">Test suite</dt><dd className="num font-medium">{count(data.tests_passed, "test")} passed, {data.tests_failed} failed <span className="text-sm font-normal text-soft">on {data.tests_at}</span></dd></div>
      </dl>
      {part === "built" ? (
        <>
          <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]"><LedgerPanel data={data} /><BandsPanel data={data} /></div>
          <div className="grid items-start gap-5 xl:grid-cols-2"><GroupsPanel data={data} /><TestsPanel data={data} /></div>
          <div className="grid items-start gap-5 xl:grid-cols-2"><PartsPanel title="Google Cloud failures, rebuilt" about="Five incidents of each kind, in the shapes of Google Cloud's own logs." rows={data.cloud} /><PartsPanel title="The same incidents in other formats" about="What changes when only the files look different." rows={data.formats} /></div>
        </>
      ) : part === "public" ? <PublicPanels data={data} /> : part === "compare" ? <ComparePanels /> : <WatchPanels />}
      <Panel title="How to read these numbers"><ul className="grid gap-x-8 gap-y-2 md:grid-cols-2">{NOTES.map((n) => <li key={n} className="border-l-2 border-edge pl-3 text-soft">{n}</li>)}</ul></Panel>
    </article>
  );
}
