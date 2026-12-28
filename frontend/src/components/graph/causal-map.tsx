import { ReactFlow, ReactFlowProvider, useReactFlow } from "@xyflow/react";
import { Maximize, ZoomIn, ZoomOut } from "lucide-react";
import { type ReactNode, useEffect, useMemo } from "react";
import { Button } from "@/components/ui/button";
import { type CausalGraph, TALL, WIDE, reach } from "@/lib/graph";
import { Box, type BoxNode, Path, type PathEdge, Tips } from "./nodes";

const nodeTypes = { box: Box }, edgeTypes = { path: Path }, SPOKEN = { "node.a11yDescription.default": "Press enter to see what is known about this box. Nothing here can be moved or removed.", "edge.a11yDescription.default": "What one box hands to another." }, FIT = { padding: "22px", maxZoom: 1.1 } as const;
interface Props { graph: CausalGraph; selected: string | null; onSelect: (id: string | null) => void; children: ReactNode }

export function CausalMap({ graph, selected, onSelect, children }: Props) {
  return (
    <ReactFlowProvider>
      <div className="relative max-h-[62dvh] min-h-72 w-full" style={{ aspectRatio: `${Math.max(graph.width + 60, 1000)} / ${graph.height + 60}` }}><Canvas graph={graph} selected={selected} onSelect={onSelect} /></div>
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2 border-t border-line px-4 py-2.5"><div className="min-w-0 flex-1 basis-80">{children}</div><Zoom /></div>
    </ReactFlowProvider>
  );
}

function Zoom() {
  const flow = useReactFlow();
  return (
    <div className="flex gap-1">
      <Button size="icon" aria-label="Zoom in" onClick={() => void flow.zoomIn({ duration: 150 })}><ZoomIn /></Button><Button size="icon" aria-label="Zoom out" onClick={() => void flow.zoomOut({ duration: 150 })}><ZoomOut /></Button><Button size="icon" aria-label="Show the whole graph" onClick={() => void flow.fitView({ ...FIT, duration: 200 })}><Maximize /></Button>
    </div>
  );
}

// Choosing a box keeps everything it was built from, and everything built from it, in the light.
function Canvas({ graph, selected, onSelect }: Omit<Props, "children">) {
  const flow = useReactFlow(), lit = useMemo(() => (selected && graph.nodes.some((n) => n.id === selected) ? reach(graph.edges, selected) : null), [graph, selected]);
  const nodes = useMemo<BoxNode[]>(() => graph.nodes.map((item) => ({ id: item.id, type: "box", position: { x: item.x, y: item.y }, width: WIDE, height: TALL, selected: item.id === selected, data: { item, dim: lit !== null && !lit.has(item.id) }, ariaLabel: `${item.title}: ${item.note}`, draggable: false, connectable: false })), [graph, selected, lit]);
  const edges = useMemo<PathEdge[]>(() => graph.edges.map((item) => ({ id: item.id, type: "path", source: item.from, target: item.to, data: { item, dim: lit !== null && !(lit.has(item.from) && lit.has(item.to)) }, focusable: false, selectable: false })), [graph, lit]);
  useEffect(() => {
    const fit = () => void flow.fitView(FIT), late = setTimeout(fit, 40);
    window.addEventListener("resize", fit);
    return () => { clearTimeout(late); window.removeEventListener("resize", fit); };
  }, [flow, graph.width, graph.height]); // a step in time leaves the view where it is
  return (
    <>
      <Tips />
      <ReactFlow ariaLabelConfig={SPOKEN} nodes={nodes} edges={edges} nodeTypes={nodeTypes} edgeTypes={edgeTypes} onNodeClick={(_, n) => onSelect(n.id === selected ? null : n.id)} onPaneClick={() => onSelect(null)} onNodesChange={(changes) => { for (const c of changes) if (c.type === "select" && c.selected && c.id !== selected) onSelect(c.id); }}
        nodesDraggable={false} nodesConnectable={false} edgesFocusable={false} zoomOnScroll={false} panOnScroll={false} preventScrolling={false} minZoom={0.3} maxZoom={1.8} fitView fitViewOptions={FIT} />
    </>
  );
}
