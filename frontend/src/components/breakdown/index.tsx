import { Chip } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Working } from "@/components/ui/states";
import { useBreakdown } from "@/hooks/queries";
import { inWords } from "@/lib/breakdown";
import { count, sentence } from "@/lib/words";
import { Problem } from "@/services/api";
import { FilesPanel, GapsPanel, MomentsPanel, ReadingsPanel } from "./panels";
import { PartsPanel } from "./parts";

// Everything one run took from its evidence. The same on the page of a run and on the page of an incident.
export function BreakdownView({ run, running }: { run: number; running?: boolean }) {
  const { data: found, error, isPending, refetch } = useBreakdown(run, running), none = error instanceof Problem && error.status === 404;
  if (isPending || (none && running)) return <Panel flush><Working>Sorting the evidence</Working></Panel>;
  if (none) return <Panel flush><Empty title="Nothing was kept for this run">It is written when a run reads its evidence. This run is from before that was added, or it ended before it got so far.</Empty></Panel>;
  if (error || !found) return <Failed problem={error ?? new Error("nothing was found")} retry={() => void refetch()} />;
  const understood = Object.entries(found.understood);
  return (
    <div className="space-y-5">
      <div className="space-y-2">
        <p className="text-lg">{inWords(found)}</p>
        <div className="flex flex-wrap gap-1.5">{found.source === "practice" && <Chip tone="violet">Practice incident, synthetic data</Chip>}{understood.map(([kind, n]) => <Chip key={kind}>{count(n, kind.replaceAll("_", " "), kind.endsWith("s") ? kind : undefined)}</Chip>)}</div>
      </div>
      {found.refused && <Panel title="Why no incident could be made"><p role="alert" className="max-w-[100ch] text-amber">{sentence(found.refused)}</p></Panel>}
      <PartsPanel found={found} />
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.3fr)_minmax(0,1fr)]">
        {found.moments.length > 0 && <MomentsPanel found={found} />}
        <div className="space-y-5"><FilesPanel found={found} /><GapsPanel found={found} /></div>
      </div>
      <ReadingsPanel found={found} />
    </div>
  );
}
