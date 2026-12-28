import { FlaskConical, RotateCcw } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton, Wrong } from "@/components/ui/states";
import { client, useMeNow, useWithout } from "@/hooks/queries";
import { courtOf, speaker } from "@/lib/incident";
import { LESS, lessSaid } from "@/lib/replay";
import { BAND, ago, sentence } from "@/lib/words";
import { api } from "@/services/api";
import type { Incident } from "@/types/api";

// The same question on copies of the evidence, each time with one source missing: what does this answer stand on?
export function LessKnown({ incident }: { incident: Incident }) {
  const version = incident.shown_version, me = useMeNow(), { data, isPending, error, refetch } = useWithout(incident.id, version), [wrong, setWrong] = useState<string | null>(null), { name } = speaker(incident);
  const ask = () => { setWrong(null); api.askWithout(incident.id, version).then((begun) => client.setQueryData(["without", incident.id, version], begun), (problem: Error) => setWrong(sentence(problem.message))); };
  if (!courtOf(incident).verdict) return null;
  const may = me.may.includes("check"), running = data?.state === "running", rows = data?.rows ?? [];
  return (
    <Panel title="If less had been known" about="The same engine, asked again on copies of this evidence, each time with one source left out. The incident and its approval stay as they are."
      aside={may && !running && data && <Button onClick={ask}>{data.state === "none" ? <FlaskConical /> : <RotateCcw />}{data.state === "none" ? "Leave sources out" : "Ask again"}</Button>}>
      {isPending ? <Skeleton rows={3} className="p-0" /> : !data ? <Failed problem={error} retry={() => void refetch()} className="p-0" /> : (
        <div className="space-y-3" aria-live="polite">
          {data.state === "none" && <p className="text-soft">Nobody has asked yet. {may ? "It takes about two seconds for each source." : "An investigator can start it."}</p>}
          {running && <p className="flex items-center gap-3"><progress value={rows.length} max={data.planned} className="h-1.5 w-40 accent-[var(--cyan)]" aria-label="Sources left out so far" /><span className="num text-sm text-soft">{rows.length} of {data.planned}</span></p>}
          {data.state === "failed" && <Wrong>It stopped before the end; the log has the details. What came back until then is below.</Wrong>}
          {data.state === "done" && <p className="font-medium">{lessSaid(data)}</p>}
          {rows.length > 0 && (
            <div className="scroll-thin overflow-x-auto"><table className="w-full min-w-130 text-base">
              <thead><tr className="border-b border-line text-left text-xs text-faint"><th scope="col" className="py-2 pr-3 font-medium">Left out</th><th scope="col" className="px-3 py-2 font-medium">Then</th><th scope="col" className="py-2 pl-3 font-medium">It names</th></tr></thead>
              <tbody>{rows.map((r) => { const [words, tone] = LESS[r.outcome]; return (
                <tr key={r.key} className="border-b border-line align-top last:border-0"><th scope="row" className="py-2 pr-3 text-left font-normal">{r.what}</th><td className="px-3 py-2"><Chip tone={tone}>{words}</Chip></td><td className="py-2 pl-3">{r.root && r.outcome !== "none" ? sentence(name(r.root)) : "Nothing"}<span className="block text-xs text-faint">{sentence(BAND[r.band])}</span></td></tr>
              ); })}</tbody>
            </table></div>
          )}
          {data.state === "done" && data.at && <p className="text-xs text-faint">Asked {ago(data.at)}. With everything there, getting less sure without a source is right: it shows that the source counted.</p>}
        </div>
      )}
      <Wrong>{wrong}</Wrong>
    </Panel>
  );
}
