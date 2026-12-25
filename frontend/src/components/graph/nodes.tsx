import { type EdgeProps, Handle, type NodeProps, Position, type Edge, type Node } from "@xyflow/react";
import { Cloud, Database, FileBarChart, GitCommitHorizontal, type LucideIcon, Table2, Workflow } from "lucide-react";
import { cn } from "@/lib/cn";
import { type CausalEdge, type CausalNode, type EdgeKind, type Mark, type NodeKind, TALL, WIDE } from "@/lib/graph";
import { sentence } from "@/lib/words";

export const KIND: Record<NodeKind, [string, LucideIcon]> = { source: ["Source table", Database], table: ["Table", Table2], job: ["Pipeline step", Workflow], report: ["Report", FileBarChart], change: ["Change", GitCommitHorizontal], shared: ["Shared service", Cloud] };
const LOOK: Record<Mark, string> = { root: "border-red bg-red/12", abnormal: "border-amber/70 bg-amber/8", hit: "border-amber/40 bg-panel", ok: "border-edge bg-panel", unknown: "border-dashed border-edge bg-panel" };
const INK: Record<Mark, string> = { root: "text-red", abnormal: "text-amber", hit: "text-amber", ok: "text-cyan", unknown: "text-faint" };

export type BoxNode = Node<{ item: CausalNode; dim: boolean }, "box">;
export function Box({ data: { item, dim }, selected }: NodeProps<BoxNode>) {
  const [, Icon] = KIND[item.kind], asked = item.kind === "change" || item.kind === "shared";
  return (
    <div style={{ width: WIDE, height: TALL }} className={cn("flex items-center gap-2 rounded-md border px-2 text-left transition-opacity", LOOK[item.mark], asked && item.mark !== "root" && "border-violet/50 bg-violet/6", selected && "ring-2 ring-cyan", dim && "opacity-45")}>
      <Handle type="target" position={Position.Left} isConnectable={false} /><Handle type="source" position={Position.Right} isConnectable={false} />
      <Icon className={cn("size-4 shrink-0", INK[item.mark], asked && item.mark !== "root" && "text-violet")} aria-hidden />
      <span className="min-w-0"><span className="block truncate text-[0.95rem] leading-tight font-medium" title={item.title}>{item.title}</span><span className="mt-0.5 block truncate text-[0.82rem] leading-tight text-soft" title={item.note}>{sentence(item.note)}</span></span>
    </div>
  );
}

export type PathEdge = Edge<{ item: CausalEdge; dim: boolean }, "path">;
const STROKE: Record<EdgeKind, string> = { feeds: "var(--edge)", changed: "var(--violet)", explains: "var(--violet)", uses: "var(--violet)" };
export function Path({ id, data }: EdgeProps<PathEdge>) {
  if (!data) return null;
  const { item, dim } = data, color = item.hot ? (item.kind === "feeds" ? "var(--amber)" : "var(--red)") : STROKE[item.kind];
  return (
    <g className={cn("transition-opacity", dim && "opacity-25")}>
      <path id={id} d={item.path} fill="none" stroke={color} strokeWidth={item.hot ? 2 : 1.4} strokeDasharray={item.kind === "feeds" ? undefined : "5 4"} markerEnd={`url(#tip-${item.hot ? (item.kind === "feeds" ? "amber" : "red") : item.kind === "feeds" ? "edge" : "violet"})`} />
    </g>
  );
}

export const Tips = () => (
  <svg className="absolute size-0" aria-hidden><defs>{(["edge", "amber", "red", "violet"] as const).map((c) => <marker key={c} id={`tip-${c}`} viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0.5 0.8 7 4 0.5 7.2Z" fill={`var(--${c})`} /></marker>)}</defs></svg>
);

const Line = ({ color, dashed, wide }: { color: string; dashed?: boolean; wide?: boolean }) => <svg width="26" height="8" aria-hidden><line x1="1" x2="25" y1="4" y2="4" stroke={color} strokeWidth={wide ? 2 : 1.4} strokeDasharray={dashed ? "5 4" : undefined} /></svg>;
const Square = ({ mark, violet }: { mark: Mark; violet?: boolean }) => <span aria-hidden className={cn("inline-block h-3 w-4.5 rounded-sm border", violet ? "border-violet/50 bg-violet/6" : LOOK[mark])} />;
export const GraphLegend = () => (
  <ul className="flex flex-wrap items-center gap-x-5 gap-y-1.5 text-xs text-soft [&>li]:flex [&>li]:items-center [&>li]:gap-1.5">
    <li><Square mark="root" />Where the fault entered</li><li><Square mark="abnormal" />Unusual that day</li><li><Square mark="ok" />Nothing unusual</li><li><Square mark="unknown" />Not measured</li><li><Square mark="ok" violet />Suspect</li>
    <li><Line color="var(--edge)" />Feeds</li><li><Line color="var(--amber)" wide />Carried the damage</li><li><Line color="var(--violet)" dashed />Changed, or explains</li><li><Line color="var(--red)" dashed wide />The cause</li>
  </ul>
);
