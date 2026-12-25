import { StatusDot } from "@/components/investigation/marks";
import { cn } from "@/lib/cn";
import { STATUS, ago, finding, inShort } from "@/lib/words";
import type { IncidentLine } from "@/types/api";

interface Group { title: string; none: string; incidents: IncidentLine[] }
interface Props { label: string; groups: Group[]; selected: string | null; onSelect: (id: string) => void }

export function IncidentRail({ label, groups, selected, onSelect }: Props) {
  return (
    <nav aria-label={label} className="panel scroll-thin min-w-0 max-xl:max-h-72 overflow-y-auto xl:sticky xl:top-18 xl:max-h-[calc(100dvh-5.5rem)]">
      {groups.map((g) => (
        <section key={g.title} className="border-b border-line last:border-0">
          <h2 className="flex items-baseline justify-between px-3 pt-3 pb-1.5 text-sm font-medium text-soft"><span>{g.title}</span><span className="num text-faint">{g.incidents.length}</span></h2>
          {!g.incidents.length ? <p className="px-3 pb-3 text-sm text-faint">{g.none}</p> : (
            <ul className="p-1.5 pt-0">
              {g.incidents.map((i) => (
                <li key={i.id}><button type="button" aria-current={i.id === selected ? "true" : undefined} onClick={() => onSelect(i.id)} className={cn("grid w-full grid-cols-[0.5rem_1fr] gap-x-2.5 rounded-md px-2 py-2 text-left hover:bg-raised/60", i.id === selected && "bg-raised shadow-[inset_0_0_0_1px_var(--edge)]")}>
                  <StatusDot status={i.status} className="mt-1.5" />
                  <span className="min-w-0"><span className="line-clamp-2 text-sm leading-snug">{inShort(i.headline)}</span><span className="num mt-0.5 block truncate text-xs text-faint">{i.status === "waiting" ? `${finding(i.verdict, i.band)}, ${ago(i.opened_at)}` : `${STATUS[i.status]}, ${ago(i.updated_at)}`}</span></span>
                </button></li>
              ))}
            </ul>
          )}
        </section>
      ))}
    </nav>
  );
}
