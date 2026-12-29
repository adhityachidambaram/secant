// Folded-paper shapes as plain numbers. The same shapes are drawn as SVG (small ones, and wherever there is no 3D) and handed to Three.js (the scene of the Command Center).
export type V = [number, number, number];
export const PAPER = { turquoise: "#2ec4bd", cyan: "#58cbe8", coral: "#ff8e78", orange: "#ffb473", lavender: "#b9aef2", mint: "#93e4bf", ice: "#cfeaf5", pink: "#f7a3bd", paper: "#f2f7f8", deep: "#2b5b6b" } as const;
export type Hue = keyof typeof PAPER;
// `open` is a sheet that can be seen from both sides; every other face belongs to a closed body.
export interface Facet { points: V[]; hue: Hue; open?: boolean }
export type Mesh = Facet[];

const sub = (a: V, b: V): V => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a: V, b: V): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit = (a: V): V => { const n = Math.hypot(...a) || 1; return [a[0] / n, a[1] / n, a[2] / n]; };
const middle = (points: V[]): V => { const s = points.reduce<V>((t, p) => [t[0] + p[0], t[1] + p[1], t[2] + p[2]], [0, 0, 0]); return [s[0] / points.length, s[1] / points.length, s[2] / points.length]; };
export function normalOf([a, b, c]: V[]): V {
  if (!a || !b || !c) return [0, 1, 0];
  const p = sub(b, a), q = sub(c, a);
  return unit([p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0]]);
}

// A convex body: every face is turned so that it looks away from the middle, whatever order its corners were written in.
export function solid(corners: V[], faces: number[][], hue: (i: number) => Hue): Mesh {
  const heart = middle(corners);
  return faces.map((f, i) => {
    const points = f.map((n) => corners[n] ?? heart), out = dot(normalOf(points), sub(middle(points), heart)) >= 0;
    return { points: out ? points : points.toReversed(), hue: hue(i) };
  });
}
const always = (h: Hue | Hue[]) => (i: number): Hue => (typeof h === "string" ? h : h[i % h.length] ?? "paper");

// `at` is the middle of the foot of a body.
export function box([w, h, d]: V, hue: Hue | Hue[], [x, y, z]: V = [0, 0, 0]): Mesh {
  const corners: V[] = [];
  for (const j of [0, 1]) for (const [i, k] of [[-1, -1], [1, -1], [1, 1], [-1, 1]] as const) corners.push([x + (i * w) / 2, y + j * h, z + (k * d) / 2]);
  return solid(corners, [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [0, 1, 2, 3]], always(hue));
}
const ring = (n: number, r: number, y: number, [x, , z]: V, turn = 0): V[] => Array.from({ length: n }, (_, i) => { const a = turn + (i * 2 * Math.PI) / n; return [x + r * Math.cos(a), y, z + r * Math.sin(a)]; });
export function prism(n: number, r: number, h: number, hue: Hue | Hue[], at: V = [0, 0, 0], top = r, turn = 0): Mesh {
  const corners = [...ring(n, r, at[1], at, turn), ...ring(n, top, at[1] + h, at, turn)], all = Array.from({ length: n }, (_, i) => i);
  return solid(corners, [all.map((i) => n + i), ...all.map((i) => [i, (i + 1) % n, n + ((i + 1) % n), n + i]), all], always(hue));
}
export function cone(n: number, r: number, h: number, hue: Hue | Hue[], at: V = [0, 0, 0], turn = 0): Mesh {
  const corners: V[] = [...ring(n, r, at[1], at, turn), [at[0], at[1] + h, at[2]]], all = Array.from({ length: n }, (_, i) => i);
  return solid(corners, [...all.map((i) => [i, (i + 1) % n, n]), all], always(hue));
}
export function gem(r: number, tall: number, hue: Hue | Hue[], [x, y, z]: V = [0, 0, 0], n = 4): Mesh {
  const corners: V[] = [...ring(n, r, y, [x, y, z], 0.4), [x, y + tall, z], [x, y - tall, z]], all = Array.from({ length: n }, (_, i) => i);
  return solid(corners, [...all.map((i) => [i, (i + 1) % n, n]), ...all.map((i) => [i, (i + 1) % n, n + 1])], always(hue));
}
const sheet = (hue: Hue, ...points: V[]): Facet => ({ points, hue, open: true });

