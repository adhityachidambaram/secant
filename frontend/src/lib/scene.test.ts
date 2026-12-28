import { advance, createRoot, extend } from "@react-three/fiber";
import { createElement } from "react";
import { MemoryRouter } from "react-router";
import type { OrthographicCamera, Scene } from "three";
import * as THREE from "three";
import { expect, it } from "vitest";
import { World } from "../components/scene/universe-3d.tsx";
import { ISO, seen } from "./lowpoly.ts";
import { islands } from "./universe.ts";
import type { Run } from "../types/api.ts";

// The scene is really built and moved on, only without a graphics card: a stand-in takes the pictures and throws them away.
it("builds the scene, moves it, and keeps every label under its island", async () => {
  (globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = false;
  const seenBy: { scene?: Scene; camera?: OrthographicCamera; shots: number } = { shots: 0 }, canvas = { style: {}, addEventListener() {}, removeEventListener() {}, width: 1200, height: 400, clientWidth: 1200, clientHeight: 400 } as unknown as HTMLCanvasElement;
  const gl = { domElement: canvas, xr: { enabled: false, addEventListener() {}, removeEventListener() {}, setAnimationLoop() {} }, shadowMap: {}, setPixelRatio() {}, setSize() {}, dispose() {}, forceContextLoss() {}, renderLists: { dispose() {} }, render(scene: Scene, camera: OrthographicCamera) { seenBy.scene = scene; seenBy.camera = camera; seenBy.shots++; } };
  const run: Run = { id: 1, kind: "check", project: "Kaveri", incident_id: null, day: null, state: "running", message: null, created_at: "2026-12-28T03:00:00Z", finished_at: null };
  const all = islands([{ id: 1, name: "Kaveri", added_at: "", last_run: null }], [run], []), labels = new Map(all.map((x) => [x.id, { style: { transform: "" } } as unknown as HTMLElement])), turn = { current: { yaw: ISO.yaw, wish: ISO.yaw + 0.5, hold: 5 } }, scale = 60;
  extend(THREE as never);
  const root = createRoot(canvas);
  await root.configure({ gl: gl as never, orthographic: true, frameloop: "never", size: { width: 1200, height: 400, top: 0, left: 0 }, camera: { zoom: scale, near: 0.1, far: 60, position: [0, 20 * Math.sin(ISO.pitch), 20 * Math.cos(ISO.pitch)] }, onCreated: ({ camera }) => camera.lookAt(0, 0, 0) });
  const store = root.render(createElement(MemoryRouter, null, createElement(World, { islands: all, scale, works: true, labels, turn })));
  for (let i = 0; i < 200 && !store.getState().scene.children.length; i++) await new Promise((r) => setTimeout(r, 5));
  for (let i = 1; i <= 30; i++) advance(i / 30);
  const { scene, camera } = seenBy;
  if (!scene || !camera) throw new Error("no picture was taken");
  expect(seenBy.shots).toBeGreaterThanOrEqual(30);
  expect(turn.current.yaw).toBeGreaterThan(ISO.yaw + 0.3);
  scene.updateMatrixWorld(true);
  camera.updateMatrixWorld(true);
  const world = scene.children[0];
  for (const x of all) {
    const p = (world?.localToWorld(new THREE.Vector3(x.at[0], -0.3, x.at[2])) ?? new THREE.Vector3()).project(camera), s = seen([x.at[0], -0.3, x.at[2]], { yaw: turn.current.yaw, pitch: ISO.pitch });
    expect(p.x * 600).toBeCloseTo(s.x * scale, 1);
    expect(p.y * 200).toBeCloseTo(s.up * scale, 1);
    expect(labels.get(x.id)?.style.transform).toBe(`translate(${(600 + s.x * scale).toFixed(1)}px, ${(200 - s.up * scale + 0.52 * scale).toFixed(1)}px)`);
  }
  let bodies = 0;
  scene.traverse((o) => { if ("isMesh" in o) bodies++; });
  expect(bodies).toBeGreaterThan(all.length * 3);
  root.unmount();
});
