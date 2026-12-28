import { FileSearch, Search, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";
import { EvidenceBody } from "@/components/investigation/evidence-body";
import { EvidenceProvider } from "@/components/investigation/evidence-context";
import { OutcomeMark, SuspectChip } from "@/components/investigation/marks";
import { IncidentHead } from "@/components/incident-head";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Choice, Input } from "@/components/ui/field";
import { Segmented } from "@/components/ui/segmented";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { useEvidencePieces } from "@/hooks/use-evidence";
import { useIncidentPage } from "@/hooks/use-incident-page";
import { cn } from "@/lib/cn";
import { type EvidenceRow, SORTS, evidenceRows } from "@/lib/evidence";
import { courtOf, speaker, suspectsOf } from "@/lib/incident";
import { TESTS, count, here, moment, nameOf, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

export default function EvidencePage() {
  const { query, setVersion } = useIncidentPage("Evidence");
  if (query.isPending) return <Skeleton rows={9} />;
  if (query.isError) return <Failed problem={query.error} retry={() => void query.refetch()} />;
  return <EvidenceProvider incident={query.data}><Explorer key={`${query.data.id}@${query.data.shown_version}`} incident={query.data} onVersion={setVersion} /></EvidenceProvider>;
}

type From = "all" | "platform" | "secant" | "cited";

function Explorer({ incident, onVersion }: { incident: Incident; onVersion: (v: number) => void }) {
  const { pieces, tools, loading, failed } = useEvidencePieces(incident), [search, setSearch] = useSearchParams(), { changes } = incident.picture, rows = evidenceRows(incident, pieces, tools);
  const [q, setQ] = useState(""), [from, setFrom] = useState<From>("all"), [kind, setKind] = useState(""), [suspect, setSuspect] = useState(search.get("suspect") ?? ""), [sort, setSort] = useState("weight");
  const words = q.toLowerCase().split(/\s+/).filter(Boolean), found = rows.filter((r) => (from === "all" || (from === "cited" ? r.standing === "cited" : r.from === from)) && (!kind || r.kind === kind) && (!suspect || r.suspect === suspect) && words.every((w) => `${r.id} ${r.word} ${r.gist} ${r.suspect ?? ""} ${JSON.stringify(r.piece?.detail ?? "")}`.toLowerCase().includes(w))).toSorted((SORTS[sort] ?? SORTS.weight)?.[1]);
  const chosen = found.find((r) => r.id === search.get("piece")) ?? found[0], choose = (id: string) => setSearch((s) => { s.set("piece", id); return s; }, { replace: true });
  const kinds = [...new Map(rows.map((r) => [r.kind, r.word])).entries()], owners = [...new Set(rows.flatMap((r) => (r.suspect ? [r.suspect] : [])))];
  return (
    <article className="space-y-5">
      <IncidentHead incident={incident} page="Evidence Explorer" shape="sheets" about="Every record behind the answer, copied once and never changed. Each claim in the verdict has to cite one of them." onVersion={onVersion} />
      <div className="panel flex flex-wrap items-center gap-3 p-3">
        <label className="relative min-w-52 flex-1"><span className="sr-only">Search the evidence</span><Search className="absolute top-2.5 left-2.5 size-3.5 text-faint" aria-hidden /><Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search in every record" className="pl-8" /></label>
        <Segmented label="Where it comes from" value={from} onChange={setFrom} options={[{ value: "all", label: "All", count: rows.length }, { value: "cited", label: "Cited", count: rows.filter((r) => r.standing === "cited").length }, { value: "platform", label: "Copied" }, { value: "secant", label: "Worked out" }]} />
        <Choice aria-label="Kind of record" value={kind} onChange={(e) => setKind(e.target.value)} className="w-36"><option value="">Any kind</option>{kinds.map(([k, word]) => <option key={k} value={k}>{word}</option>)}</Choice>
        <Choice aria-label="Suspect" value={suspect} onChange={(e) => setSuspect(e.target.value)} className="w-44"><option value="">Any suspect</option>{owners.map((o) => <option key={o} value={o}>{sentence(nameOf(o, changes))}</option>)}</Choice>
        <Choice aria-label="Order" value={sort} onChange={(e) => setSort(e.target.value)} className="w-46">{Object.entries(SORTS).map(([key, [label]]) => <option key={key} value={key}>{label}</option>)}</Choice>
      </div>
      {failed > 0 && <p role="alert" className="text-sm text-amber">{count(failed, "record")} could not be read. Reload the page to try again.</p>}
      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <section className="panel min-w-0" aria-label="Records">
          {loading && !rows.length ? <Skeleton rows={8} /> : !found.length ? <Empty title="No record matches" action={<Button onClick={() => { setQ(""); setFrom("all"); setKind(""); setSuspect(""); }}>Clear the filters</Button>} /> : (
            <ul className="divide-y divide-line">
              {found.map((r) => (
                <li key={r.id}><button type="button" aria-pressed={r.id === chosen?.id} onClick={() => choose(r.id)} className={cn("grid w-full grid-cols-[4rem_1fr_auto] items-start gap-x-3 px-4 py-2.5 text-left hover:bg-raised/50", r.id === chosen?.id && "bg-raised")}>
                  <span className="pt-0.5 font-mono text-xs text-cyan">{r.id}</span>
                  <span className="min-w-0"><span className="line-clamp-2 break-words">{r.gist || "Reading the record"}</span><span className="mt-0.5 block truncate text-xs text-faint">{r.word}{r.suspect && `, about ${nameOf(r.suspect, changes)}`}</span></span>
                  <span className="flex flex-col items-end gap-1"><StandingChip row={r} /><time className="num text-xs whitespace-nowrap text-faint">{r.at ? (r.ours ? here(r.at) : moment(r.at)) : ""}</time></span>
                </button></li>
              ))}
            </ul>
          )}
          {found.length > 0 && <p className="border-t border-line px-4 py-2 text-xs text-faint">{count(found.length, "record")}{found.length < rows.length && ` of ${rows.length}`}</p>}
        </section>
        {chosen && <Detail key={chosen.id} row={chosen} incident={incident} />}
      </div>
    </article>
  );
}

const StandingChip = ({ row }: { row: EvidenceRow }) => (row.standing === "cited" ? <Chip tone="green"><ShieldCheck aria-hidden />Cited, verified</Chip> : row.claims.length ? <Chip tone="amber">Cited, not verified</Chip> : row.standing === "cause" ? <Chip tone="amber">About the cause</Chip> : <Chip>Kept</Chip>);

function Detail({ row, incident }: { row: EvidenceRow; incident: Incident }) {
  const court = courtOf(incident), { say } = speaker(incident), suspect = suspectsOf(incident).find((s) => s.id === row.suspect);
  return (
    <section aria-label={`Record ${row.id}`} className="panel min-w-0 xl:sticky xl:top-18 xl:max-h-[calc(100dvh-5.5rem)] xl:overflow-y-auto">
      <header className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3"><FileSearch className="size-4 text-cyan" aria-hidden /><h2 className="text-lg">{row.word}</h2><span className="font-mono text-xs text-soft">{row.id}</span><span className="ml-auto flex gap-1.5">{row.required && <Chip tone="amber">Open before approving</Chip>}<StandingChip row={row} /></span></header>
      <div className="space-y-4 p-4">
        {row.claims.length > 0 && <div className="rounded-md border border-green/35 bg-green/6 px-3 py-2"><p className="text-xs text-faint">The verdict cites this record for</p>{row.claims.map((c, i) => <p key={i}>{say(c.text)}</p>)}</div>}
        {suspect && (
          <div>
            <div className="flex flex-wrap items-center gap-2"><h3 className="text-base">{suspect.label}</h3><SuspectChip id={suspect.id} verdict={suspect.verdict} answer={{ root: court.root, causes: court.causes, answer: incident.verdict, band: incident.band }} /></div>
            {suspect.why && <p className="mt-1 text-soft">{suspect.why}</p>}
            <ul className="mt-2 space-y-1.5">{Object.entries(suspect.tests).map(([test, outcome]) => <li key={test} className="flex gap-2 text-sm"><OutcomeMark outcome={outcome} className="mt-0.5" /><span><span className="text-soft">{TESTS[test]?.[1] ?? test}</span> {sentence(suspect.reasons[test])}</span></li>)}</ul>
            {suspect.id.startsWith("change:") && <Button variant="link" asChild className="mt-2"><Link to={`/incidents/${encodeURIComponent(incident.id)}/replay?experiment=${encodeURIComponent(suspect.id)}`}>See it undone in the Replay Lab</Link></Button>}
          </div>
        )}
        <div className="border-t border-line pt-4">{row.piece ? <EvidenceBody piece={row.piece} incident={incident} /> : <Skeleton rows={5} className="p-0" />}</div>
      </div>
    </section>
  );
}
