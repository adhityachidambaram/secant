import { useInfiniteQuery } from "@tanstack/react-query";
import { ShieldAlert, ShieldCheck } from "lucide-react";
import { useEffect } from "react";
import { Facts } from "@/components/investigation/evidence-body";
import { Button } from "@/components/ui/button";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton } from "@/components/ui/states";
import { DECISION, here, sentence } from "@/lib/words";
import { api } from "@/services/api";
import type { DecisionKind } from "@/types/api";

const PAGE = 100;
const said = (action: string): string => DECISION[action.replace("decided: ", "") as DecisionKind] ?? sentence(action);

export default function Audit() {
  const { data, isPending, error, refetch, fetchNextPage, hasNextPage, isFetchingNextPage } = useInfiniteQuery({ queryKey: ["audit"], queryFn: ({ pageParam }) => api.audit(pageParam), initialPageParam: undefined as number | undefined, getNextPageParam: (last) => (last.lines.length < PAGE ? undefined : last.lines.at(-1)?.id) });
  useEffect(() => { document.title = "Audit log | Secant"; }, []);
  if (isPending) return <Skeleton rows={9} />;
  if (!data) return <Failed problem={error} retry={() => void refetch()} />;
  const broken = data.pages[0]?.first_broken_line ?? null, lines = data.pages.flatMap((p) => p.lines);
  return (
    <article className="space-y-5">
      <PageHead shape="blocks" title="Audit log" about="Who signed in, started a check, opened evidence for a review, or decided. Lines are only ever added." />
      <p role={broken === null ? "status" : "alert"} className={broken === null ? "panel flex items-center gap-2.5 px-4 py-3" : "flex items-center gap-2.5 rounded-lg border border-red/50 bg-red/8 px-4 py-3"}>{broken === null ? <><ShieldCheck className="size-4.5 text-green" aria-hidden />Every line is sealed with the one before it, and all seals fit.</> : <><ShieldAlert className="size-4.5 text-red" aria-hidden />Line {broken} was changed after it was written. Everything from there on can't be trusted.</>}</p>
      <Panel flush title="Lines" about="The newest first.">
        <div className="scroll-thin overflow-x-auto">
          <table className="w-full min-w-160 text-sm">
            <thead><tr className="border-b border-line text-left text-xs text-faint">{["Line", "When", "Who", "What", "Details"].map((t) => <th key={t} scope="col" className="px-3 py-2 font-medium first:pl-4 last:pr-4">{t}</th>)}</tr></thead>
            <tbody>
              {lines.map((l) => (
                <tr key={l.id} className="border-b border-line align-top last:border-0">
                  <td className="num py-2 pr-3 pl-4 text-faint">{l.id}</td><td className="num px-3 py-2 whitespace-nowrap text-soft">{here(l.at)}</td><th scope="row" className="px-3 py-2 text-left font-medium">{l.actor}</th>
                  <td className="px-3 py-2">{said(l.action)}{l.object !== l.actor && <span className="block font-mono text-xs break-all text-faint">{l.object}</span>}</td>
                  <td className="py-2 pr-4 pl-3">{Object.keys(l.detail).length > 0 && <Facts value={l.detail} />}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {hasNextPage && <div className="border-t border-line p-3"><Button variant="ghost" disabled={isFetchingNextPage} onClick={() => void fetchNextPage()}>{isFetchingNextPage ? "Reading older lines" : "Show older lines"}</Button></div>}
      </Panel>
    </article>
  );
}
