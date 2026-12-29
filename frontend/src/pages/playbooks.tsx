import { useQuery } from "@tanstack/react-query";
import { BookOpen, Search, Siren } from "lucide-react";
import { type FormEvent, useEffect } from "react";
import { Link, useSearchParams } from "react-router";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Input } from "@/components/ui/field";
import { PageHead } from "@/components/scene/page-head";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Working } from "@/components/ui/states";
import { count } from "@/lib/words";
import { api } from "@/services/api";

const IDEAS = ["schema change", "permission denied", "duplicate rows", "quota exceeded", "late data"];

export default function Playbooks() {
  const [search, setSearch] = useSearchParams(), q = search.get("q") ?? "", found = useQuery({ queryKey: ["knowledge", q], queryFn: () => api.search(q), enabled: q.length >= 2, staleTime: 60000 });
  useEffect(() => { document.title = "Playbooks | Secant"; }, []);
  const submit = (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); setSearch({ q: String(new FormData(e.currentTarget).get("q")).trim() }); };
  return (
    <article className="space-y-5">
      <PageHead shape="book" title="Playbooks and past incidents" about="What is known about each kind of failure, and what was decided before. Secant reads them for hints; they never count as proof." />
      <Panel>
        <form key={q} role="search" onSubmit={submit} className="flex flex-wrap items-center gap-2">
          <label className="relative min-w-60 flex-1"><span className="sr-only">Search the playbooks and every decided incident</span><Search className="absolute top-2.5 left-2.5 size-3.5 text-faint" aria-hidden /><Input name="q" type="search" minLength={2} maxLength={300} required defaultValue={q} placeholder="The words of an error, or the kind of failure" className="pl-8" /></label>
          <Button type="submit" variant="primary" size="md">Search</Button>
        </form>
        <p className="mt-2.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm text-soft">Try {IDEAS.map((i) => <Button key={i} variant="link" onClick={() => setSearch({ q: i })}>{i}</Button>)}</p>
      </Panel>
      {q.length >= 2 && (
        <Panel flush title={found.data ? count(found.data.length, "match", "matches") : "Search"}>
          {found.isPending ? <Working>Searching</Working> : found.isError ? <Failed problem={found.error} retry={() => void found.refetch()} /> : !found.data.length ? <Empty title="Nothing matches">Try the words of the error, or the kind of failure.</Empty> : (
            <ol className="divide-y divide-line">
              {found.data.map((f) => (
                <li key={`${f.kind}${f.link}`} className="grid grid-cols-[1.25rem_1fr] gap-x-3 px-4 py-3">
                  {f.kind === "incident" ? <Siren className="mt-0.5 size-4.5 text-amber" aria-hidden /> : <BookOpen className="mt-0.5 size-4.5 text-cyan" aria-hidden />}
                  <div className="min-w-0"><p className="flex flex-wrap items-center gap-2">{f.kind === "incident" ? <Link to={`/incidents/${encodeURIComponent(f.link)}`} className="font-medium underline-offset-3 hover:text-cyan hover:underline">{f.title}</Link> : <strong className="font-medium">{f.title}</strong>}<Chip>{f.kind === "incident" ? "Decided incident" : "Playbook"}</Chip>{f.kind === "playbook" && <span className="font-mono text-xs text-faint">{f.link}</span>}</p><p className="mt-1 max-w-[100ch] text-sm break-words text-soft">{f.excerpt}</p></div>
                </li>
              ))}
            </ol>
          )}
        </Panel>
      )}
    </article>
  );
}
