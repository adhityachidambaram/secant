import { Suspense, lazy, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router";
import { cn } from "@/lib/cn";
import { ISO, ball, gem, island, moved, seen } from "@/lib/lowpoly";
import type { Beacon, Island } from "@/lib/universe";
import { Safe } from "./safe";
import { Paths } from "./folded";

const Live = lazy(() => import("./universe-3d"));
export const LIT: Record<Beacon, string> = { waits: "bg-amber", works: "bg-violet", well: "bg-green", off: "bg-amber", none: "bg-faint" };
export const BEACON_PAPER = { waits: "orange", works: "lavender", well: "mint", off: "orange", none: "ice" } as const;
export const CORE = 1.15, HIGH = 0.55, FLOAT = 1.25;

export const can3d = (): boolean => { try { const c = document.createElement("canvas"); return Boolean(window.WebGL2RenderingContext && c.getContext("webgl2")); } catch { return false; } };
// How many pixels one step of the scene takes, so that every island and its label stay inside.
export const scaleFor = (wide: number, tall: number): number => Math.max(18, Math.min(wide / 17.2, tall / 6.2));

// The core and what stands around it. Drawn flat at first and wherever there is no 3D or somebody wants things to stand still; the turning scene replaces it once it is loaded.
export function Universe({ islands, works, className }: { islands: Island[]; works: boolean; className?: string }) {
  const frame = useRef<HTMLDivElement>(null), [size, setSize] = useState<[number, number]>([0, 0]), [live, setLive] = useState(false), labels = useRef(new Map<string, HTMLElement>());
  useEffect(() => {
    const at = frame.current;
    if (!at) return;
    const watch = new ResizeObserver(([e]) => e && setSize([Math.round(e.contentRect.width), Math.round(e.contentRect.height)])), still = matchMedia("(prefers-reduced-motion: reduce)");
    watch.observe(at);
    const choose = () => setLive(!still.matches && can3d());
    choose();
    still.addEventListener("change", choose);
    return () => { watch.disconnect(); still.removeEventListener("change", choose); };
  }, []);
  const [wide, tall] = size, small = wide < 720, shown = useMemo(() => (small ? [] : islands), [small, islands]), scale = small ? Math.min(wide, tall) / 4.2 : scaleFor(wide, tall), flat = <Flat islands={shown} wide={wide} tall={tall} scale={scale} />;
  return (
    <div ref={frame} className={cn("relative overflow-hidden", className)}>
      {wide > 0 && (live ? <Safe instead={flat} onFail={() => setLive(false)}><Suspense fallback={flat}><Live islands={shown} scale={scale} works={works} labels={labels.current} onLost={() => setLive(false)} /></Suspense></Safe> : flat)}
      <ul aria-label="What is connected here">
        {shown.map((x) => {
          const p = seen([x.at[0], -0.3, x.at[2]], ISO);
          return (
            <li key={x.id} ref={(el) => { if (el) labels.current.set(x.id, el); else labels.current.delete(x.id); }} className="absolute top-0 left-0 w-0" style={{ transform: `translate(${wide / 2 + p.x * scale}px, ${tall / 2 - p.up * scale + 0.52 * scale}px)` }}>
              <Link to={x.to} className="island absolute flex w-max max-w-44 -translate-x-1/2 flex-col items-center rounded-md px-2 py-0.5 text-center leading-tight">
                <span className="max-w-40 truncate text-sm font-semibold">{x.name}</span>
                <span className="flex items-center gap-1.5 text-xs text-soft"><span aria-hidden className={cn("size-1.5 rounded-full", LIT[x.beacon])} />{x.says}</span>
              </Link>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

// The line that cuts the core twice, and one line from the core to every island.
export function Flat({ islands, wide, tall, scale }: { islands: Island[]; wide: number; tall: number; scale: number }) {
  const at = (v: [number, number, number]) => { const p = seen(v, ISO); return [(p.x * scale).toFixed(1), (-p.up * scale).toFixed(1)] as const; }, [x1, y1] = at([-1.75, HIGH - 0.95, 0.4]), [x2, y2] = at([1.75, HIGH + 1.25, -0.4]), [fx, fy] = at([0, -0.3, 0]);
  const order = islands.map((x, i) => ({ x, i, near: seen(x.at, ISO).near })).sort((a, b) => a.near - b.near), piece = ({ x, i }: { x: Island; i: number }) => <g key={x.id}><Paths mesh={moved(island(i), x.at)} scale={scale} /><Paths mesh={gem(0.15, 0.22, BEACON_PAPER[x.beacon], [x.at[0], FLOAT, x.at[2]])} scale={scale} /></g>;
  return (
    <svg viewBox={`${-wide / 2} ${-tall / 2} ${wide} ${tall}`} className="absolute inset-0 size-full" aria-hidden>
      {islands.map((x) => { const [a, b] = at([x.at[0], -0.15, x.at[2]]); return <line key={x.id} x1={fx} y1={fy} x2={a} y2={b} strokeWidth={1.5} strokeDasharray="2 5" strokeLinecap="round" className="stroke-edge" />; })}
      {order.filter((o) => o.near < 0).map(piece)}
      <ellipse cx={fx} cy={fy} rx={scale * 0.95} ry={scale * 0.42} className="fill-shade" />
      <line x1={x1} y1={y1} x2={x2} y2={y2} strokeWidth={Math.max(2, scale / 16)} strokeLinecap="round" className="stroke-cyan" />
      <g opacity={0.93}><Paths mesh={moved(ball(CORE), [0, HIGH, 0])} scale={scale} /></g>
      {order.filter((o) => o.near >= 0).map(piece)}
    </svg>
  );
}
