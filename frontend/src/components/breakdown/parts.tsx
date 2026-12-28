import { useMemo, useState } from "react";
import { Button } from "@/components/ui/button";
import { Chip, type Tone } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { type Box, PART_STATE, isOff, partsMap } from "@/lib/breakdown";
import { TALL, WIDE } from "@/lib/graph";
import { cn } from "@/lib/cn";
import { count } from "@/lib/words";
import type { Breakdown, Part, PartState } from "@/types/api";

const TONE: Record<PartState, Tone> = { failed: "red", abnormal: "amber", skipped: "amber", ok: "green", unknown: "neutral" };
const EDGE: Record<PartState, string> = { failed: "stroke-red", abnormal: "stroke-amber", skipped: "stroke-amber", ok: "stroke-edge", unknown: "stroke-edge" };
const LINKS: Record<Breakdown["links_are"], string> = {
  stated: "The links between them were stated in the evidence.", assumed: "No file states how they are linked. The links are assumed from names and times.", unknown: "The links are the ones the evidence shows. It doesn't say whether that is all.",
};
const cut = (text: string, most: number): string => (text.length > most ? `${text.slice(0, most - 1)}…` : text);

function One({ box, chosen, onChoose }: { box: Box; chosen: boolean; onChoose: () => void }) {
  return (
    <g transform={`translate(${box.x} ${box.y})`} role="button" tabIndex={0} aria-pressed={chosen} aria-label={`${box.id}: ${PART_STATE[box.state]}`} onClick={onChoose} onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); onChoose(); } }} className="cursor-pointer">
      <rect width={WIDE} height={TALL} rx={6} strokeWidth={chosen ? 2 : 1} strokeDasharray={box.state === "unknown" ? "4 3" : undefined} className={cn("fill-raised", chosen ? "stroke-cyan" : EDGE[box.state])} />
      <text x={12} y={23} className="fill-ink font-mono text-xs">{cut(box.id, 23)}</text>
      <text x={12} y={42} className="fill-soft text-xs">{cut(`${box.kind}, ${PART_STATE[box.state].toLowerCase()}`, 28)}</text>
    </g>
  );
}

export function PartsPanel({ found }: { found: Breakdown }) {
  const [all, setAll] = useState(false), [chosen, setChosen] = useState<string | null>(null), map = useMemo(() => partsMap(found, all), [found, all]);
  const off = found.parts.filter(isOff), part = found.parts.find((p) => p.id === chosen), listed: Part[] = part ? [part] : off;
  if (!found.parts.length) return null;
  return (
    <Panel flush title="Parts" about={`${count(found.parts.length, "part")} of the platform appear in the evidence${off.length ? `, ${off.length} not as usual` : ""}. ${found.links.length ? LINKS[found.links_are] : "Nothing in it says how they are linked."}`}
      aside={(map.hidden > 0 || all) && <Button onClick={() => setAll(!all)}>{all ? "Show what matters" : `Show ${map.hidden} more`}</Button>}>
      {map.boxes.length > 0 && (
        <div className="scroll-thin overflow-auto p-4">
          <svg width={map.width + 2} height={map.height + 2} viewBox={`-1 -1 ${map.width + 2} ${map.height + 2}`} role="group" aria-label="Parts and how they are linked">
            {map.lines.map((l) => <path key={l.id} d={l.path} fill="none" strokeWidth={l.hot ? 1.75 : 1} strokeDasharray={l.back ? "3 4" : undefined} className={l.hot ? "stroke-amber" : "stroke-edge"} />)}
            {map.boxes.map((b) => <One key={b.id} box={b} chosen={b.id === chosen} onChoose={() => setChosen(b.id === chosen ? null : b.id)} />)}
          </svg>
        </div>
      )}
      {map.alone.length > 0 && <div className={cn("px-4 py-3", map.boxes.length > 0 && "border-t border-line")}>{map.boxes.length > 0 && <p className="mb-2 text-sm text-soft">Not linked to anything in the evidence</p>}<ul className="flex flex-wrap gap-1.5">{map.alone.slice(0, 80).map((p) => <li key={p.id}><button type="button" aria-pressed={p.id === chosen} onClick={() => setChosen(p.id === chosen ? null : p.id)}><Chip tone={TONE[p.state]} className={cn("font-mono", p.id === chosen && "outline outline-cyan")}>{p.id}</Chip></button></li>)}</ul></div>}
      {listed.length > 0 && (
        <ul aria-label={part ? "Chosen part" : "Parts not as usual"} className="scroll-thin max-h-72 divide-y divide-line overflow-y-auto border-t border-line">
          {listed.map((p) => <li key={p.id} className="flex flex-wrap items-baseline gap-x-3 gap-y-1 px-4 py-2.5"><span className="font-mono text-sm">{p.id}</span><Chip tone={TONE[p.state]}>{PART_STATE[p.state]}</Chip>{p.why && <span className="min-w-0 basis-full text-sm break-words text-soft">{p.why}</span>}</li>)}
        </ul>
      )}
    </Panel>
  );
}
