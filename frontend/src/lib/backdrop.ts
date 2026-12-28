// The faceted ground behind every page: a grid of paper folds. The corners are moved by a fixed rule, so it looks the same every time.
import { PAPER } from "./lowpoly.ts";

const nudge = (i: number, j: number, k: number): number => { const x = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return x - Math.floor(x) - 0.5; };
const ROW = [PAPER.turquoise, PAPER.cyan, PAPER.ice, PAPER.mint, PAPER.orange, PAPER.coral, PAPER.pink];
export interface Fold { points: string; fill: string; opacity: number }

export function folds(across = 11, down = 6, size = 100): Fold[] {
  const at = (i: number, j: number): [number, number] => [(i + (i % across ? nudge(i, j, 1) * 0.62 : 0)) * size, (j + (j % down ? nudge(i, j, 2) * 0.62 : 0)) * size], out: Fold[] = [];
  for (let j = 0; j < down; j++) for (let i = 0; i < across; i++) {
    const [a, b, c, d] = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)];
    for (const [n, corners] of ((i + j) % 2 ? [[a, b, c], [a, c, d]] : [[a, b, d], [b, c, d]]).entries()) {
      const place = (i + n / 2) / across + j * 0.05 + nudge(i, j, n + 5) * 0.12, hue = ROW[Math.min(ROW.length - 1, Math.max(0, Math.floor(place * ROW.length)))] ?? PAPER.ice;
      out.push({ points: corners.map((p) => p.map((x) => x.toFixed(0)).join(",")).join(" "), fill: hue, opacity: Number(((0.35 + nudge(i, j, n + 9) * 0.65) * (1 - (0.75 * j) / down)).toFixed(2)) });
    }
  }
  return out.map((f) => ({ ...f, opacity: Math.max(0.03, f.opacity) }));
}
