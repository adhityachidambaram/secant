import { Panel } from "@/components/ui/panel";
import { cn } from "@/lib/cn";
import { agrees, courtOf, truthOf } from "@/lib/incident";
import { believed, nameWorld } from "@/lib/replay";
import { amount, count, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

export function Worlds({ incident }: { incident: Incident }) {
  const { repair } = courtOf(incident), truth = truthOf(incident);
  if (!repair?.explanations.length) return null;
  return (
    <Panel flush title="Every combination, weighed" about={`${count(repair.worlds_compared, "combination")} of undos and repairs were compared. Belief is shared among those that bring the number close.`}>
      <table className="w-full text-base">
        <thead><tr className="border-b border-line text-left text-xs text-faint"><th scope="col" className="py-2 pr-3 pl-4 font-medium">On the copy</th><th scope="col" className="px-3 py-2 text-right font-medium">The report says</th><th scope="col" className="w-2/5 py-2 pr-4 pl-3 font-medium">Belief</th></tr></thead>
        <tbody>{repair.explanations.map((e, i) => <tr key={i} className="border-b border-line last:border-0"><th scope="row" className="py-2 pr-3 pl-4 text-left font-normal">{sentence(nameWorld(incident, e.undone))}</th><td className={cn("num px-3 py-2 text-right", agrees(e.total, truth) && "font-medium text-green")}>{e.total === null ? "does not build" : amount(e.total)}</td><td className="py-2 pr-4 pl-3"><span className="flex items-center gap-3"><span aria-hidden className="h-1.5 flex-1 rounded-sm bg-sunk"><span className="block h-full rounded-sm bg-[var(--chart-other)]" style={{ width: `${100 * e.belief}%` }} /></span><span className="num w-16 text-right text-sm">{believed(e.belief)}</span></span></td></tr>)}</tbody>
      </table>
    </Panel>
  );
}
