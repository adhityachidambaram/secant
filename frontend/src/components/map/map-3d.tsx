import { Canvas, useFrame } from "@react-three/fiber";
import { type RefObject, useEffect, useMemo, useRef } from "react";
import type { Group } from "three";
import { Bar, Paper, Zoom } from "@/components/scene/universe-3d";
import { ISO, cone, gem, seen } from "@/lib/lowpoly";
import { type Spot, building, lamp, lineOf } from "@/lib/map";

export interface MapProps { spots: Spot[]; scale: number; chosen: number | null; reached: number[]; labels: Map<number, HTMLElement>; onChoose: (id: number) => void }
export interface View { yaw: number; wish: number; hold: number | null }
const FAR = 24;

function House({ x, chosen, reached, onChoose }: { x: Spot; chosen: boolean; reached: boolean; onChoose: (id: number) => void }) {
  const group = useRef<Group>(null), light = useRef<Group>(null), over = useRef(false), house = useMemo(() => building(x.asset.kind, x.health), [x.asset.kind, x.health]), top = useMemo(() => lamp(x.health), [x.health]);
  useFrame(({ clock }, dt) => {
    if (group.current) group.current.position.y += ((chosen ? 0.22 : over.current ? 0.12 : 0) - group.current.position.y) * Math.min(1, dt * 9);
    if (light.current) { light.current.rotation.y = clock.elapsedTime; light.current.position.y = 1.35 + Math.sin(clock.elapsedTime * 2) * 0.05; }
  });
  const point = (on: boolean) => { over.current = on; document.body.style.cursor = on ? "pointer" : ""; };
  useEffect(() => () => { document.body.style.cursor = ""; }, []);
  return (
    <group position={x.at}>
      <group ref={group} onPointerOver={(e) => { e.stopPropagation(); point(true); }} onPointerOut={() => point(false)} onClick={(e) => { e.stopPropagation(); if (e.delta < 6) onChoose(x.id); }}>
        <Paper of={house} />
        {top && <group ref={light}><Paper of={top} /></group>}
      </group>
      {(chosen || reached) && <mesh position={[0, -0.2, 0]} rotation={[-Math.PI / 2, 0, 0]}><ringGeometry args={[0.95, 1.06, 6]} /><meshBasicMaterial color={chosen ? "#3fd3cf" : "#ff8e78"} /></mesh>}
    </group>
  );
}

// From the one that needs to the one that is needed. Where a fault could travel, a parcel goes the other way.
function Line({ from, to, hot }: { from: Spot; to: Spot; hot: boolean }) {
  const l = useMemo(() => lineOf(from.at, to.at), [from.at, to.at]), tip = useMemo(() => cone(4, 0.1, 0.24, hot ? "coral" : "cyan"), [hot]), parcel = useMemo(() => gem(0.09, 0.12, ["coral", "orange"]), []), way = useRef<Group>(null);
  useFrame(({ clock }) => { const t = (clock.elapsedTime * 0.5) % 1; way.current?.position.set(l.to[0] + (l.from[0] - l.to[0]) * t, 0.08, l.to[2] + (l.from[2] - l.to[2]) * t); });
  return <><Bar from={l.from} to={l.to} thick={hot ? 0.03 : 0.018} color={hot ? "#ff8e78" : "#7fb3c4"} opacity={hot ? 0.95 : 0.6} /><group position={l.arrow} rotation={[Math.PI / 2, l.turn, 0, "YXZ"]}><Paper of={tip} /></group>{hot && <group ref={way}><Paper of={parcel} /></group>}</>;
}

export function MapWorld({ spots, scale, chosen, reached, labels, onChoose, view }: MapProps & { view: RefObject<View> }) {
  const world = useRef<Group>(null), hit = (id: number) => id === chosen || reached.includes(id);
  useFrame(({ size }, dt) => {
    const v = view.current;
    v.yaw += (v.wish - v.yaw) * Math.min(1, dt * 8);
    if (world.current) world.current.rotation.y = v.yaw;
    for (const x of spots) {
      const label = labels.get(x.id), p = seen([x.at[0], -0.22, x.at[2]], { yaw: v.yaw, pitch: ISO.pitch });
      if (label) label.style.transform = `translate(${(size.width / 2 + p.x * scale).toFixed(1)}px, ${(size.height / 2 - p.up * scale + 0.5 * scale).toFixed(1)}px)`;
    }
  });
  return (
    <group ref={world} rotation={[0, ISO.yaw, 0]}>
      {spots.flatMap((x) => x.asset.uses.flatMap((u) => { const to = spots.find((s) => s.id === u); return to ? [<Line key={`${x.id}-${u}`} from={x} to={to} hot={chosen !== null && hit(x.id) && hit(u)} />] : []; }))}
      {spots.map((x) => <House key={x.id} x={x} chosen={x.id === chosen} reached={reached.includes(x.id)} onChoose={onChoose} />)}
    </group>
  );
}

export default function Map3d({ onLost, view, ...world }: MapProps & { onLost: () => void; view: RefObject<View> }) {
  return (
    <div className="absolute inset-0 cursor-grab touch-pan-y active:cursor-grabbing" aria-hidden onPointerDown={(e) => { view.current.hold = e.clientX; }} onPointerUp={() => { view.current.hold = null; }} onPointerLeave={() => { view.current.hold = null; }}
      onPointerMove={(e) => { const v = view.current; if (v.hold !== null) { v.wish += (e.clientX - v.hold) / 160; v.hold = e.clientX; } }}>
      <Canvas orthographic flat dpr={[1, 2]} camera={{ zoom: world.scale, near: 0.1, far: 80, position: [0, FAR * Math.sin(ISO.pitch), FAR * Math.cos(ISO.pitch)] }} gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}
        onCreated={({ gl, camera }) => { camera.lookAt(0, 0, 0); gl.domElement.addEventListener("webglcontextlost", onLost, { once: true }); }}>
        <Zoom scale={world.scale} />
        <ambientLight intensity={1.7} />
        <directionalLight position={[-4.5, 8, 5]} intensity={2.1} />
        <MapWorld {...world} view={view} />
      </Canvas>
    </div>
  );
}
