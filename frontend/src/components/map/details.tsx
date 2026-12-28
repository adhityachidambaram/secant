import { ArrowRight, X } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { SignalList } from "@/components/signals/list";
import { Button } from "@/components/ui/button";
import { Choice } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Wrong } from "@/components/ui/states";
import { client } from "@/hooks/queries";
import { type Spot, reach, restsOn } from "@/lib/map";
import { reading } from "@/lib/signals";
import { ago, count, list, sentence } from "@/lib/words";
import { api } from "@/services/api";
import type { Asset, ServerSignal } from "@/types/api";

// What is known of the chosen server, and what it is connected with. Taking a connection off can be undone right there.
export function Details({ spot, assets, signals, past, manage, onChoose }: { spot: Spot; assets: Asset[]; signals: ServerSignal[]; past: boolean; manage: boolean; onChoose: (id: number | null) => void }) {
  const { asset } = spot, [wrong, setWrong] = useState<string | null>(null), [gone, setGone] = useState<number | null>(null), called = (id: number) => assets.find((a) => a.id === id)?.name ?? "", by = assets.filter((a) => a.uses.includes(asset.id)), hits = reach(asset.id, assets), under = restsOn(asset.id, assets), free = assets.filter((a) => a.id !== asset.id && !asset.uses.includes(a.id));
  const set = async (uses: number[], took: number | null) => { setWrong(null); try { await api.linkAsset(asset.id, uses); setGone(took); await client.invalidateQueries({ queryKey: ["assets"] }); } catch (problem) { setWrong(sentence((problem as Error).message)); } };
  const Name = ({ id }: { id: number }) => <button type="button" className="font-mono text-sm underline-offset-3 hover:text-cyan hover:underline" onClick={() => onChoose(id)}>{called(id)}</button>;
  return (
    <Panel title={<span className="font-mono">{asset.name}</span>} about={[sentence(asset.kind), asset.note].filter(Boolean).join(". ")} aside={<Button variant="ghost" size="icon" aria-label="Close" onClick={() => onChoose(null)}><X /></Button>}>
      <div className="space-y-5">
        <p><strong className="font-semibold">{spot.says}</strong>{past ? " at that time" : asset.last_at ? `, last reading ${ago(asset.last_at)}` : ""}</p>
        {!past && asset.latest.length > 0 && <dl className="grid grid-cols-2 gap-x-5 gap-y-1.5 text-sm">{asset.latest.slice(0, 8).map((r) => <div key={r.measure} className="flex items-baseline justify-between gap-2 border-b border-line pb-1"><dt className="truncate text-soft">{r.words}</dt><dd className="num font-medium whitespace-nowrap">{reading(r.value, r.unit)}</dd></div>)}</dl>}
        <section className="space-y-1.5">
          <h3 className="text-base">If it fails</h3>
          <p className="text-sm">{hits.length ? <>A fault here can reach <strong className="font-semibold">{count(hits.length, "server")}</strong>: {list(hits.map(called))}.</> : "Nothing that is watched needs it."}{under.length > 0 && ` It can be reached by a fault in any of these: ${list(under.map(called))}.`}</p>
          <p className="text-xs text-faint">Read from the connections below. It says what is possible, not what happened.</p>
        </section>
        <section className="space-y-1.5">
          <h3 className="text-base">Connections</h3>
          <ul className="space-y-1 text-sm">
            {asset.uses.map((u) => <li key={u} className="flex items-center justify-between gap-2"><span className="flex items-center gap-2">Needs <ArrowRight className="size-3.5 text-faint" aria-hidden /><Name id={u} /></span>{manage && <Button variant="ghost" size="icon" aria-label={`Take off the connection to ${called(u)}`} onClick={() => void set(asset.uses.filter((x) => x !== u), u)}><X /></Button>}</li>)}
            {by.map((a) => <li key={a.id} className="flex items-center gap-2 py-1">Needed by <Name id={a.id} /></li>)}
          </ul>
          {!asset.uses.length && !by.length && <p className="text-sm text-soft">None entered yet.</p>}
          {gone !== null && <p className="flex items-center gap-3 text-sm text-soft">The connection to {called(gone)} is off.<Button onClick={() => void set([...asset.uses, gone], null)}>Undo</Button></p>}
          {manage && free.length > 0 && <Choice aria-label="Add what it needs" value="" onChange={(e) => e.target.value && void set([...asset.uses, Number(e.target.value)], null)} className="w-auto"><option value="">Add what it needs</option>{free.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}</Choice>}
          <Wrong>{wrong}</Wrong>
        </section>
        <Button asChild><Link to={`/signals?server=${asset.id}`}>Readings over time</Link></Button>
      </div>
      {!past && signals.length > 0 && <div className="-mx-4 mt-4 -mb-4 border-t border-line"><SignalList signals={signals} /></div>}
    </Panel>
  );
}
