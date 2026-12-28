// Readings of servers, made ready to be read and drawn.
import type { Asset, Course, ServerSignal, SignalMethod } from "../types/api.ts";
import { ago } from "./words.ts";

export const METHOD: Record<SignalMethod, string> = { limit: "Over its limit", "usual range": "Out of its usual range", "steady growth": "Filling up", silence: "Silent" };
export const DOT: Record<Asset["state"], string> = { live: "bg-green", silent: "bg-amber", never: "bg-faint" };
export const STATE: Record<Asset["state"], string> = { live: "Sends readings", silent: "Sends nothing", never: "No reading yet" };
export const HOW: [SignalMethod, string][] = [
  ["limit", "A reading stands where things break, whatever is usual here."],
  ["usual range", "It left the range this server kept for the last six hours, clearly and for minutes, or more than doubled or halved. A time of day that always looks like that doesn't count. Learning that takes three days; until then there are more false signals."],
  ["steady growth", "Memory or a disk grows without a pause and would be full within a day."],
  ["silence", "Readings stopped coming for two minutes."],
];

export function reading(value: number, unit: string): string {
  if (unit === "B/s") for (const [size, word] of [[1e9, "GB/s"], [1e6, "MB/s"], [1e3, "KB/s"]] as const) if (Math.abs(value) >= size) return `${(value / size).toFixed(1)} ${word}`;
  const far = Math.abs(value), text = far >= 100 || Number.isInteger(value) ? Math.round(value).toLocaleString("en-US") : value.toFixed(far >= 1 ? 1 : 2);
  return unit === "%" || unit === "/s" ? `${text}${unit}` : `${text} ${unit}`.trim();
}

export interface Dot { t: number; v: number | null }
// A line is only drawn where readings follow one another. Where they stopped for a while, it stops as well.
export function dots(points: Course["points"]): Dot[] {
  const gaps = points.slice(1).map(([t], i) => t - (points[i]?.[0] ?? t)).sort((a, b) => a - b), usual = gaps[Math.floor(gaps.length / 2)] ?? 0;
  return points.flatMap(([t, v], i) => { const before = points[i - 1]?.[0]; return before !== undefined && usual > 0 && t - before > Math.max(usual * 4, 60) ? [{ t: (before + t) / 2, v: null }, { t, v }] : [{ t, v }]; });
}

// From zero for shares and sizes, so that a small wobble doesn't look like a mountain; a share never beyond a hundred.
export function rangeOf(course: Course): [number, number] {
  const values = course.points.map(([, v]) => v), high = Math.max(...values, course.usual ?? 0, 0), low = Math.min(...values, 0);
  return course.unit === "%" ? [0, Math.min(100, Math.max(20, high * 1.2))] : [low, high > 0 ? high * 1.15 : 1];
}

export const clockOf = (seconds: number): string => new Date(seconds * 1000).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
export const lasted = (s: ServerSignal, now = Date.now()): string => (s.closed_at ? `Over since ${ago(s.closed_at, now)}` : `Noticed ${ago(s.opened_at, now)}`);

// What to type on the server. The address is the one this page was opened with.
export const commands = (origin: string, key: string): { name: string; text: string }[] => [
  { name: "Linux or macOS shell", text: `SECANT_URL=${origin} SECANT_COLLECTOR_KEY=${key} python3 secant_collector.py` },
  { name: "Windows PowerShell", text: `$env:SECANT_URL="${origin}"; $env:SECANT_COLLECTOR_KEY="${key}"; python secant_collector.py` },
];