// A ball of 80 facets: an icosahedron, cut once more. Its colour runs once through the whole palette, by where a facet looks.
export function ball(r: number): Mesh {
  const g = (1 + Math.sqrt(5)) / 2, c: V[] = ([[-1, g, 0], [1, g, 0], [-1, -g, 0], [1, -g, 0], [0, -1, g], [0, 1, g], [0, -1, -g], [0, 1, -g], [g, 0, -1], [g, 0, 1], [-g, 0, -1], [-g, 0, 1]] as V[]).map(unit);
  const faces = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]];
  const run: Hue[] = ["mint", "turquoise", "cyan", "ice", "lavender", "pink", "coral", "orange"], out: Mesh = [];
  for (const [i = 0, j = 0, k = 0] of faces) {
    const [a, b, d] = [c[i], c[j], c[k]] as [V, V, V], half = (p: V, q: V) => unit(middle([p, q])), [ab, bd, da] = [half(a, b), half(b, d), half(d, a)];
    for (const t of [[a, ab, da], [ab, b, bd], [da, bd, d], [ab, bd, da]]) {
      const m = middle(t), around = (Math.atan2(m[2], m[0]) / (2 * Math.PI) + 0.5 + m[1] * 0.18 + 1) % 1;
      out.push({ points: t.map(([x, y, z]): V => [x * r, y * r, z * r]), hue: run[Math.floor(around * run.length) % run.length] ?? "ice" });
    }
  }
  return out;
}

export const moved = (mesh: Mesh, [x, y, z]: V): Mesh => mesh.map((f) => ({ ...f, points: f.points.map(([a, b, c]): V => [a + x, b + y, c + z]) }));

// The three kinds of small landscape an island can carry. They tell islands apart and measure nothing.
const TOWN: ((h: Hue, i: Hue) => Mesh)[] = [
  (h, i) => [...box([0.34, 0.95, 0.34], h, [-0.34, 0, -0.16]), ...box([0.34, 0.6, 0.34], i, [0.12, 0, -0.32]), ...box([0.3, 0.36, 0.3], "paper", [0.36, 0, 0.18]), ...cone(4, 0.2, 0.3, "mint", [-0.24, 0, 0.42])],
  (h, i) => [...prism(6, 0.27, 0.66, h, [-0.32, 0, -0.12]), ...cone(6, 0.27, 0.2, "paper", [-0.32, 0.66, -0.12]), ...prism(6, 0.21, 0.44, i, [0.26, 0, -0.3]), ...cone(6, 0.21, 0.16, "paper", [0.26, 0.44, -0.3]), ...box([0.5, 0.22, 0.3], "ice", [0.22, 0, 0.32])],
  (h, i) => [...box([0.9, 0.34, 0.46], i, [0, 0, -0.18]), ...solid([[-0.45, 0.34, -0.41], [0.45, 0.34, -0.41], [0.45, 0.34, 0.05], [-0.45, 0.34, 0.05], [-0.45, 0.62, -0.18], [0.45, 0.62, -0.18]], [[0, 1, 5, 4], [3, 2, 5, 4], [0, 3, 4], [1, 2, 5]], () => h), ...cone(4, 0.18, 0.34, "mint", [-0.4, 0, 0.42]), ...cone(4, 0.15, 0.26, "mint", [-0.14, 0, 0.5])],
];
const PAIRS: [Hue, Hue][] = [["coral", "orange"], ["turquoise", "ice"], ["pink", "lavender"], ["cyan", "mint"], ["orange", "pink"], ["mint", "cyan"], ["coral", "ice"], ["turquoise", "orange"]];
export function island(i: number): Mesh {
  const [a, b] = PAIRS[i % PAIRS.length] ?? ["coral", "orange"];
  return [...prism(6, 0.72, 0.3, "ice", [0, -0.3, 0], 0.88), ...(TOWN[i % TOWN.length]?.(a, b) ?? [])];
}

