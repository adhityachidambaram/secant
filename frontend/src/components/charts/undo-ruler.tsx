import { type Experiment, type Truth, offText } from "@/lib/incident";
import { amount } from "@/lib/words";
import { cn } from "@/lib/cn";

interface Props { rows: Experiment[]; truth: Truth; selected?: string; onSelect?: (key: string) => void; className?: string }

const COLUMNS = "grid grid-cols-[minmax(0,1fr)_7.5rem] sm:grid-cols-[minmax(11rem,36%)_minmax(0,1fr)_9rem] items-stretch";

// Each row is the report rebuilt on the copy with one thing taken out. The line runs from the reported number to where it lands; the cause is the row that reaches the ledger.
export function UndoRuler({ rows, truth, selected, onSelect, className }: Props) {
  const start = rows.find((r) => r.kind === "reported")?.total ?? null, seen = [...rows.map((r) => r.total), truth.value].filter((v): v is number => v !== null);
  const low = Math.min(...seen), high = Math.max(...seen), room = (high - low || Math.abs(high) || 1) * 0.08, x = (v: number) => (100 * (v - low + room)) / (high - low + 2 * room), at = (v: number) => `${x(v).toFixed(2)}%`;
  const word = truth.known ? "Ledger" : "Usual level", crowded = start !== null && truth.value !== null && Math.abs(x(start) - x(truth.value)) < 34;
  const anchor = (v: number, other: number | null) => (x(v) > 82 ? "end" : x(v) < 18 ? "start" : crowded && other !== null ? (v < other ? "end" : "start") : "middle");
  return (
    <div className={className}>
      <div className={cn(COLUMNS, "text-xs text-faint")} aria-hidden>
        <span className="self-end pb-1.5">On the read-only copy</span>
        <svg className="hidden h-9 w-full overflow-visible sm:block">
          {start !== null && <text x={at(start)} y={crowded ? 11 : 24} textAnchor={anchor(start, truth.value)} className="num fill-soft text-xs">Reported {amount(start)}</text>}
          {truth.value !== null && <><text x={at(truth.value)} y={24} textAnchor={anchor(truth.value, start)} className="num fill-green text-xs font-semibold">{word} {amount(truth.value)}</text><line x1={at(truth.value)} x2={at(truth.value)} y1={29} y2="100%" className="stroke-green" strokeWidth={1.5} /></>}
        </svg>
        <span className="self-end pb-1.5 text-right">The report says</span>
      </div>
      <ol className="border-t border-line">
        {rows.map((r, i) => {
          const chosen = selected === r.key, Tag = onSelect ? "button" : "div", tone = r.cause ? (r.agrees || !truth.known ? "text-green" : "text-violet") : r.kind === "reported" ? "text-cyan" : "text-faint";
          return (
            <li key={r.key} className="border-b border-line last:border-0">
              <Tag {...(onSelect && { type: "button" as const, onClick: () => onSelect(r.key), "aria-pressed": chosen })} className={cn(COLUMNS, "w-full text-left", onSelect && "hover:bg-raised/60", chosen && "bg-raised")}>
                <span className="min-w-0 py-2.5 pr-3 pl-2">
                  <span className={cn("block truncate", r.cause ? "font-semibold" : r.kind === "reported" ? "" : "text-soft")}>{r.label}</span>
                  {r.about && <span className="line-clamp-2 text-xs text-faint" title={r.about}>{r.about}</span>}
                </span>
                <span className="relative hidden min-h-13 sm:block"><svg className={cn("absolute inset-0 size-full overflow-visible", tone)} aria-hidden>
                  {truth.value !== null && <line x1={at(truth.value)} x2={at(truth.value)} y1="0" y2="100%" className="stroke-green" strokeWidth={1.5} />}
                  {start !== null && <line x1={at(start)} x2={at(start)} y1={r.kind === "reported" ? "50%" : "0"} y2="100%" className="stroke-edge" strokeWidth={1} strokeDasharray="2 3" />}
                  {r.total !== null && start !== null && r.kind !== "reported" && <line x1={at(start)} x2={at(r.total)} y1="50%" y2="50%" pathLength={1} stroke="currentColor" strokeWidth={r.cause ? 3 : 2} className="draws" style={{ animationDelay: `${i * 90}ms` }} />}
                  {r.total !== null && r.estimate > 0 && <line x1={at(Math.max(r.total * (1 - r.estimate / 100), low - room))} x2={at(Math.min(r.total * (1 + r.estimate / 100), high + room))} y1="50%" y2="50%" stroke="currentColor" strokeWidth={9} opacity={0.22} />}
                  {r.total !== null && <circle cx={at(r.total)} cy="50%" r={r.cause ? 6.5 : 5} fill={r.kind === "reported" ? "var(--panel)" : "currentColor"} stroke={r.kind === "reported" ? "currentColor" : "var(--panel)"} strokeWidth={2} className="lands" style={{ animationDelay: `${r.kind === "reported" ? 0 : i * 90 + 560}ms` }} />}
                </svg></span>
                <span className="num self-center py-2.5 pr-2 text-right">
                  <span className={cn("block", r.cause && "font-semibold")}>{r.total === null ? "" : amount(r.total)}</span>
                  <span className={cn("block text-xs", r.agrees && r.kind !== "reported" ? "font-medium text-green" : "text-faint")}>{offText(r, truth)}</span>
                </span>
              </Tag>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
