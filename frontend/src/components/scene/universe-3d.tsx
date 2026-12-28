import { Canvas, useFrame } from "@react-three/fiber";
import { type RefObject, useEffect, useMemo, useRef } from "react";
import { useNavigate } from "react-router";
import type { Group, Mesh as Body } from "three";
import { ISO, type V, ball, gem, island, seen } from "@/lib/lowpoly";
import { shapeOf } from "@/lib/three-shape";
import type { Island } from "@/lib/universe";
import { BEACON_PAPER, CORE, FLOAT, HIGH } from "./universe";

interface Props { islands: Island[]; scale: number; works: boolean; labels: Map<string, HTMLElement>; onLost: () => void }
export interface Turn { yaw: number; wish: number; hold: number | null }

export function Paper({ of }: { of: Parameters<typeof shapeOf>[0] }) {
  const shape = useMemo(() => shapeOf(of), [of]);
  useEffect(() => () => shape.dispose(), [shape]);
  return <mesh geometry={shape}><meshStandardMaterial vertexColors flatShading roughness={0.82} metalness={0} /></mesh>;
}

function Core({ works }: { works: boolean }) {
  const group = useRef<Group>(null), mesh = useMemo(() => ball(CORE), []), shape = useMemo(() => shapeOf(mesh), [mesh]);
  useEffect(() => () => shape.dispose(), [shape]);
  // It turns quickly while an investigation is under way, and hardly at all when nothing happens.
  useFrame(({ clock }, dt) => { if (group.current) { group.current.rotation.y += Math.min(dt, 0.1) * (works ? 0.9 : 0.12); group.current.position.y = HIGH + Math.sin(clock.elapsedTime * 0.8) * 0.05; } });
  return <group ref={group}><mesh geometry={shape}><meshPhysicalMaterial vertexColors flatShading roughness={0.32} metalness={0} clearcoat={0.5} clearcoatRoughness={0.3} transparent opacity={0.94} /></mesh></group>;
}

// A bar from one point to another. Its length is its y axis.
export function Bar({ from, to, thick, color, opacity = 1 }: { from: V; to: V; thick: number; color: string; opacity?: number }) {
  const body = useRef<Body>(null), [dx, dy, dz] = [to[0] - from[0], to[1] - from[1], to[2] - from[2]], long = Math.hypot(dx, dy, dz);
  return <mesh ref={body} position={[from[0] + dx / 2, from[1] + dy / 2, from[2] + dz / 2]} rotation={[Math.acos(dy / long), Math.atan2(dx, dz), 0, "YXZ"]}><cylinderGeometry args={[thick, thick, long, 6]} /><meshBasicMaterial color={color} transparent={opacity < 1} opacity={opacity} /></mesh>;
}

// While an island is being investigated, small parcels travel from it to the core.
function Parcels({ at }: { at: V }) {
  const group = useRef<Group>(null), mesh = useMemo(() => gem(0.08, 0.1, ["orange", "coral"]), []);
  useFrame(({ clock }) => group.current?.children.forEach((c, i) => { const t = (clock.elapsedTime * 0.45 + i / 3) % 1; c.position.set(at[0] * (1 - t), 0.05 + Math.sin(t * Math.PI) * 0.5, at[2] * (1 - t)); c.visible = t < 0.8; }));
  return <group ref={group}>{[0, 1, 2].map((i) => <group key={i}><Paper of={mesh} /></group>)}</group>;
}

