import { X } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link } from "react-router";
import { StatusChip } from "@/components/investigation/marks";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Area, Choice, Field, Input } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Failed, Skeleton, Wrong } from "@/components/ui/states";
import { client, refresh, useDesk, useMeNow } from "@/hooks/queries";
import { KIND, handOvers, kindOf } from "@/lib/desk";
import { ago, here, inShort, sentence } from "@/lib/words";
import { api } from "@/services/api";
import type { Alike, Desk, Incident, LinkKind } from "@/types/api";

const Other = ({ one }: { one: Alike }) => <Link to={`/incidents/${encodeURIComponent(one.incident_id)}`} className="min-w-0 underline-offset-3 hover:text-cyan hover:underline"><span className="mr-2 font-mono text-sm">{one.number}</span>{inShort(one.headline)}</Link>;

// What people add. It stands apart from the evidence on purpose: nothing here changes what Secant found.
export function DeskPanel({ incident }: { incident: Incident }) {
  const me = useMeNow(), may = me.may.includes("check"), { data: desk, isPending, error, refetch } = useDesk(incident.id), [wrong, setWrong] = useState<string | null>(null), [busy, setBusy] = useState(false);
  const act = async (what: () => Promise<Desk>): Promise<boolean> => {
    setBusy(true);
    setWrong(null);
    try { client.setQueryData(["desk", incident.id], await what()); void refresh(); return true; } catch (problem) { setWrong(sentence((problem as Error).message)); return false; } finally { setBusy(false); }
  };
  const write = (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const form = e.currentTarget, text = String(new FormData(form).get("text")); if (text.trim()) void act(() => api.comment(incident.id, text)).then((ok) => { if (ok) form.reset(); }); };
  const tie = (e: FormEvent<HTMLFormElement>) => { e.preventDefault(); const form = e.currentTarget, given = new FormData(form); void act(() => api.linkIncident(incident.id, String(given.get("other")), String(given.get("kind")) as LinkKind)).then((ok) => { if (ok) form.reset(); }); };
  return (
    <Panel title="People and links" about="Who looks after this incident, what was said about it, and what belongs to it. None of this is evidence, and none of it changes the answer." aside={<Chip className="num">{incident.number}</Chip>}>
      {isPending ? <Skeleton rows={4} className="p-0" /> : !desk ? <Failed problem={error} retry={() => void refetch()} className="p-0" /> : (
        <div className="grid items-start gap-x-8 gap-y-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
          <section className="space-y-3">
            <h3 className="text-base">Comments</h3>
            {desk.comments.length ? <ol className="space-y-3">{desk.comments.map((c) => <li key={c.id} className="border-l-2 border-edge pl-3"><p className="text-xs text-faint" title={here(c.at)}><strong className="font-medium text-ink">{c.who}</strong>, {ago(c.at)}{c.version !== incident.version && `, about version ${c.version}`}</p><p className="mt-0.5 break-words whitespace-pre-wrap">{c.text}</p></li>)}</ol> : <p className="text-sm text-soft">Nobody has written anything yet.</p>}
            {may && <form onSubmit={write} className="space-y-2"><Field label="Write a comment" hint="It stays as you wrote it. Passwords and keys in it are masked."><Area name="text" rows={3} required maxLength={4000} /></Field><Button type="submit" disabled={busy}>Add the comment</Button></form>}
          </section>
          <div className="space-y-6">
            <section className="space-y-2">
              <h3 className="text-base">Owner</h3>
              {may ? (
                <div className="flex flex-wrap items-center gap-2"><Choice aria-label="Owner" value={desk.owner ?? ""} disabled={busy} onChange={(e) => void act(() => api.giveTo(incident.id, e.target.value || null))} className="w-auto min-w-44"><option value="">Nobody yet</option>{[...new Set([...desk.people, ...(desk.owner ? [desk.owner] : [])])].map((p) => <option key={p} value={p}>{p}{p === me.name ? " (you)" : ""}</option>)}</Choice>{desk.owner !== me.name && <Button disabled={busy} onClick={() => void act(() => api.giveTo(incident.id, me.name))}>Take it on</Button>}</div>
              ) : <p>{desk.owner ?? "Nobody yet"}</p>}
              {desk.history.length > 0 && <ul className="space-y-0.5 text-sm text-soft">{handOvers(desk).slice(-5).map((h, i) => <li key={i} title={here(h.at)}>{h.text}, {ago(h.at)}</li>)}</ul>}
            </section>
            <section className="space-y-2">
              <h3 className="text-base">Linked incidents</h3>
              {desk.links.length ? <ul className="space-y-2">{desk.links.map((l) => <li key={l.id} className="flex items-start justify-between gap-2"><div className="min-w-0"><p className="flex flex-wrap items-center gap-2 text-xs text-faint">{kindOf(l)}, says {l.by}<StatusChip status={l.status} /></p><Other one={l} /></div>{may && <Button variant="ghost" size="icon" aria-label={`Take off the link to ${l.number}`} disabled={busy} onClick={() => void act(() => api.unlinkIncident(incident.id, l.id))}><X /></Button>}</li>)}</ul> : <p className="text-sm text-soft">None.</p>}
              {desk.alike.length > 0 && <div className="rounded-md border border-dashed border-edge p-3"><p className="text-sm text-soft">Secant named the same cause here:</p><ul className="mt-1 space-y-1.5">{desk.alike.map((a) => <li key={a.incident_id} className="flex items-start justify-between gap-2"><Other one={a} />{may && <Button disabled={busy} onClick={() => void act(() => api.linkIncident(incident.id, a.number, "same cause"))}>Link</Button>}</li>)}</ul></div>}
              {may && <form onSubmit={tie} className="flex flex-wrap items-end gap-2"><Field label="Link another one" className="min-w-40 flex-1"><Input name="other" required placeholder="INC-2026-000001" autoComplete="off" /></Field><Choice name="kind" aria-label="How they belong together" defaultValue="related" className="w-auto">{(Object.keys(KIND) as LinkKind[]).map((k) => <option key={k} value={k}>{KIND[k]}</option>)}</Choice><Button type="submit" disabled={busy}>Link</Button></form>}
            </section>
          </div>
        </div>
      )}
      <Wrong>{wrong}</Wrong>
    </Panel>
  );
}
