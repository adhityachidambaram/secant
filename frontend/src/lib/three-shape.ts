import { BufferAttribute, BufferGeometry, Color } from "three";
import { type Mesh, PAPER } from "./lowpoly.ts";

// The same facets for the graphics card: every face split into triangles of its own, so each stays flat and keeps its colour. A sheet gets a back.
export function shapeOf(mesh: Mesh): BufferGeometry {
  const places: number[] = [], colors: number[] = [], color = new Color();
  for (const f of mesh) {
    color.set(PAPER[f.hue]);
    for (const points of f.open ? [f.points, f.points.toReversed()] : [f.points]) for (let i = 1; i + 1 < points.length; i++) for (const p of [points[0], points[i], points[i + 1]]) if (p) { places.push(...p); colors.push(color.r, color.g, color.b); }
  }
  const shape = new BufferGeometry();
  shape.setAttribute("position", new BufferAttribute(new Float32Array(places), 3));
  shape.setAttribute("color", new BufferAttribute(new Float32Array(colors), 3));
  shape.computeVertexNormals();
  return shape;
}
