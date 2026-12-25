import { Ban, CheckCircle2, LockKeyhole } from "lucide-react";
import { courtOf } from "@/lib/incident";
import { count, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

const capital = (text: string): string => text.charAt(0).toUpperCase() + text.slice(1);

// Where the experiments ran, in the engine's own words: what it replays, and what it never does.
export function Environment({ incident }: { incident: Incident }) {
  const { replay_scope: scope, usage } = courtOf(incident), { source } = incident.picture;
  if (!scope) return null;
  return (
    <section className="panel grid gap-x-8 gap-y-4 p-4 md:grid-cols-[1.1fr_1.2fr_1fr]" aria-label="The replay environment">
      <div><h2 className="flex items-center gap-2 text-base"><LockKeyhole className="size-4 text-green" aria-hidden />The environment</h2><p className="mt-1">{sentence(scope.where)}.</p><p className="mt-1 text-sm text-soft">{usage && `${count(usage.replays, "rebuild")} and ${count(usage.read_queries, "read-only query", "read-only queries")} ran here`}{source.days_copied ? `, on ${count(source.days_copied, "day")} of copied data` : ""}. Production was read once and never written.</p></div>
      <div><h3 className="text-sm font-medium text-soft">What can be replayed</h3><ul className="mt-1 space-y-1 text-sm">{scope.replayed.map((r) => <li key={r} className="flex gap-2"><CheckCircle2 className="mt-0.5 size-3.5 shrink-0 text-green" aria-hidden />{capital(r)}</li>)}</ul></div>
      <div><h3 className="text-sm font-medium text-soft">What is never replayed</h3><ul className="mt-1 space-y-1 text-sm">{scope.never_replayed.map((r) => <li key={r} className="flex gap-2"><Ban className="mt-0.5 size-3.5 shrink-0 text-faint" aria-hidden />{capital(r)}</li>)}</ul></div>
    </section>
  );
}
