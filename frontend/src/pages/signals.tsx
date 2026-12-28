import { Plus, Settings2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { PageHead } from "@/components/scene/page-head";
import { CoursesGrid } from "@/components/signals/courses";
import { SampleServers } from "@/components/signals/sample-servers";
import { SignalList } from "@/components/signals/list";
import { AddServer, ServerSettings } from "@/components/signals/servers";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { useAssets, useCourses, useMeNow, useServerSignals } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { HOW, METHOD, STATE } from "@/lib/signals";
import { ago, count, sentence } from "@/lib/words";
import type { Asset } from "@/types/api";

const DOT: Record<Asset["state"], string> = { live: "bg-green", silent: "bg-amber", never: "bg-faint" };

export default function SignalObservatory() {
  const me = useMeNow(), assets = useAssets(), signals = useServerSignals(), [search, setSearch] = useSearchParams(), [adding, setAdding] = useState(false), manage = me.may.includes("manage");
  const all = assets.data ?? [], open = signals.data?.filter((s) => !s.closed_at) ?? [], over = signals.data?.filter((s) => s.closed_at) ?? [], chosen = all.find((a) => a.id === Number(search.get("server"))) ?? all.toSorted((a, b) => b.open_signals - a.open_signals)[0];
  const choose = (id: number | null) => setSearch(id === null ? {} : { server: String(id) });
  useEffect(() => { document.title = `${open.length ? `${open.length} open, ` : ""}Signal Observatory | Secant`; }, [open.length]);
  if (assets.isPending) return <Skeleton rows={9} />;
  if (assets.isError && !assets.data) return <Failed problem={assets.error} retry={() => void assets.refetch()} />;
  return (
    <article className="space-y-5">
      <PageHead shape="beacon" title="Signal Observatory" about="What your servers report, and what is unusual about it. A signal is an observation: it names no cause, and nothing starts by itself." aside={manage && all.length > 0 && <Button variant="primary" size="md" onClick={() => setAdding(true)}><Plus />Add a server</Button>} />
      {!all.length ? (
        <Panel><Empty title="No server is watched yet" className="p-0" action={manage && <Button variant="primary" size="md" onClick={() => setAdding(true)}><Plus />Add a server</Button>}>{manage ? "Add one, start the small collector on it, and its readings appear here within a minute." : "An admin can add one."}</Empty></Panel>
      ) : (
        <>
          <SampleServers />
          <Panel flush title={open.length ? `${count(open.length, "signal")} open` : "Nothing unusual right now"} about={open.length ? "Investigate looks for the server that holds the fault, on a copy of the readings." : undefined}>
            {open.length ? <SignalList signals={open} /> : <p className="px-4 py-3 text-soft">Every reading is where it usually is, or there are too few to say.</p>}
          </Panel>
          <div className="grid items-start gap-5 xl:grid-cols-[17rem_minmax(0,1fr)]">
            <Panel flush title="Servers">
              <ul className="divide-y divide-line">
                {all.map((a) => (
                  <li key={a.id}><button type="button" aria-current={a.id === chosen?.id ? "true" : undefined} onClick={() => choose(a.id)} className={cn("flex w-full items-start gap-2.5 px-4 py-2.5 text-left hover:bg-raised/60", a.id === chosen?.id && "bg-raised")}>
                    <span aria-hidden className={cn("mt-1.5 size-2 shrink-0 rounded-full", DOT[a.state])} />
                    <span className="min-w-0"><span className="block truncate font-mono text-sm">{a.name}</span><span className="block text-xs text-soft">{STATE[a.state]}{a.last_at && `, ${ago(a.last_at)}`}</span></span>
                    {a.open_signals > 0 && <span className="num ml-auto rounded-sm bg-amber/15 px-1.5 text-xs font-semibold text-amber"><span className="sr-only">open signals: </span>{a.open_signals}</span>}
                  </button></li>
                ))}
              </ul>
            </Panel>
            {chosen && <Server key={chosen.id} asset={chosen} others={all.filter((a) => a.id !== chosen.id)} manage={manage} onGone={() => choose(null)} />}
          </div>
          {over.length > 0 && <Panel flush title="Earlier signals"><SignalList signals={over} /></Panel>}
          <Panel title="How signals are noticed" about="Four ways, because no single one catches everything."><dl className="grid gap-x-6 gap-y-3 md:grid-cols-2">{HOW.map(([m, what]) => <div key={m}><dt className="font-medium">{METHOD[m]}</dt><dd className="text-sm text-soft">{what}</dd></div>)}</dl></Panel>
        </>
      )}
      {manage && <AddServer open={adding} onClose={() => setAdding(false)} onAdded={choose} />}
    </article>
  );
}

function Server({ asset, others, manage, onGone }: { asset: Asset; others: Asset[]; manage: boolean; onGone: () => void }) {
  const [hours, setHours] = useState<"1" | "6" | "24">("1"), { data, isPending, error, refetch } = useCourses(asset.id, Number(hours)), [settings, setSettings] = useState(false), needs = others.filter((o) => asset.uses.includes(o.id)).map((o) => o.name);
  return (
    <Panel title={<span className="font-mono">{asset.name}</span>} about={[sentence(asset.kind), asset.note, needs.length ? `Needs ${needs.join(", ")}` : ""].filter(Boolean).join(". ")}
      aside={<><Segmented label="Time shown" value={hours} onChange={setHours} options={[{ value: "1", label: "1 hour" }, { value: "6", label: "6 hours" }, { value: "24", label: "1 day" }]} />{manage && <Button variant="ghost" size="icon" aria-label={`Settings of ${asset.name}`} onClick={() => setSettings(true)}><Settings2 /></Button>}</>}>
      {isPending ? <Skeleton rows={6} className="p-0" /> : error || !data ? <Failed problem={error} retry={() => void refetch()} className="p-0" /> : data.courses.length ? <CoursesGrid data={data} />
        : <Empty title={asset.state === "never" ? "No reading has arrived yet" : "No reading in this time"} className="p-0">{asset.state === "never" ? "Start the collector on the server with the command shown when it was added. If the key is lost, make a new one in its settings." : `The last one came ${asset.last_at ? ago(asset.last_at) : "long ago"}.`}</Empty>}
      {settings && <ServerSettings asset={asset} others={others} open onClose={() => setSettings(false)} onGone={onGone} />}
    </Panel>
  );
}
