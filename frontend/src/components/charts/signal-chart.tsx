import { CartesianGrid, ComposedChart, Line, ReferenceDot, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { roundTicks } from "@/lib/scale";
import { amount, brief, day, signed } from "@/lib/words";
import type { DayTotal } from "@/types/api";

interface Props { totals: DayTotal[]; word: string; within: number; height?: number; critical?: boolean }

export const offBy = (t: DayTotal): number | null => (t.report === null || t.ledger === null ? null : t.report - t.ledger);

function Reading({ active, payload, word }: { active?: boolean; payload?: readonly { payload?: DayTotal }[]; word: string }) {
  const t = payload?.[0]?.payload;
  if (!active || !t) return null;
  const off = offBy(t);
  return (
    <div className="num rounded-md border border-edge bg-raised px-3 py-2 text-sm shadow-[0_8px_24px_rgb(0_0_0/0.35)]">
      <p className="font-medium">{day(t.day)}</p>
      <p className="text-soft">Report {t.report === null ? "not built" : amount(t.report)}</p>
      <p className="text-soft">{word} {t.ledger === null ? "not known" : amount(t.ledger)}</p>
      {off !== null && <p>{signed(Math.round(off * 100) / 100)}</p>}
    </div>
  );
}

// The ledger is the broad track, the report the thin line that should run inside it. The last day is where they part.
export function SignalChart({ totals, word, within, height = 230, critical }: Props) {
  const known = totals.filter((t) => t.report !== null || t.ledger !== null), last = known.at(-1), off = last ? offBy(last) : null;
  if (known.length < 2 || !last) return <p className="p-4 text-sm text-soft">There is only one day to look at, so there is no line to draw.</p>;
  const apart = last.report === null || (off !== null && Math.abs(off) > within * Math.abs(last.ledger ?? 1)), alarm = critical ? "var(--red)" : "var(--amber)";
  const values = known.flatMap((t) => [t.report, t.ledger]).filter((v): v is number => v !== null), ticks = roundTicks(values);
  return (
    <figure>
      <div style={{ height }}>
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={known} margin={{ top: 12, right: 16, bottom: 0, left: 0 }}>
            <CartesianGrid vertical={false} stroke="var(--line)" />
            <XAxis dataKey="day" tickFormatter={(d: string) => day(d, false)} minTickGap={34} tick={{ fill: "var(--faint)", fontSize: 11 }} tickLine={false} axisLine={{ stroke: "var(--edge)" }} />
            <YAxis domain={[ticks[0] ?? 0, ticks.at(-1) ?? 1]} ticks={ticks} tickFormatter={brief} width={52} tick={{ fill: "var(--faint)", fontSize: 11 }} tickLine={false} axisLine={false} />
            <Tooltip content={<Reading word={word} />} cursor={{ stroke: "var(--edge)" }} isAnimationActive={false} />
            {apart && <ReferenceLine x={last.day} stroke={alarm} strokeDasharray="2 3" />}
            <Line dataKey="ledger" stroke="var(--chart-ledger)" strokeOpacity={0.42} strokeWidth={10} strokeLinecap="round" dot={false} activeDot={false} isAnimationActive={false} />
            <Line dataKey="report" stroke="var(--chart-report)" strokeWidth={2} dot={false} activeDot={{ r: 4, fill: "var(--chart-report)", stroke: "var(--panel)" }} isAnimationActive={false} />
            {last.report !== null && <ReferenceDot x={last.day} y={last.report} r={5.5} fill={apart ? alarm : "var(--chart-report)"} stroke="var(--panel)" strokeWidth={2} />}
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-2 flex flex-wrap items-center gap-x-5 gap-y-1 text-xs text-soft">
        <span className="flex items-center gap-1.5"><svg width="18" height="8" aria-hidden><line x1="1" x2="17" y1="4" y2="4" stroke="var(--chart-report)" strokeWidth="2" /></svg>Report</span>
        <span className="flex items-center gap-1.5"><svg width="18" height="10" aria-hidden><line x1="4" x2="14" y1="5" y2="5" stroke="var(--chart-ledger)" strokeOpacity="0.42" strokeWidth="9" strokeLinecap="round" /></svg>{word}</span>
        {apart && <span className="flex items-center gap-1.5"><svg width="10" height="10" aria-hidden><circle cx="5" cy="5" r="4.5" fill={alarm} /></svg>{last.report === null ? "No report was built" : "Where they part"}</span>}
      </figcaption>
    </figure>
  );
}
