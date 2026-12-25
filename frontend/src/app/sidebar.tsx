import { Lock, PanelLeftClose, PanelLeftOpen } from "lucide-react";
import { NavLink } from "react-router";
import { Tip } from "@/components/ui/tip";
import { useIncidents, useMeNow } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { useConsole } from "@/stores/console";
import { Logo } from "./logo";
import { DECIDE, MANAGE, type NavGroup, type NavItem, OPERATE, PROOF, investigate } from "./nav";

function Item({ item, narrow, badge, onGo }: { item: NavItem; narrow: boolean; badge?: number; onGo?: () => void }) {
  const link = (
    <NavLink to={item.to} end={item.end} onClick={onGo} aria-label={narrow ? item.label : undefined}
      className={({ isActive }) => cn("relative flex h-8.5 items-center gap-2.5 rounded-md border border-transparent text-base", narrow ? "justify-center px-0" : "px-2.5", isActive ? "border-edge bg-raised font-medium text-ink [&>svg]:text-cyan" : "text-soft hover:bg-raised/60 hover:text-ink")}>
      <item.icon className="size-4 shrink-0" aria-hidden />
      {!narrow && <span className="truncate">{item.label}</span>}
      {badge ? <span className={cn("num rounded-sm bg-amber/15 px-1.5 text-xs font-semibold text-amber", narrow ? "absolute -top-1 -right-0.5" : "ml-auto")}><span className="sr-only">waiting: </span>{badge}</span> : null}
    </NavLink>
  );
  return <li>{narrow ? <Tip side="right" tip={<><strong className="block font-medium">{item.label}</strong><span className="text-soft">{item.about}</span></>}>{link}</Tip> : link}</li>;
}

// The incident pages always belong to one incident: the one chosen last, or else the newest that waits for a decision.
export function useSelected(): string | null {
  const selected = useConsole((s) => s.selected), { data } = useIncidents();
  if (selected) return selected;
  return (data?.find((i) => i.status === "waiting") ?? data?.[0])?.id ?? null;
}

export function Sidebar({ onGo, wide }: { onGo?: () => void; wide?: boolean }) {
  const me = useMeNow(), { narrow: folded, setNarrow } = useConsole(), narrow = folded && !wide, { data } = useIncidents(), selected = useSelected(), waiting = data?.filter((i) => i.status === "waiting").length ?? 0;
  const groups: NavGroup[] = [OPERATE, ...(selected ? [investigate(selected)] : []), DECIDE, PROOF, ...(me.may.includes("manage") ? [MANAGE] : [])];
  return (
    <div className="flex h-full flex-col">
      <NavLink to="/" onClick={onGo} className={cn("flex h-13 shrink-0 items-center gap-2.5 border-b border-line", narrow ? "justify-center" : "px-4")}><Logo className="size-6.5" />{narrow ? <span className="sr-only">Secant</span> : <span className="wide text-xl font-semibold">Secant</span>}</NavLink>
      <nav aria-label="Pages" className="scroll-thin flex-1 space-y-4 overflow-y-auto p-3">
        {groups.map((g) => (
          <div key={g.title ?? "operate"}>
            {g.title && (narrow ? <hr className="mb-3 border-line" /> : <p className="mb-1 truncate px-2.5 text-xs text-faint">{g.title}{g.title === "Selected incident" && <span className="block truncate font-mono text-soft" title={selected ?? undefined}>{selected}</span>}</p>)}
            <ul className="space-y-0.5">{g.items.map((item) => <Item key={item.label} item={item} narrow={narrow} onGo={onGo} badge={item.to === "/approvals" ? waiting : undefined} />)}</ul>
          </div>
        ))}
      </nav>
      <div className="border-t border-line p-3">
        {narrow
          ? <Tip side="right" tip="Secant only reads. People carry out repairs."><span tabIndex={0} className="mx-auto mb-2 grid size-7 place-items-center text-green"><Lock className="size-4" aria-label="Read-only" /></span></Tip>
          : <p className="mb-2 flex items-start gap-2 px-1 text-xs text-soft"><Lock className="mt-0.5 size-3.5 shrink-0 text-green" aria-hidden />Secant only reads the platform. People carry out repairs.</p>}
        {!wide && <button type="button" onClick={() => setNarrow(!narrow)} aria-label={narrow ? "Widen the sidebar" : "Narrow the sidebar"} className={cn("flex h-7.5 items-center gap-2 rounded-md text-xs text-faint hover:bg-raised hover:text-ink", narrow ? "w-full justify-center" : "px-1.5")}>{narrow ? <PanelLeftOpen className="size-4" aria-hidden /> : <><PanelLeftClose className="size-4" aria-hidden />Narrow</>}</button>}
      </div>
    </div>
  );
}
