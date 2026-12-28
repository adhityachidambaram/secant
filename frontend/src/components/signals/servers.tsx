import { Copy } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Choice, Field, Input } from "@/components/ui/field";
import { Overlay } from "@/components/ui/overlay";
import { Wrong } from "@/components/ui/states";
import { client } from "@/hooks/queries";
import { commands } from "@/lib/signals";
import { sentence } from "@/lib/words";
import { api } from "@/services/api";
import type { Asset, AssetKind } from "@/types/api";

const KINDS: AssetKind[] = ["server", "virtual machine", "container", "database", "other"];
const again = () => Promise.all([client.invalidateQueries({ queryKey: ["assets"] }), client.invalidateQueries({ queryKey: ["server-signals"] })]);

// The key is shown this once. Only its hash is kept, so nobody can look it up later.
function KeyShown({ value }: { value: string }) {
  const [copied, setCopied] = useState<string | null>(null);
  const copy = (name: string, text: string) => { navigator.clipboard?.writeText(text).then(() => setCopied(name), () => setCopied(null)); };
  return (
    <div className="space-y-3">
      <p>Copy <code className="font-mono text-sm">collector/secant_collector.py</code> from the Secant folder to the server and start it there with one of these. It needs Python 3.9 or newer and nothing else, reads a few numbers and can't change anything.</p>
      {commands(window.location.origin, value).map((c) => (
        <div key={c.name}><p className="mb-1 flex items-center justify-between text-sm text-soft">{c.name}<Button variant="ghost" onClick={() => copy(c.name, c.text)}><Copy />{copied === c.name ? "Copied" : "Copy"}</Button></p><pre className="scroll-thin overflow-x-auto rounded-md border border-line bg-sunk p-3 font-mono text-sm">{c.text}</pre></div>
      ))}
      <p className="text-sm text-amber">The key is shown only now. Whoever has it can send readings in this server's name, and do nothing else.</p>
      <p className="text-sm text-soft">From another computer Secant has to be reached over HTTPS; the collector refuses to send its key any other way.</p>
    </div>
  );
}

export function AddServer({ open, onClose, onAdded }: { open: boolean; onClose: () => void; onAdded: (id: number) => void }) {
  const [key, setKey] = useState<string | null>(null), [wrong, setWrong] = useState<string | null>(null), [busy, setBusy] = useState(false);
  const add = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const given = new FormData(e.currentTarget);
    setBusy(true);
    setWrong(null);
    try {
      const made = await api.addAsset({ name: String(given.get("name")).trim(), kind: String(given.get("kind")) as AssetKind, note: String(given.get("note")) });
      setKey(made.key);
      onAdded(made.asset.id);
      await again();
    } catch (problem) { setWrong(sentence((problem as Error).message)); } finally { setBusy(false); }
  };
  return (
    <Overlay open={open} onClose={() => { setKey(null); setWrong(null); onClose(); }} title={key ? "Start the collector" : "Add a server"} about={key ? undefined : "A small program on the server sends readings to Secant. Secant never signs in to it."}>
      {key ? <KeyShown value={key} /> : (
        <form onSubmit={(e) => void add(e)} className="space-y-4">
          <Field label="Name" hint="As it is called elsewhere. Letters, digits, dots and hyphens."><Input name="name" required maxLength={60} pattern="[A-Za-z0-9][A-Za-z0-9.\-]*" autoComplete="off" /></Field>
          <Field label="What it is"><Choice name="kind">{KINDS.map((k) => <option key={k} value={k}>{sentence(k)}</option>)}</Choice></Field>
          <Field label="Note" hint="Not needed: what runs on it, or whom to ask."><Input name="note" maxLength={300} /></Field>
          <Wrong>{wrong}</Wrong>
          <Button type="submit" variant="primary" size="md" disabled={busy}>Add the server</Button>
        </form>
      )}
    </Overlay>
  );
}

export function ServerSettings({ asset, others, open, onClose, onGone }: { asset: Asset; others: Asset[]; open: boolean; onClose: () => void; onGone: () => void }) {
  const [uses, setUses] = useState(asset.uses), [key, setKey] = useState<string | null>(null), [sure, setSure] = useState(false), [wrong, setWrong] = useState<string | null>(null);
  const act = async (what: () => Promise<unknown>) => { setWrong(null); try { await what(); await again(); return true; } catch (problem) { setWrong(sentence((problem as Error).message)); return false; } };
  return (
    <Overlay open={open} onClose={() => { setKey(null); setSure(false); onClose(); }} title={asset.name} about={asset.note || undefined}>
      {key ? <KeyShown value={key} /> : (
        <div className="space-y-6">
          <section className="space-y-2">
            <h3 className="text-base">What it needs to do its work</h3>
            <p className="text-sm text-soft">An investigation of this server then looks at the readings of these as well.</p>
            {others.length ? <ul className="grid gap-1.5 sm:grid-cols-2">{others.map((o) => <li key={o.id}><label className="flex items-center gap-2 rounded-md border border-line px-3 py-1.5"><input type="checkbox" className="accent-[var(--cyan)]" checked={uses.includes(o.id)} onChange={(e) => setUses(e.target.checked ? [...uses, o.id] : uses.filter((u) => u !== o.id))} /><span className="font-mono text-sm">{o.name}</span></label></li>)}</ul> : <p className="text-sm text-faint">No other server is watched yet.</p>}
            {others.length > 0 && <Button onClick={() => void act(() => api.linkAsset(asset.id, uses)).then((ok) => ok && onClose())}>Save</Button>}
          </section>
          <section className="space-y-2 border-t border-line pt-4"><h3 className="text-base">Key of its collector</h3><p className="text-sm text-soft">A new key makes the old one useless at once.</p><Button onClick={() => void act(async () => setKey((await api.renewKey(asset.id)).key))}>Make a new key</Button></section>
          <section className="space-y-2 border-t border-line pt-4"><h3 className="text-base">Stop watching</h3><p className="text-sm text-soft">Its signals and incidents stay readable. Its name can't be used again.</p>{sure ? <div className="flex gap-2"><Button onClick={() => void act(() => api.retireAsset(asset.id)).then((ok) => { if (ok) { onClose(); onGone(); } })}>Yes, stop watching {asset.name}</Button><Button variant="ghost" onClick={() => setSure(false)}>Keep it</Button></div> : <Button onClick={() => setSure(true)}>Stop watching</Button>}</section>
          <Wrong>{wrong}</Wrong>
        </div>
      )}
    </Overlay>
  );
}