function Place({ x, i }: { x: Island; i: number }) {
  const go = useNavigate(), group = useRef<Group>(null), over = useRef(false), town = useMemo(() => island(i), [i]), light = useMemo(() => gem(0.15, 0.22, BEACON_PAPER[x.beacon]), [x.beacon]), beacon = useRef<Group>(null);
  useFrame(({ clock }, dt) => {
    if (group.current) group.current.position.y += ((over.current ? 0.16 : 0) - group.current.position.y) * Math.min(1, dt * 9);
    if (beacon.current) { beacon.current.rotation.y = clock.elapsedTime * 0.6; beacon.current.position.y = FLOAT + Math.sin(clock.elapsedTime * 1.4 + i) * 0.04; }
  });
  const point = (on: boolean) => { over.current = on; document.body.style.cursor = on ? "pointer" : ""; };
  useEffect(() => () => { document.body.style.cursor = ""; }, []);
  return (
    <group position={[x.at[0], 0, x.at[2]]}>
      <group ref={group} onPointerOver={(e) => { e.stopPropagation(); point(true); }} onPointerOut={() => point(false)} onClick={(e) => { e.stopPropagation(); if (e.delta < 6) void go(x.to); }}><Paper of={town} /><group ref={beacon}><Paper of={light} /></group></group>
    </group>
  );
}

export function World({ islands, scale, works, labels, turn }: Omit<Props, "onLost"> & { turn: RefObject<Turn> }) {
  const world = useRef<Group>(null);
  // The labels are ordinary links on the page. They are put where the plan without perspective sees their island.
  useFrame(({ size }, dt) => {
    const t = turn.current;
    t.yaw += (t.wish - t.yaw) * Math.min(1, dt * 8);
    if (t.hold === null) t.wish += (ISO.yaw - t.wish) * Math.min(1, dt * 0.8);
    if (world.current) world.current.rotation.y = t.yaw;
    for (const x of islands) {
      const label = labels.get(x.id), p = seen([x.at[0], -0.3, x.at[2]], { yaw: t.yaw, pitch: ISO.pitch });
      if (label) label.style.transform = `translate(${(size.width / 2 + p.x * scale).toFixed(1)}px, ${(size.height / 2 - p.up * scale + 0.52 * scale).toFixed(1)}px)`;
    }
  });
  return (
    <group ref={world} rotation={[0, ISO.yaw, 0]}>
      <Core works={works} />
      <Bar from={[-1.75, HIGH - 0.95, 0.4]} to={[1.75, HIGH + 1.25, -0.4]} thick={0.035} color="#3fd3cf" />
      {islands.map((x, i) => <group key={x.id}><Bar from={[0, -0.2, 0]} to={[x.at[0], -0.2, x.at[2]]} thick={0.014} color="#7fb3c4" opacity={0.55} /><Place x={x} i={i} />{x.beacon === "works" && <Parcels at={x.at} />}</group>)}
    </group>
  );
}

const FAR = 20;
export default function Universe3d({ onLost, ...world }: Props) {
  const turn = useRef<Turn>({ yaw: ISO.yaw, wish: ISO.yaw, hold: null }), { scale } = world;
  return (
    <div className="absolute inset-0 cursor-grab touch-pan-y active:cursor-grabbing" aria-hidden
      onPointerDown={(e) => { turn.current.hold = e.clientX; }} onPointerUp={() => { turn.current.hold = null; }} onPointerLeave={() => { turn.current.hold = null; }}
      onPointerMove={(e) => { const t = turn.current; if (t.hold !== null) { t.wish = Math.max(ISO.yaw - 1.1, Math.min(ISO.yaw + 1.1, t.wish + (e.clientX - t.hold) / 160)); t.hold = e.clientX; } }}>
      <Canvas orthographic flat dpr={[1, 2]} camera={{ zoom: scale, near: 0.1, far: 60, position: [0, FAR * Math.sin(ISO.pitch), FAR * Math.cos(ISO.pitch)] }} gl={{ alpha: true, antialias: true, powerPreference: "low-power" }}
        onCreated={({ gl, camera }) => { camera.lookAt(0, 0, 0); gl.domElement.addEventListener("webglcontextlost", onLost, { once: true }); }}>
        <Zoom scale={scale} />
        <ambientLight intensity={1.7} />
        <directionalLight position={[-4.5, 8, 5]} intensity={2.1} />
        <World {...world} turn={turn} />
      </Canvas>
    </div>
  );
}

export function Zoom({ scale }: { scale: number }) {
  useFrame(({ camera }) => { if (camera.zoom !== scale) { camera.zoom = scale; camera.updateProjectionMatrix(); } });
  return null;
}
