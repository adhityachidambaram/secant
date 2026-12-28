import { keepPreviousData, useInfiniteQuery } from "@tanstack/react-query";
import { Search, ShieldAlert, ShieldCheck } from "lucide-react";
import { type FormEvent, useEffect } from "react";
import { useSearchParams } from "react-router";
import { Facts } from "@/components/investigation/evidence-body";
import { PageHead } from "@/components/scene/page-head";
import { Button } from "@/components/ui/button";
import { Choice, Field, Input } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { ASKED, askedOf, said } from "@/lib/audit";
import { cn } from "@/lib/cn";
import { count, here } from "@/lib/words";
import { api } from "@/services/api";

const PAGE = 100;

export default function Audit() {
  const [search, setSearch] = useSearchParams(), asked = askedOf(search), narrowed = Object.values(asked).some(Boolean);
  const { data, isPending, error, refetch, fetchNextPage, hasNextPage, isFetchingNextPage, isPlaceholderData } = useInfiniteQuery({ queryKey: ["audit", asked], queryFn: ({ pageParam }) => api.audit(asked, pageParam), initialPageParam: undefined as number | undefined, getNextPageParam: (last) => (last.lines.length < PAGE ? undefined : last.lines.at(-1)?.id), placeholderData: keepPreviousData });
  const set = (key: (typeof ASKED)[number], value: string) => setSearch((s) => { if (value) s.set(key, value); else s.delete(key); return s; }, { replace: true }), clear = () => setSearch({}, { replace: true });
  const find = (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); set("words", String(new FormData(e.currentTarget).get("words") ?? "").trim()); };
  useEffect(() => { document.title = "Audit log | Secant"; }, []);
  if (isPending) return <Skeleton rows={9} />;
  const first = data?.pages[0];
  if (!data || !first) return <Failed problem={error} retry={() => void refetch()} />;
  const broken = first.first_broken_line, lines = data.pages.flatMap((p) => p.lines);
  return (
    <article className="space-y-5">
      <PageHead shape="blocks" title="Audit log" about="Who signed in, started a check, opened evidence for a review, or decided. Lines are only ever added." />
      <p role={broken === null ? "status" : "alert"} className={broken === null ? "panel flex items-center gap-2.5 px-4 py-3" : "flex items-center gap-2.5 rounded-lg border border-red/50 bg-red/8 px-4 py-3"}>{broken === null ? <><ShieldCheck className="size-4.5 text-green" aria-hidden />Every line is sealed with the one before it, and all seals fit.</> : <><ShieldAlert className="size-4.5 text-red" aria-hidden />Line {broken} was changed after it was written. Everything from there on can't be trusted.</>}</p>
      <Panel flush title="Lines" about="The newest first.">
        <form role="search" aria-label="Search the audit log" onSubmit={find} className="grid items-end gap-3 border-b border-line px-4 py-3 sm:grid-cols-2 xl:grid-cols-[minmax(0,2fr)_repeat(2,minmax(0,1fr))_auto_auto_auto]">
          <Field label="Words"><Input key={asked.words ?? ""} name="words" type="search" maxLength={100} defaultValue={asked.words} placeholder="An incident, a name, a reason" /></Field>
          <Field label="Who"><Choice value={asked.who ?? ""} onChange={(e) => set("who", e.target.value)}><option value="">Everybody</option>{first.people.map((p) => <option key={p}>{p}</option>)}</Choice></Field>
          <Field label="What"><Choice value={asked.action ?? ""} onChange={(e) => set("what", e.target.value)}><option value="">Everything</option>{first.actions.map((a) => <option key={a} value={a}>{said(a)}</option>)}</Choice></Field>
          <Field label="From"><Input type="date" value={asked.since ? (search.get("from") ?? "") : ""} max={search.get("to") ?? undefined} onChange={(e) => set("from", e.target.value)} /></Field>
          <Field label="To"><Input type="date" value={asked.until ? (search.get("to") ?? "") : ""} min={search.get("from") ?? undefined} onChange={(e) => set("to", e.target.value)} /></Field>
          <span className="flex gap-2"><Button type="submit" size="md"><Search />Search</Button><Button variant="ghost" size="md" disabled={!narrowed} onClick={clear}>Clear</Button></span>
        </form>
        {error && <Failed problem={error} retry={() => void refetch()} className="border-b border-line" />}
        <p role="status" className="px-4 pt-2.5 text-xs text-faint">{narrowed ? `${count(first.found, "line")} found.` : `${count(first.found, "line")} in the log.`}</p>
        {lines.length === 0 ? <Empty title="No line fits" action={<Button onClick={clear}>Show the whole log</Button>}>Every word has to be in the same line. Try fewer words or a longer time.</Empty> : (
          <div className={cn("scroll-thin overflow-x-auto", isPlaceholderData && "opacity-60")} aria-busy={isPlaceholderData}>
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
        )}
        {hasNextPage && <div className="border-t border-line p-3"><Button variant="ghost" disabled={isFetchingNextPage} onClick={() => void fetchNextPage()}>{isFetchingNextPage ? "Reading older lines" : "Show older lines"}</Button></div>}
      </Panel>
    </article>
  );
}
