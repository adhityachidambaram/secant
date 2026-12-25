import { FlaskConical, Info } from "lucide-react";
import { Link } from "react-router";
import { UndoRuler } from "@/components/charts/undo-ruler";
import { Cite } from "@/components/investigation/evidence-context";
import { OutcomeMark } from "@/components/investigation/marks";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { conclusion, courtOf, experimentsOf, suspectsOf, truthOf } from "@/lib/incident";
import { TESTS, count, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

// The heart of the page: the number, and where it lands when each suspect is taken out. Failures that can't be replayed show the tests that tied the cause to them instead.
export function ExperimentPanel({ incident, className }: { incident: Incident; className?: string }) {
  const rows = experimentsOf(incident), truth = truthOf(incident), court = courtOf(incident), root = suspectsOf(incident).find((s) => s.id === court.root), replay = court.evidence?.findLast((e) => e.kind === "replay");
  if (!rows.length) {
    return (
      <Panel className={className} title="What ties the cause to the failure" about="No stored query holds this fault, so there was nothing to undo and replay. These tests settled it instead.">
        {root ? (
          <ul className="space-y-3">
            {Object.entries(root.tests).map(([test, outcome]) => <li key={test} className="flex gap-3"><OutcomeMark outcome={outcome} className="mt-1" /><div><p className="font-medium">{TESTS[test]?.[1] ?? test}</p><p className="text-soft">{sentence(root.reasons[test])}</p></div></li>)}
            {court.replay_scope && <li className="flex items-start gap-2 border-t border-line pt-3 text-sm text-soft"><Info className="mt-0.5 size-4 shrink-0" aria-hidden />Never replayed: {court.replay_scope.never_replayed.join(", ")}.</li>}
          </ul>
        ) : <p className="text-soft">No suspect was settled, so there is no cause to tie to the failure.</p>}
      </Panel>
    );
  }
  return (
    <Panel className={className} title="Undo one thing at a time" about="Secant rebuilt the report on a read-only copy, each time with one suspect taken out. The cause is what brings the number back."
      aside={<Button asChild><Link to={`/incidents/${encodeURIComponent(incident.id)}/replay`}><FlaskConical />Open the Replay Lab</Link></Button>}>
      <UndoRuler rows={rows} truth={truth} />
      <p className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-line pt-3"><strong className="font-medium">{conclusion(incident, rows)}</strong>{replay && <Cite id={replay.id} />}</p>
      {court.usage?.replays ? <p className="mt-1 text-sm text-soft">{count(court.usage.replays, "rebuild")} in all, {count(court.repair?.worlds_compared ?? 0, "combination")} weighed. Production was only read, never written.</p> : null}
    </Panel>
  );
}
