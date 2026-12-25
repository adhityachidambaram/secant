import { useState } from "react";
import { amount, brief, count, day, percent } from "@/lib/words";
import type { TableDay } from "@/types/api";

type Measure = "rows" | "mean" | "dup_share";
const NAME: Record<Measure, string> = { rows: "Rows a day", mean: "Average value", dup_share: "Repeated rows" };
const odd: Record<Measure, RegExp> = { rows: /\brows?\b(?!.*repeated)/i, mean: /\baverage\b/i, dup_share: /repeated|duplicate/i };
const say = (m: Measure, v: number): string => (m === "dup_share" ? percent(v) : m === "rows" ? count(v, "row") : amount(v));

// What was measured about one table, night after night. The last night is the one under investigation.
export function History({ days, why, bad }: { days: TableDay[]; why: string; bad: boolean }) {
  const measures = (Object.keys(NAME) as Measure[]).filter((m) => days.filter((d) => d[m] !== null).length > 1 && !(m === "dup_share" && days.every((d) => !d[m])));
  return <div className="space-y-3">{measures.map((m) => <Bars key={m} measure={m} days={days} bad={bad && odd[m].test(why)} />)}</div>;
}

function Bars({ measure, days, bad }: { measure: Measure; days: TableDay[]; bad: boolean }) {
  const [over, setOver] = useState<TableDay | null>(null), high = Math.max(...days.map((d) => d[measure] ?? 0), 1e-9), last = days.at(-1), shown = over ?? last;
  return (
    <figure onMouseLeave={() => setOver(null)}>
      <figcaption className="flex items-baseline justify-between text-sm"><span className="text-soft">{NAME[measure]}</span>{shown && <span className="num">{shown[measure] === null ? "none" : say(measure, shown[measure] ?? 0)} <span className="text-xs text-faint">{day(shown.day, false)}</span></span>}</figcaption>
      <div role="img" aria-label={`${NAME[measure]} from ${day(days[0]?.day)} to ${day(last?.day)}, highest ${brief(high)}`} className="mt-1 flex h-11 items-end gap-0.5 border-b border-edge">
        {days.map((d) => <span key={d.day} onMouseEnter={() => setOver(d)} className="flex h-full flex-1 items-end"><span style={{ height: `${Math.max(2, (100 * (d[measure] ?? 0)) / high)}%`, background: d === last && bad ? "var(--amber)" : d === shown ? "var(--cyan)" : "var(--chart-report)", opacity: d === last || d === shown ? 1 : 0.5 }} className="w-full rounded-t-[2px]" /></span>)}
      </div>
    </figure>
  );
}
