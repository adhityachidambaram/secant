import { Check, ChevronsUpDown } from "lucide-react";
import { Popover } from "radix-ui";
import { useState } from "react";
import { useLocation, useNavigate } from "react-router";
import { StatusDot } from "@/components/investigation/marks";
import { Input } from "@/components/ui/field";
import { useIncidents } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { STATUS, day, inShort } from "@/lib/words";
import { useConsole } from "@/stores/console";
import { useSelected } from "./sidebar";

// Changes the incident under every incident page and stays on the same kind of page.
export function IncidentSwitcher() {
  const { data = [] } = useIncidents(), selected = useSelected(), select = useConsole((s) => s.select), [open, setOpen] = useState(false), [query, setQuery] = useState(""), go = useNavigate(), { pathname } = useLocation();
  const current = data.find((i) => i.id === selected), words = query.toLowerCase().split(/\s+/).filter(Boolean), found = data.filter((i) => words.every((w) => `${i.id} ${i.headline} ${i.project} ${i.day}`.toLowerCase().includes(w)));
  if (!current) return null;
  const choose = (id: string) => {
    const part = pathname.match(/^\/incidents\/[^/]+(\/.*)?$/), page = pathname.match(/^\/(remediation|approvals)$/);
    select(id);
    setOpen(false);
    void go(page ? `${pathname}?incident=${encodeURIComponent(id)}` : `/incidents/${encodeURIComponent(id)}${part?.[1] ?? ""}`);
  };
  return (
    <Popover.Root open={open} onOpenChange={(o) => { setOpen(o); setQuery(""); }}>
      <Popover.Trigger className="flex h-8.5 min-w-0 max-w-100 items-center gap-2 rounded-md border border-edge bg-sunk px-2.5 text-left text-sm hover:border-faint" aria-label={`Selected incident: ${inShort(current.headline)}. Choose another`}>
        <StatusDot status={current.status} /><span className="min-w-0 truncate">{inShort(current.headline)}</span><ChevronsUpDown className="ml-auto size-3.5 shrink-0 text-faint" aria-hidden />
      </Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="start" sideOffset={6} collisionPadding={10} className="arrives z-50 flex max-h-[70dvh] w-[min(34rem,94vw)] flex-col rounded-lg border border-edge bg-panel shadow-[0_16px_48px_rgb(0_0_0/0.45)]">
          <div className="border-b border-line p-2"><Input autoFocus value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Find an incident" aria-label="Find an incident" /></div>
          <ul className="scroll-thin min-h-0 flex-1 overflow-y-auto p-1.5">
            {found.slice(0, 60).map((i) => (
              <li key={i.id}><button type="button" onClick={() => choose(i.id)} className={cn("flex w-full items-start gap-2.5 rounded-md px-2.5 py-2 text-left hover:bg-raised focus-visible:bg-raised", i.id === selected && "bg-raised")}>
                <StatusDot status={i.status} className="mt-1.5" /><span className="min-w-0 flex-1"><span className="line-clamp-2 text-base">{inShort(i.headline)}</span><span className="block truncate text-xs text-faint">{day(i.day)}, {STATUS[i.status].toLowerCase()}, <span className="font-mono">{i.id}</span></span></span>
                {i.id === selected && <Check className="mt-1 size-4 text-cyan" aria-label="selected" />}
              </button></li>
            ))}
            {found.length === 0 && <li className="p-3 text-sm text-soft">No incident matches these words.</li>}
          </ul>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
