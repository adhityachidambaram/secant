import { Plus, Settings2 } from "lucide-react";
import { type FormEvent, useEffect, useState } from "react";
import { Link } from "react-router";
import { PageHead } from "@/components/scene/page-head";
import { AddServer, ServerSettings } from "@/components/signals/servers";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { refresh, useAssets, useMeNow, useProjects } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { DOT, STATE } from "@/lib/signals";
import { RUN, ago, list, sentence } from "@/lib/words";
import { api } from "@/services/api";
import { useConsole } from "@/stores/console";

// Everything Secant reads from, in one place: servers that send readings, and data projects it looks at by itself.
export default function Connections() {
  const me = useMeNow(), manage = me.may.includes("manage"), assets = useAssets(), projects = useProjects(), start = useConsole((s) => s.setStarting), [adding, setAdding] = useState(false), [settings, setSettings] = useState<number | null>(null), servers = assets.data ?? [], one = servers.find((a) => a.id === settings);
  useEffect(() => { document.title = "Connections | Secant"; }, []);
  if (assets.isPending || projects.isPending) return <Skeleton rows={9} />;
  if (assets.isError && !assets.data) return <Failed problem={assets.error} retry={() => void assets.refetch()} />;
  return (
    <article className="space-y-5">
      <PageHead shape="links" title="Connections" about="What Secant reads from. It never writes to any of it, and it never signs in to a server: a small program there sends the readings." />
      <Panel flush title="Servers" about="Each one sends readings through a collector with a key of its own." aside={manage && <Button variant="primary" onClick={() => setAdding(true)}><Plus />Add a server</Button>}>
        {!servers.length ? <Empty title="No server is watched yet">{manage ? "Add one, start the small collector on it, and its readings arrive within a minute." : "An admin can add one."}</Empty> : (
          <div className="scroll-thin overflow-x-auto"><table className="w-full min-w-160 text-base">
            <thead><tr className="border-b border-line text-left text-xs text-faint">{["Server", "State", "Last reading", "Needs", ""].map((t) => <th key={t} scope="col" className="px-3 py-2 font-medium first:pl-4 last:pr-4">{t || <span className="sr-only">Settings</span>}</th>)}</tr></thead>
            <tbody>{servers.map((a) => (
              <tr key={a.id} className="border-b border-line last:border-0">
                <th scope="row" className="py-2 pr-3 pl-4 text-left font-normal"><Link to={`/signals?server=${a.id}`} className="font-mono text-sm underline-offset-3 hover:text-cyan hover:underline">{a.name}</Link><span className="block text-xs text-faint">{[sentence(a.kind), a.note].filter(Boolean).join(". ")}</span></th>
                <td className="px-3 py-2 text-sm"><span className="flex items-center gap-2"><span aria-hidden className={cn("size-2 rounded-full", DOT[a.state])} />{STATE[a.state]}</span></td>
                <td className="px-3 py-2 text-sm text-soft">{a.last_at ? ago(a.last_at) : "None yet"}</td>
                <td className="px-3 py-2 text-sm">{list(a.uses.flatMap((u) => servers.find((s) => s.id === u)?.name ?? [])) || <span className="text-faint">Nothing entered</span>}</td>
                <td className="py-2 pr-4 pl-3 text-right">{manage && <Button variant="ghost" size="icon" aria-label={`Settings of ${a.name}`} onClick={() => setSettings(a.id)}><Settings2 /></Button>}</td>
              </tr>
            ))}</tbody>
          </table></div>
        )}
      </Panel>
      <Projects manage={manage} onInvestigate={() => start(true)} />
      {manage && <AddServer open={adding} onClose={() => setAdding(false)} onAdded={() => undefined} />}
      {one && <ServerSettings key={one.id} asset={one} others={servers.filter((a) => a.id !== one.id)} open onClose={() => setSettings(null)} onGone={() => setSettings(null)} />}
    </article>
  );
}

function Projects({ manage, onInvestigate }: { manage: boolean; onInvestigate: () => void }) {
  const me = useMeNow(), { data = [], error } = useProjects(), [said, setSaid] = useState<string | null>(null);
  const add = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    setSaid(null);
    try { const made = await api.addProject(String(new FormData(form).get("file"))); form.reset(); await refresh(); setSaid(`${made.name} is connected. Secant reads it and never writes to it.`); } catch (problem) { setSaid(sentence((problem as Error).message)); }
  };
  return (
    <Panel flush title="Data projects" about="A warehouse with its Git repository, runs and logs. Secant looks at each new day by itself." aside={me.may.includes("check") && data.length > 0 && <Button onClick={onInvestigate}>Investigate a day</Button>}>
      {error && !data.length ? <Failed problem={error} /> : data.length ? (
        <ul className="divide-y divide-line">{data.map((p) => <li key={p.id} className="flex flex-wrap items-baseline justify-between gap-3 px-4 py-2.5"><span className="font-medium">{p.name}</span>{p.last_run ? <Link to={`/runs/${p.last_run.id}`} className="text-sm text-soft underline-offset-3 hover:text-cyan hover:underline">{RUN[p.last_run.state]}, {ago(p.last_run.created_at)}</Link> : <span className="text-sm text-faint">Not looked at yet</span>}</li>)}</ul>
      ) : <p className="px-4 py-3 text-soft">No project is connected yet.{!manage && " An admin can add one."}</p>}
      {manage && <form onSubmit={(e) => void add(e)} className="flex flex-wrap items-end gap-2 border-t border-line px-4 pt-4 pb-3"><Field className="min-w-64 flex-1" label="Connect a project" hint="The path of its secant.yaml, on the computer Secant runs on"><Input name="file" required maxLength={400} /></Field><Button type="submit" size="md" className="mb-5">Connect</Button></form>}
      {said && <p role="status" className="px-4 pb-3 text-sm text-soft">{said}</p>}
    </Panel>
  );
}