// One shape for every page, so a page is known at a glance.
export type Shape = "core" | "crystal" | "plane" | "pieces" | "links" | "sheets" | "twins" | "nut" | "seal" | "steps" | "book" | "people" | "blocks" | "beacon" | "town";
export const SHAPES: Record<Shape, () => Mesh> = {
  core: () => ball(1),
  crystal: () => [...gem(0.62, 1, ["coral", "orange", "pink", "coral"]), ...gem(0.26, 0.42, ["mint", "turquoise"], [0.85, -0.5, 0.3])],
  plane: () => [sheet("ice", [1.2, 0.1, 0], [-0.9, 0.35, -0.95], [-0.7, 0.2, -0.12]), sheet("turquoise", [1.2, 0.1, 0], [-0.7, 0.2, -0.12], [-0.8, -0.45, 0]), sheet("coral", [1.2, 0.1, 0], [-0.8, -0.45, 0], [-0.7, 0.2, 0.12]), sheet("orange", [1.2, 0.1, 0], [-0.7, 0.2, 0.12], [-0.9, 0.35, 0.95])],
  pieces: () => [...box([0.72, 0.72, 0.72], ["turquoise", "cyan", "ice"], [-0.45, -0.75, 0.4]), ...box([0.6, 0.6, 0.6], ["coral", "pink"], [0.55, -0.6, -0.35]), ...box([0.5, 0.5, 0.5], ["orange", "mint"], [-0.15, 0.4, -0.3])],
  links: () => [...box([1.7, 0.07, 0.07], "deep", [0, -0.03, 0]), ...box([0.07, 0.07, 1.2], "deep", [0.1, -0.03, 0.5]), ...gem(0.38, 0.44, ["turquoise", "mint"], [-0.9, 0, 0]), ...gem(0.38, 0.44, ["coral", "orange"], [0.9, 0, 0]), ...gem(0.34, 0.4, ["lavender", "pink"], [0.1, 0, 1.05])],
  sheets: () => [...box([1.5, 0.12, 1.1], "turquoise", [0.1, -0.6, 0.1]), ...box([1.5, 0.12, 1.1], "ice", [-0.05, -0.2, -0.05]), ...box([1.5, 0.12, 1.1], "orange", [0.1, 0.2, 0.05]), ...box([1.5, 0.12, 1.1], "paper", [0, 0.6, 0])],
  twins: () => [...prism(3, 0.62, 1.1, ["coral", "orange", "pink"], [-0.62, -0.6, 0.2]), ...prism(3, 0.62, 1.1, ["ice", "paper", "cyan"], [0.72, -0.6, -0.2])],
  nut: () => [...prism(6, 0.95, 0.5, ["mint", "turquoise", "cyan"], [0, -0.5, 0]), ...prism(6, 0.5, 0.45, ["orange", "coral"], [0, 0, 0], 0.4)],
  seal: () => [...prism(8, 0.95, 0.22, ["orange", "coral", "pink"], [0, -0.6, 0]), ...gem(0.5, 0.6, ["ice", "turquoise", "mint", "cyan"], [0, 0.25, 0])],
  steps: () => [...box([0.42, 0.5, 0.42], "coral", [-0.75, -0.7, 0]), ...box([0.42, 0.9, 0.42], "orange", [-0.25, -0.7, 0]), ...box([0.42, 1.25, 0.42], "mint", [0.25, -0.7, 0]), ...box([0.42, 1.6, 0.42], "turquoise", [0.75, -0.7, 0])],
  book: () => [sheet("ice", [0, -0.4, -0.8], [0, -0.4, 0.8], [1.05, 0.05, 0.8], [1.05, 0.05, -0.8]), sheet("paper", [0, -0.4, -0.8], [0, -0.4, 0.8], [-1.05, 0.05, 0.8], [-1.05, 0.05, -0.8]), sheet("coral", [0, -0.4, -0.8], [0, -0.4, 0.8], [0.7, 0.55, 0.8], [0.7, 0.55, -0.8])],
  people: () => [...cone(5, 0.5, 1, ["turquoise", "cyan"], [-0.5, -0.8, 0.1]), ...gem(0.26, 0.28, ["ice", "paper"], [-0.5, 0.42, 0.1], 5), ...cone(5, 0.44, 0.85, ["coral", "orange"], [0.6, -0.8, -0.2]), ...gem(0.23, 0.25, ["paper", "pink"], [0.6, 0.26, -0.2], 5)],
  blocks: () => [...box([0.5, 0.5, 0.5], "turquoise", [-0.85, -0.3, 0.35]), ...box([0.5, 0.5, 0.5], "mint", [-0.28, -0.3, 0.1]), ...box([0.5, 0.5, 0.5], "orange", [0.28, -0.3, -0.1]), ...box([0.5, 0.5, 0.5], "coral", [0.85, -0.3, -0.35])],
  town: () => [...prism(6, 1.15, 0.2, ["ice", "paper"], [0, -0.85, 0], 1.25), ...prism(8, 0.36, 0.7, ["pink", "lavender"], [-0.5, -0.65, -0.35]), ...box([0.5, 1.15, 0.5], ["turquoise", "cyan"], [0.4, -0.65, -0.25]), ...box([0.4, 0.4, 0.4], ["orange", "coral"], [0, -0.65, 0.5])],
  beacon: () => [...prism(5, 0.6, 1, ["ice", "paper", "cyan"], [0, -0.9, 0], 0.32), ...gem(0.42, 0.5, ["coral", "orange", "pink", "orange"], [0, 0.6, 0])],
};

