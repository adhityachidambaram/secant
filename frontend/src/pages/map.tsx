import { Plus } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Details } from "@/components/map/details";
import { LIGHT, MapScene } from "@/components/map/scene";
import { PageHead } from "@/components/scene/page-head";
import { SampleServers } from "@/components/signals/sample-servers";
import { AddServer } from "@/components/signals/servers";
import { Button } from "@/components/ui/button";
import { Choice } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { useAssets, useMeNow, useServerSignals, useSignalsBack } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { HEALTH, type Health, MOST, arrange, healthOf, reach } from "@/lib/map";
import { count, here, list, sentence } from "@/lib/words";
import type { AssetKind } from "@/types/api";

const STEP = 15 * 60000, DAY = 96;
const STATES = Object.keys(HEALTH) as Health[];

export default function InfrastructureMap() {
  const me = useMeNow(), assets = useAssets(), signals = useServerSignals(), [search, setSearch] = useSearchParams(), [adding, setAdding] = useState(false), [back, setBack] = useState(0), kept = useSignalsBack(back > 0), manage = me.may.includes("manage");
  const kind = search.get("kind") ?? "", state = search.get("state") ?? "", chosen = Number(search.get("server")) || null, all = assets.data ?? [], past = back > 0;
  const set = (key: string, value: string) => setSearch((s) => { if (value) s.set(key, value); else s.delete(key); return s; }, { replace: true }), choose = (id: number | null) => set("server", id === null || id === chosen ? "" : String(id));
  const at = useMemo(() => (back > 0 ? Date.now() - back * STEP : null), [back]), known = (past ? kept.data : signals.data) ?? [];
  const there = all.filter((a) => at === null || Date.parse(a.added_at) <= at), shown = there.filter((a) => (!kind || a.kind === kind) && (!state || healthOf(a, known, at).health === state)), { spots, wide, tall } = arrange(shown, known, at), one = spots.find((s) => s.id === chosen);
  const tally = STATES.map((h) => [h, there.filter((a) => healthOf(a, known, at).health === h).length] as const).filter(([, n]) => n);
  useEffect(() => { document.title = "Infrastructure Map | Secant"; }, []);
  if (assets.isPending) return <Skeleton rows={9} />;
  if (assets.isError && !assets.data) return <Failed problem={assets.error} retry={() => void assets.refetch()} />;
  const add = manage && <Button variant="primary" size="md" onClick={() => setAdding(true)}><Plus />Add a server</Button>;
  return (
    <article className="space-y-5">
      <PageHead shape="town" title="Infrastructure Map" about="Your watched servers and what needs what. A person entered every connection; the state of a server comes from its readings." aside={all.length > 0 && add} />
      {!all.length ? <Panel><Empty title="No server is watched yet" className="p-0" action={add}>{manage ? "Add one, start the small collector on it, and it stands here." : "An admin can add one."}</Empty></Panel> : (
        <>
          <SampleServers />
          <div className={cn("grid items-start gap-5", one && "xl:grid-cols-[minmax(0,1fr)_23rem]")}>
            <Panel flush>
              <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-b border-line px-4 py-2.5 text-sm">
                {tally.map(([h, n]) => <span key={h} className="flex items-center gap-1.5"><span aria-hidden className={cn("size-2 rounded-full", LIGHT[h])} /><strong className="num font-semibold">{n}</strong><span className="text-soft">{HEALTH[h].toLowerCase()}</span></span>)}
                <span className="ml-auto flex flex-wrap gap-2">
                  <Choice aria-label="Kind" value={kind} onChange={(e) => set("kind", e.target.value)} className="w-auto"><option value="">Every kind</option>{[...new Set(all.map((a) => a.kind))].map((k: AssetKind) => <option key={k} value={k}>{sentence(k)}</option>)}</Choice>
                  <Choice aria-label="State" value={state} onChange={(e) => set("state", e.target.value)} className="w-auto"><option value="">Any state</option>{STATES.map((h) => <option key={h} value={h}>{HEALTH[h]}</option>)}</Choice>
                </span>
              </div>
              {spots.length ? <MapScene spots={spots} wide={wide} tall={tall} chosen={one ? chosen : null} reached={one ? reach(one.id, there) : []} onChoose={choose} /> : <Empty title="No server matches" action={<Button onClick={() => setSearch({}, { replace: true })}>Clear the filters</Button>}>{past ? "Nothing was watched yet at that time, or nothing fits the filters." : "Try another kind or state."}</Empty>}
              <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 border-t border-line px-4 py-2.5 text-sm">
                <label className="flex min-w-60 flex-1 items-center gap-3"><span className="whitespace-nowrap text-soft">Go back in time</span><input type="range" min={0} max={DAY} step={1} value={DAY - back} onChange={(e) => setBack(DAY - Number(e.target.value))} aria-valuetext={at === null ? "Now" : here(new Date(at).toISOString())} className="h-1.5 flex-1 accent-[var(--cyan)]" /></label>
                <span className="num font-medium">{at === null ? "Now" : here(new Date(at).toISOString())}</span>{past && <Button onClick={() => setBack(0)}>Back to now</Button>}
              </div>
              {past && <p className="border-t border-line px-4 py-2 text-xs text-faint">From the signals that were kept. The connections are those of today.{known.length >= 500 && " Only the newest 500 signals are used."}</p>}
              {shown.length > MOST && <p className="border-t border-line px-4 py-2 text-xs text-faint">{MOST} of {shown.length} are drawn, those with open signals first. The list below has all of them.</p>}
            </Panel>
            {one && <Details key={one.id} spot={one} assets={there} signals={known.filter((s) => s.asset_id === one.id && !s.closed_at)} past={past} manage={manage && !past} onChoose={choose} />}
          </div>
          <Panel flush title="The same as a list" about="An arrow on the map goes from the one that needs to the one that is needed.">
            <div className="scroll-thin overflow-x-auto"><table className="w-full min-w-140 text-base">
              <thead><tr className="border-b border-line text-left text-xs text-faint"><th scope="col" className="py-2 pr-3 pl-4 font-medium">Server</th><th scope="col" className="px-3 py-2 font-medium">State</th><th scope="col" className="px-3 py-2 font-medium">Needs</th><th scope="col" className="py-2 pr-4 pl-3 font-medium">A fault here can reach</th></tr></thead>
              <tbody>{shown.toSorted((a, b) => a.name.localeCompare(b.name)).map((a) => { const { health, says } = healthOf(a, known, at), hits = reach(a.id, there).length; return <tr key={a.id} className="border-b border-line last:border-0"><th scope="row" className="py-2 pr-3 pl-4 text-left font-normal"><Link to={`/signals?server=${a.id}`} className="font-mono text-sm underline-offset-3 hover:text-cyan hover:underline">{a.name}</Link><span className="block text-xs text-faint">{sentence(a.kind)}</span></th><td className="px-3 py-2 text-sm"><span className="flex items-center gap-2"><span aria-hidden className={cn("size-2 rounded-full", LIGHT[health])} />{says}</span></td><td className="px-3 py-2 text-sm">{list(a.uses.map((u) => all.find((x) => x.id === u)?.name ?? "").filter(Boolean)) || <span className="text-faint">Nothing entered</span>}</td><td className="py-2 pr-4 pl-3 text-sm">{hits ? count(hits, "server") : <span className="text-faint">Nothing</span>}</td></tr>; })}</tbody>
            </table></div>
          </Panel>
        </>
      )}
      {manage && <AddServer open={adding} onClose={() => setAdding(false)} onAdded={choose} />}
    </article>
  );
}
