import { ArrowRight, Network } from "lucide-react";
import { Fragment } from "react";
import { Link } from "react-router";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { cn } from "@/lib/cn";
import { causesOf, courtOf, describe } from "@/lib/incident";
import { sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

interface Link_ { key: string; name: string; note: string; tone: "root" | "bad" | "plain" }

// The way from the cause to the number, exactly as the engine walked it.
export function ChainPanel({ incident, className }: { incident: Incident; className?: string }) {
  const court = courtOf(incident), chain = court.causal_chain ?? [], cause = causesOf(incident)[0], nodes = new Map(incident.picture.nodes.map((n) => [n.id, n]));
  if (chain.length < 2) return null;
  const outside = cause && !chain.includes(cause.slice(cause.indexOf(":") + 1)) ? describe(incident, cause) : null;
  const links: Link_[] = [
    ...(outside ? [{ key: outside.id, name: sentence(outside.name), note: outside.summary, tone: "root" as const }] : []),
    ...chain.map((id, i) => { const n = nodes.get(id), bad = n?.state === "abnormal" || n?.state === "failed"; return { key: id, name: id, note: n?.why ?? (n?.root ? "The fault entered here" : n?.hit ? "Built from the damage" : ""), tone: !outside && i === 0 ? "root" as const : bad || n?.root ? "bad" as const : "plain" as const }; }),
  ];
  return (
    <Panel className={className} title="How the fault travelled" aside={<Button asChild><Link to={`/incidents/${encodeURIComponent(incident.id)}/graph`}><Network />Open the Causal Graph</Link></Button>}>
      <ol className="flex flex-col gap-1.5 lg:flex-row lg:items-stretch">
        {links.map((l, i) => (
          <Fragment key={l.key}>
            {i > 0 && <li aria-hidden className="grid shrink-0 place-items-center text-faint max-lg:h-4 max-lg:rotate-90"><ArrowRight className="size-3.5" /></li>}
            <li className={cn("min-w-0 flex-1 rounded-md border px-3 py-2", l.tone === "root" ? "border-red/60 bg-red/8" : l.tone === "bad" ? "border-amber/50 bg-amber/6" : "border-line bg-sunk")}>
              <p className="truncate font-medium" title={l.name}>{l.name}</p><p className="line-clamp-3 text-xs text-soft" title={l.note}>{sentence(l.note)}</p>
            </li>
          </Fragment>
        ))}
      </ol>
    </Panel>
  );
}
