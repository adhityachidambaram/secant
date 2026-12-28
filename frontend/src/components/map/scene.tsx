import { Minus, Plus, RotateCcw } from "lucide-react";
import { Suspense, lazy, useEffect, useRef, useState } from "react";
import { Paths } from "@/components/scene/folded";
import { Safe } from "@/components/scene/safe";
import { can3d } from "@/components/scene/universe";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import { ISO, moved, seen } from "@/lib/lowpoly";
import { type Health, type Spot, building, lamp, lineOf } from "@/lib/map";
import type { View } from "./map-3d";

const Live = lazy(() => import("./map-3d"));
export const LIGHT: Record<Health, string> = { well: "bg-green", odd: "bg-amber", silent: "bg-violet", waits: "bg-faint" };

// The map itself. The names are ordinary buttons on top of it, so it works with a keyboard, with a screen reader, and where there is no 3D.
export function MapScene({ spots, wide, tall, chosen, reached, onChoose }: { spots: Spot[]; wide: number; tall: number; chosen: number | null; reached: number[]; onChoose: (id: number) => void }) {
  const frame = useRef<HTMLDivElement>(null), [size, setSize] = useState<[number, number]>([0, 0]), [live, setLive] = useState(false), [zoom, setZoom] = useState(1), labels = useRef(new Map<number, HTMLElement>()), view = useRef<View>({ yaw: ISO.yaw, wish: ISO.yaw, hold: null });
  useEffect(() => {
    const at = frame.current;
    if (!at) return;
    const watch = new ResizeObserver(([e]) => e && setSize([Math.round(e.contentRect.width), Math.round(e.contentRect.height)])), still = matchMedia("(prefers-reduced-motion: reduce)"), choose = () => setLive(!still.matches && can3d());
    watch.observe(at);
    choose();
    still.addEventListener("change", choose);
    return () => { watch.disconnect(); still.removeEventListener("change", choose); };
  }, []);
  const [w, h] = size, scale = Math.max(14, Math.min(w / wide, h / tall, 96)) * zoom, flat = <Flat spots={spots} w={w} h={h} scale={scale} chosen={chosen} reached={reached} />, small = scale < 34;
  return (
    <div ref={frame} className="relative h-[clamp(20rem,58vh,38rem)] overflow-hidden">
      {w > 0 && (live ? <Safe instead={flat} onFail={() => setLive(false)}><Suspense fallback={flat}><Live spots={spots} scale={scale} chosen={chosen} reached={reached} labels={labels.current} onChoose={onChoose} view={view} onLost={() => setLive(false)} /></Suspense></Safe> : flat)}
      <ul aria-label="Servers on the map">
        {spots.map((x) => { const p = seen([x.at[0], -0.22, x.at[2]], ISO), quiet = chosen !== null && x.id !== chosen && !reached.includes(x.id); return (
          <li key={x.id} ref={(el) => { if (el) labels.current.set(x.id, el); else labels.current.delete(x.id); }} className="absolute top-0 left-0 w-0" style={{ transform: `translate(${w / 2 + p.x * scale}px, ${h / 2 - p.up * scale + 0.5 * scale}px)` }}>
            <button type="button" aria-pressed={x.id === chosen} onClick={() => onChoose(x.id)} className={cn("island absolute flex w-max max-w-36 -translate-x-1/2 flex-col items-center rounded-md px-1.5 py-0.5 text-center leading-tight transition-opacity", quiet && "opacity-55")}>
              <span className="flex max-w-32 items-center gap-1.5"><span aria-hidden className={cn("size-1.5 shrink-0 rounded-full", LIGHT[x.health])} /><span className="truncate font-mono text-xs font-semibold">{x.asset.name}</span></span>
              <span className={cn("text-xs text-soft", small && "sr-only")}>{x.says}{reached.includes(x.id) && <span className="sr-only">, can be reached by a fault in the chosen one</span>}</span>
            </button>
          </li>
        ); })}
      </ul>
      <div className="absolute right-3 bottom-3 flex gap-1.5">
        <Button size="icon" aria-label="Closer" disabled={zoom >= 2.2} onClick={() => setZoom((z) => Math.min(2.2, z * 1.25))}><Plus /></Button>
        <Button size="icon" aria-label="Farther away" disabled={zoom <= 0.6} onClick={() => setZoom((z) => Math.max(0.6, z / 1.25))}><Minus /></Button>
        <Button size="icon" aria-label="As at first" onClick={() => { setZoom(1); view.current.wish = ISO.yaw; }}><RotateCcw /></Button>
      </div>
    </div>
  );
}

function Flat({ spots, w, h, scale, chosen, reached }: { spots: Spot[]; w: number; h: number; scale: number; chosen: number | null; reached: number[] }) {
  const at = (v: [number, number, number]) => { const p = seen(v, ISO); return [p.x * scale, -p.up * scale] as const; }, hit = (id: number) => id === chosen || reached.includes(id);
  const lines = spots.flatMap((x) => x.asset.uses.flatMap((u) => { const to = spots.find((s) => s.id === u); return to ? [{ key: `${x.id}-${u}`, ...lineOf(x.at, to.at), hot: chosen !== null && hit(x.id) && hit(u) }] : []; }));
  return (
    <svg viewBox={`${-w / 2} ${-h / 2} ${w} ${h}`} className="absolute inset-0 size-full" aria-hidden>
      <defs><marker id="needs" viewBox="0 0 8 8" refX="6" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M1 1L7 4L1 7Z" fill="context-stroke" /></marker></defs>
      {lines.map((l) => { const [x1, y1] = at(l.from), [x2, y2] = at(l.to); return <line key={l.key} x1={x1} y1={y1} x2={x2} y2={y2} strokeWidth={l.hot ? 2.5 : 1.5} markerEnd="url(#needs)" className={l.hot ? "stroke-amber" : "stroke-edge"} />; })}
      {spots.toSorted((a, b) => seen(a.at, ISO).near - seen(b.at, ISO).near).map((x) => { const [cx, cy] = at([x.at[0], -0.2, x.at[2]]), top = lamp(x.health); return (
        <g key={x.id}>{hit(x.id) && <ellipse cx={cx} cy={cy} rx={scale * 1.02} ry={scale * 0.55} fill="none" strokeWidth={2.5} className={x.id === chosen ? "stroke-cyan" : "stroke-amber"} />}<Paths mesh={moved(building(x.asset.kind, x.health), x.at)} scale={scale} />{top && <Paths mesh={moved(top, [x.at[0], 1.35, x.at[2]])} scale={scale} />}</g>
      ); })}
    </svg>
  );
}
