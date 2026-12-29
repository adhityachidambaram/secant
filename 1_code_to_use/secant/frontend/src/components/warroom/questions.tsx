import { CircleHelp, ShieldAlert } from "lucide-react";
import { Panel } from "@/components/ui/panel";
import { speaker, unknownsOf } from "@/lib/incident";
import { chance, count, list, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

export function QuestionsPanel({ incident, className }: { incident: Incident; className?: string }) {
  const { open, absent, set, checks, flags } = unknownsOf(incident), { say, name } = speaker(incident), left = set && set.names.length > 1 ? set : null, nothing = !open.length && !absent.length && !checks.length && !flags.length && !left;
  return (
    <Panel className={className} title="What isn't known" about="Secant says where its own answer stops.">
      {nothing && <p className="text-soft">Nothing it needed was missing.</p>}
      <div className="space-y-4">
        {left && <p>The cause is one of {list(left.names.map(name))}. A set like this held it in {chance(left.holds_the_cause)} of the test incidents.</p>}
        {open.length > 0 && <ul className="list-disc space-y-1 pl-5 marker:text-faint">{open.map((o) => <li key={o}>{sentence(o)}</li>)}</ul>}
        {checks.length > 0 && (
          <div>
            <h3 className="flex items-center gap-2 text-base"><CircleHelp className="size-4 text-cyan" aria-hidden />What would settle it</h3>
            <ol className="mt-2 space-y-2.5">
              {checks.map((c, i) => <li key={i} className="rounded-md border border-line bg-sunk px-3 py-2"><p className="font-medium">{say(c.check)}</p><p className="text-sm text-soft">If yes: {say(c.if_yes)}</p><p className="text-sm text-soft">If no: {say(c.if_no)}</p></li>)}
            </ol>
          </div>
        )}
        {absent.length > 0 && <p className="text-sm text-soft">Not available here: {list(absent.map((a) => a.replaceAll("_", " ")))}.</p>}
        {flags.length > 0 && <div className="flex gap-2 rounded-md border border-amber/40 bg-amber/8 px-3 py-2 text-sm"><ShieldAlert className="mt-0.5 size-4 shrink-0 text-amber" aria-hidden /><div><p className="font-medium">{count(flags.length, "text")} tried to give Secant orders. None was followed.</p><ul className="mt-1 space-y-0.5 text-soft">{flags.slice(0, 5).map((f, i) => <li key={i} className="break-words">{f}</li>)}</ul></div></div>}
      </div>
    </Panel>
  );
}
