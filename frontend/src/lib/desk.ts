// What people added to an incident, in words.
import type { Desk, LinkKind, LinkedIncident } from "../types/api.ts";

export const KIND: Record<LinkKind, string> = { "same cause": "Same cause", "came from": "Came from", related: "Belongs together" };
// A link is made on one incident and read on both, so one of the three needs other words on the other side.
export const kindOf = (l: Pick<LinkedIncident, "kind" | "back">): string => (l.kind === "came from" && l.back ? "Led to" : KIND[l.kind]);

export function handOvers(desk: Desk): { text: string; at: string }[] {
  return desk.history.map((h, i) => {
    const before = desk.history[i - 1]?.owner ?? null;
    return { at: h.at, text: h.owner === null ? `${h.by} took it off ${before ?? "nobody"}` : h.owner === h.by ? `${h.by} took it on` : `${h.by} gave it to ${h.owner}` };
  });
}
export const badge = (unread: number): string => (unread > 9 ? "9+" : String(unread));