export interface Eye { yaw: number; pitch: number }
export const ISO: Eye = { yaw: 0.62, pitch: 0.52 };
// Without perspective, like a plan. `up` grows upwards, `near` towards the reader.
export function seen([x, y, z]: V, { yaw, pitch }: Eye): { x: number; up: number; near: number } {
  const z1 = -x * Math.sin(yaw) + z * Math.cos(yaw);
  return { x: x * Math.cos(yaw) + z * Math.sin(yaw), up: y * Math.cos(pitch) - z1 * Math.sin(pitch), near: y * Math.sin(pitch) + z1 * Math.cos(pitch) };
}

// The point on the ground that is seen at this place.
export function ground(x: number, up: number, { yaw, pitch }: Eye): V {
  const z1 = -up / Math.sin(pitch);
  return [x * Math.cos(yaw) - z1 * Math.sin(yaw), 0, x * Math.sin(yaw) + z1 * Math.cos(yaw)];
}

const rgb = (hex: string): V => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)) as V;
export function lit(hue: Hue, light: number): string {
  const from = rgb(PAPER[hue]), to = light > 0.5 ? rgb("#ffffff") : rgb("#0c3140"), share = light > 0.5 ? (light - 0.5) * 0.7 : (0.5 - light) * 0.95;
  return `#${from.map((c, i) => Math.round(c + ((to[i] ?? 0) - c) * Math.min(1, share)).toString(16).padStart(2, "0")).join("")}`;
}

const LIGHT = unit([-0.45, 0.8, 0.5]);
export interface Drawn { d: string; fill: string }
// What the eye sees of a body, the farthest facet first. The light stands still while the body turns.
export function drawn(mesh: Mesh, eye: Eye = ISO, scale = 1): Drawn[] {
  const shown = mesh.flatMap((f) => {
    const corners = f.points.map((p) => seen(p, eye)), flat = corners.map((p): V => [p.x, p.up, p.near]), n = normalOf(flat), away = n[2] <= 1e-6;
    if (away && !f.open) return [];
    const facing: V = away ? [-n[0], -n[1], -n[2]] : n;
    return [{ near: corners.reduce((s, p) => s + p.near, 0) / corners.length, d: `M${corners.map((p) => `${(p.x * scale).toFixed(1)} ${(-p.up * scale).toFixed(1)}`).join("L")}Z`, fill: lit(f.hue, 0.5 + dot(facing, LIGHT) * 0.5) }];
  });
  return shown.sort((a, b) => a.near - b.near).map(({ d, fill }) => ({ d, fill }));
}
