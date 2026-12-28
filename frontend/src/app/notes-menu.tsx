import { Bell } from "lucide-react";
import { Popover } from "radix-ui";
import { useState } from "react";
import { Link } from "react-router";
import { client, useNotes } from "@/hooks/queries";
import { cn } from "@/lib/cn";
import { badge } from "@/lib/desk";
import { ago, count } from "@/lib/words";
import { api } from "@/services/api";

// Notes about incidents one owns or wrote about. Opening the list marks them as read; what was new stays marked until it closes.
export function NotesMenu() {
  const { data } = useNotes(), [open, setOpen] = useState(false), [fresh, setFresh] = useState<number[]>([]), unread = data?.unread ?? 0, notes = data?.notes ?? [];
  const change = (now: boolean) => {
    setOpen(now);
    const newest = notes[0]?.id;
    if (!now) { setFresh([]); return; }
    setFresh(notes.filter((n) => !n.read_at).map((n) => n.id));
    if (unread && newest) api.notesSeen(newest).then((seen) => client.setQueryData(["notes"], seen), () => undefined);
  };
  return (
    <Popover.Root open={open} onOpenChange={change}>
      <Popover.Trigger aria-label={unread ? `Notes, ${count(unread, "new one")}` : "Notes, nothing new"} className="relative grid size-8.5 place-items-center rounded-md text-soft hover:bg-raised hover:text-ink"><Bell className="size-4" aria-hidden />{unread > 0 && <span aria-hidden className="num absolute top-0.5 right-0.5 rounded-full bg-cyan px-1 text-[0.65rem] leading-4 font-semibold text-bg">{badge(unread)}</span>}</Popover.Trigger>
      <Popover.Portal>
        <Popover.Content align="end" sideOffset={6} className="arrives z-50 w-84 max-w-[calc(100vw-1.5rem)] rounded-lg border border-edge bg-panel shadow-[0_16px_48px_rgb(0_0_0/0.45)]">
          <p className="border-b border-line px-3.5 py-2.5 font-medium">What happened to your incidents</p>
          {notes.length ? <ul className="scroll-thin max-h-96 divide-y divide-line overflow-y-auto">{notes.map((n) => (
            <li key={n.id}><Link to={`/incidents/${encodeURIComponent(n.incident_id)}`} onClick={() => change(false)} className={cn("block border-l-2 px-3 py-2.5 hover:bg-raised/60", fresh.includes(n.id) ? "border-cyan" : "border-transparent")}><span className="block">{n.text}</span><span className="block truncate text-xs text-faint"><span className="font-mono">{n.number}</span>, {ago(n.at)}</span></Link></li>
          ))}</ul> : <p className="px-3.5 py-4 text-sm text-soft">Nothing yet. You hear of an incident when it is given to you, or when somebody writes about, decides or investigates again one that you own.</p>}
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
