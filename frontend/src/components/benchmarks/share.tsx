import type { ReactNode } from "react";
import { cn } from "@/lib/cn";
import { amount, percent } from "@/lib/words";

const COLOR = { ledger: "var(--chart-ledger)", plain: "var(--chart-other)", public: "var(--chart-report)" };
export type Hue = keyof typeof COLOR;

// One share as a bar from 0 to 100%. The range is the 95% interval, the notch a second measurement of the same row.
export function ShareBar({ right, n, hue, range, notch, notchWord }: { right: number; n: number; hue: Hue; range?: [number, number]; notch?: number; notchWord?: string }) {
  const at = n ? (100 * right) / n : 0;
  return (
    <span role="img" aria-label={`${percent(at / 100)}${notch === undefined ? "" : `, ${notchWord} ${percent(notch)}`}`} className="relative block h-3 min-w-24 rounded-sm bg-sunk">
      <span className="absolute inset-y-0 left-0 rounded-sm" style={{ width: `${at}%`, background: COLOR[hue] }} />
      {range && <span className="absolute top-1/2 h-px -translate-y-1/2 bg-ink before:absolute before:-top-1 before:left-0 before:h-2 before:w-px before:bg-ink after:absolute after:-top-1 after:right-0 after:h-2 after:w-px after:bg-ink" style={{ left: `${100 * range[0]}%`, width: `${100 * (range[1] - range[0])}%` }} />}
      {notch !== undefined && <span className="absolute -inset-y-0.5 w-0.5 bg-ink" style={{ left: `calc(${100 * notch}% - 1px)` }} />}
    </span>
  );
}

export const Of = ({ right, n, className }: { right: number; n: number; className?: string }) => <span className={cn("num whitespace-nowrap", className)}><strong className="font-semibold">{amount(right)}</strong> <span className="text-soft">of {amount(n)}</span></span>;

export function ShareTable({ head, rows, hue, last }: { head: [string, string, string]; hue: Hue; last?: string; rows: { key: string; name: string; note?: string; right: number; n: number; notch?: number; end?: ReactNode; strong?: boolean }[] }) {
  return (
    <table className="w-full text-base">
      <thead><tr className="border-b border-line text-left text-xs text-faint"><th scope="col" className="py-2 pr-3 pl-4 font-medium">{head[0]}</th><th scope="col" className={cn("px-3 py-2 font-medium", last ? "w-1/4" : "w-2/5")}>{head[1]}</th><th scope="col" className={cn("py-2 text-right font-medium", last ? "px-3" : "pr-4 pl-3")}>{head[2]}</th>{last && <th scope="col" className="py-2 pr-4 pl-3 text-right font-medium">{last}</th>}</tr></thead>
      <tbody>
        {rows.map((r) => (
          <tr key={r.key} className="border-b border-line last:border-0">
            <th scope="row" className={cn("py-2 pr-3 pl-4 text-left leading-snug", r.strong ? "font-semibold" : "font-normal")}>{r.name}{r.note && <span className="block text-xs font-normal text-faint">{r.note}</span>}</th>
            <td className="px-3 py-2"><ShareBar right={r.right} n={r.n} hue={hue} notch={r.notch} notchWord="without a ledger" /></td>
            <td className={cn("py-2 text-right text-sm", last ? "px-3" : "pr-4 pl-3")}><Of right={r.right} n={r.n} /></td>
            {last && <td className="num py-2 pr-4 pl-3 text-right text-sm">{r.end}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
