import { Search } from "lucide-react";
import { useEffect } from "react";
import { useSearchParams } from "react-router";
import { IncidentTable } from "@/components/incident-table";
import { Choice, Input } from "@/components/ui/field";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { Button } from "@/components/ui/button";
import { useIncidents, useMeNow } from "@/hooks/queries";
import { SEVERITY, STATUS, count, finding, names } from "@/lib/words";
import { useConsole } from "@/stores/console";
import type { IncidentLine, Severity } from "@/types/api";

type Show = "all" | "waiting" | "open" | "done";
const IN: Record<Show, (i: IncidentLine) => boolean> = { all: () => true, waiting: (i) => i.status === "waiting", open: (i) => i.status === "approved" || i.status === "not_fixed", done: (i) => ["fixed", "rejected", "sent_back"].includes(i.status) };
const ORDER = Object.keys(SEVERITY) as Severity[];

export default function Incidents() {
  const me = useMeNow(), query = useIncidents(), [search, setSearch] = useSearchParams(), start = useConsole((s) => s.setStarting), all = query.data ?? [], show = (search.get("show") as Show | null) ?? "all", q = search.get("q") ?? "", severity = search.get("severity") ?? "", sort = search.get("sort") ?? "newest";
  useEffect(() => { document.title = "Incidents | Secant"; }, []);
  const set = (key: string, value: string) => setSearch((s) => { if (value) s.set(key, value); else s.delete(key); return s; }, { replace: true });
  const owner = search.get("owner") ?? "", ofOwner = (i: IncidentLine) => !owner || (owner === "me" ? i.owner === me.name : i.owner === null);
  const words = q.toLowerCase().split(/\s+/).filter(Boolean), found = all.filter(IN[show] ?? IN.all).filter((i) => !severity || i.severity === severity).filter(ofOwner).filter((i) => words.every((w) => `${i.number} ${i.owner ?? ""} ${i.id} ${i.headline} ${i.project} ${i.day} ${STATUS[i.status]} ${finding(i.verdict, i.band)}`.toLowerCase().includes(w)));
  const shown = sort === "severity" ? found.toSorted((a, b) => ORDER.indexOf(a.severity) - ORDER.indexOf(b.severity)) : sort === "sure" ? found.toSorted((a, b) => Number(names(b.verdict)) - Number(names(a.verdict)) || ["HIGH", "MEDIUM", "LOW"].indexOf(a.band) - ["HIGH", "MEDIUM", "LOW"].indexOf(b.band)) : found;
  if (query.isPending) return <Skeleton rows={8} />;
  if (query.isError) return <Failed problem={query.error} retry={() => void query.refetch()} />;
  return (
    <article className="space-y-5">
      <PageHead shape="crystal" title="Incidents" about="Everything Secant has found, the newest first." />
      {!all.length ? <Panel flush><Empty title="No incident yet" action={<Button variant="primary" size="md" onClick={() => start(true)}>Start an investigation</Button>}>Incidents appear here by themselves as soon as an investigation finds one.</Empty></Panel> : (
        <Panel flush>
          <div className="flex flex-wrap items-center gap-3 border-b border-line p-3">
            <Segmented label="Which incidents" value={show} onChange={(v) => set("show", v === "all" ? "" : v)} options={[{ value: "all", label: "All", count: all.length }, { value: "waiting", label: "Waiting", count: all.filter(IN.waiting).length }, { value: "open", label: "To repair", count: all.filter(IN.open).length }, { value: "done", label: "Closed", count: all.filter(IN.done).length }]} />
            <label className="relative min-w-52 flex-1"><span className="sr-only">Search incidents</span><Search className="absolute top-2.5 left-2.5 size-3.5 text-faint" aria-hidden /><Input value={q} onChange={(e) => set("q", e.target.value)} placeholder="Search by number, commit, table, day or words" className="pl-8" /></label>
            <Choice aria-label="Severity" value={severity} onChange={(e) => set("severity", e.target.value)} className="w-auto"><option value="">Any severity</option>{ORDER.map((s) => <option key={s} value={s}>{SEVERITY[s]}</option>)}</Choice>
            <Choice aria-label="Owner" value={owner} onChange={(e) => set("owner", e.target.value)} className="w-auto"><option value="">Anybody's</option><option value="me">Mine</option><option value="nobody">Nobody's yet</option></Choice>
            <Choice aria-label="Order" value={sort} onChange={(e) => set("sort", e.target.value === "newest" ? "" : e.target.value)} className="w-auto"><option value="newest">Newest first</option><option value="severity">Most severe first</option><option value="sure">Surest first</option></Choice>
          </div>
          {shown.length ? <IncidentTable incidents={shown} /> : <Empty title="No incident matches" action={<Button onClick={() => setSearch({}, { replace: true })}>Clear the filters</Button>}>Try fewer words or another filter.</Empty>}
          {shown.length > 0 && <p className="border-t border-line px-4 py-2 text-xs text-faint">{count(shown.length, "incident")}{shown.length < all.length && ` of ${all.length}`}</p>}
        </Panel>
      )}
    </article>
  );
}
