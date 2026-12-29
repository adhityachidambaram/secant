import { ChevronRight } from "lucide-react";
import { Fragment, useState } from "react";
import { Button } from "@/components/ui/button";
import { Tip } from "@/components/ui/tip";
import { cn } from "@/lib/cn";
import type { Suspect } from "@/lib/incident";
import { OUTCOME, TESTS, chance, count, sentence } from "@/lib/words";
import { Cite } from "./evidence-context";
import { OutcomeLegend, OutcomeMark, SuspectChip } from "./marks";
import type { standing } from "@/lib/words";

type Row = Pick<Suspect, "id" | "label" | "about" | "tests" | "reasons" | "p" | "evidence" | "why" | "explained_by"> & { verdict: Suspect["verdict"] | null };
interface Props { rows: Row[]; answer?: Parameters<typeof standing>[2]; cites?: boolean; shown?: number }

// Every suspect went through the same tests. One failed test is enough to rule somebody out.
export function TestMatrix({ rows, answer, cites = true, shown = 6 }: Props) {
  const [all, setAll] = useState(false), [open, setOpen] = useState<string | null>(null);
  const columns = Object.keys(TESTS).filter((t) => rows.some((r) => r.tests[t])), weighed = rows.some((r) => r.p !== null), visible = all ? rows : rows.slice(0, shown), explained = rows.some((r) => Object.keys(r.reasons).length > 0);
  return (
    <div>
      <div className="scroll-thin overflow-x-auto">
        <table className="w-full min-w-150 text-sm">
          <thead>
            <tr className="border-b border-line text-left text-xs text-faint">
              <th scope="col" className="py-2 pr-3 pl-4 font-medium">Suspect</th>
              {columns.map((t) => <th key={t} scope="col" className="px-1.5 py-2 text-center font-medium"><Tip tip={TESTS[t]?.[1]}><span tabIndex={0} className="cursor-help whitespace-nowrap underline decoration-edge decoration-dotted underline-offset-3">{TESTS[t]?.[0]}</span></Tip></th>)}
              <th scope="col" className="px-3 py-2 font-medium">Finding</th>
              {weighed && <th scope="col" className="py-2 pr-4 text-right font-medium"><Tip tip="Learned from incidents that were built with a known cause. It decides nothing."><span tabIndex={0} className="cursor-help underline decoration-edge decoration-dotted underline-offset-3">Chance</span></Tip></th>}
            </tr>
          </thead>
          <tbody>
            {visible.map((r) => {
              const cause = r.id === answer?.root || answer?.causes?.includes(r.id), quiet = !cause && (r.verdict === "CLEARED" || r.verdict === "SYMPTOM" || r.verdict === "NOT_TESTABLE"), isOpen = open === r.id;
              const name = <span className="min-w-0"><span className={cn("block font-medium", quiet && "text-soft")}>{r.label}</span>{r.about && <span className="line-clamp-1 text-xs text-faint">{r.about}</span>}</span>;
              return (
                <Fragment key={r.id}>
                  <tr className={cn("border-b border-line align-middle", cause && "bg-red/6", isOpen && "border-transparent")}>
                    <th scope="row" className="max-w-88 py-2 pr-3 pl-4 text-left font-normal">
                      {explained ? <button type="button" aria-expanded={isOpen} onClick={() => setOpen(isOpen ? null : r.id)} className="flex w-full items-start gap-1.5 text-left"><ChevronRight className={cn("mt-1 size-3.5 shrink-0 text-faint transition-transform", isOpen && "rotate-90")} aria-hidden />{name}</button> : name}
                    </th>
                    {columns.map((t) => {
                      const outcome = r.tests[t];
                      return (
                        <td key={t} className="px-1.5 py-2 text-center">
                          {outcome && <Tip tip={<><strong className="block font-medium">{TESTS[t]?.[1]}</strong><span className="text-soft">{sentence(OUTCOME[outcome])}{r.reasons[t] && `. ${sentence(r.reasons[t])}`}</span></>}><span tabIndex={0} role="img" aria-label={`${TESTS[t]?.[0]}: ${OUTCOME[outcome]}`} className="inline-grid size-6 place-items-center"><OutcomeMark outcome={outcome} /></span></Tip>}
                        </td>
                      );
                    })}
                    <td className="px-3 py-2"><SuspectChip id={r.id} verdict={r.verdict} answer={answer} /></td>
                    {weighed && <td className="num py-2 pr-4 text-right text-soft">{r.p === null ? "" : chance(r.p)}</td>}
                  </tr>
                  {isOpen && (
                    <tr className="border-b border-line">
                      <td colSpan={columns.length + 2 + Number(weighed)} className="px-4 pt-1 pb-4">
                        <dl className="ml-5 grid gap-x-6 gap-y-1.5 border-l border-edge pl-4 sm:grid-cols-[minmax(12rem,19rem)_1fr]">
                          {r.why && <><dt className="text-soft">In short</dt><dd>{r.why}</dd></>}
                          {Object.entries(r.reasons).map(([t, why]) => { const outcome = r.tests[t]; return <Fragment key={t}><dt className="flex items-center gap-2 text-soft">{outcome && <OutcomeMark outcome={outcome} />}{TESTS[t]?.[1] ?? t}</dt><dd>{sentence(why)}</dd></Fragment>; })}
                          {cites && r.evidence && <><dt className="text-soft">Record</dt><dd><Cite id={r.evidence} /></dd></>}
                        </dl>
                      </td>
                    </tr>
                  )}
                </Fragment>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
        <OutcomeLegend />
        {rows.length > shown && <Button variant="ghost" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${count(rows.length - shown, "more suspect")}`}</Button>}
      </div>
    </div>
  );
}
