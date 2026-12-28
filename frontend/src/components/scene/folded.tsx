import { memo, useMemo } from "react";
import { type Eye, ISO, type Mesh, SHAPES, type Shape, drawn } from "@/lib/lowpoly";
import { cn } from "@/lib/cn";

// A body of folded paper as SVG paths, around the point 0, 0. A thin line of its own colour closes the seams between two facets.
export function Paths({ mesh, eye = ISO, scale }: { mesh: Mesh; eye?: Eye; scale: number }) {
  return drawn(mesh, eye, scale).map((p, i) => <path key={i} d={p.d} fill={p.fill} stroke={p.fill} strokeWidth={0.6} strokeLinejoin="round" />);
}

// The shape a page is known by. It says nothing that the words beside it don't say.
export const Folded = memo(function Folded({ shape, className }: { shape: Shape; className?: string }) {
  const mesh = useMemo(() => SHAPES[shape](), [shape]);
  return <svg viewBox="-40 -40 80 80" className={cn("size-14 shrink-0", className)} aria-hidden><ellipse cx={0} cy={31} rx={27} ry={5} className="fill-shade" /><Paths mesh={mesh} scale={25} /></svg>;
});
