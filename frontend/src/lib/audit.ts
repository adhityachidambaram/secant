// What a reader asks of the audit log. The address of the page holds it, so a search can be sent to somebody else.
import type { AuditAsked, DecisionKind } from "../types/api.ts";
import { DECISION, sentence } from "./words.ts";

export const ASKED = ["words", "who", "what", "from", "to"] as const;

export const said = (action: string): string => DECISION[action.replace("decided: ", "") as DecisionKind] ?? sentence(action);

// A day of the reader's own calendar, from its first moment to the first moment of the next. What is no day asks for nothing.
export function dayStart(day: string | null, plus = 0): string | undefined {
  const [, y, m, d] = /^(\d{4})-(\d{2})-(\d{2})$/.exec(day ?? "") ?? [];
  if (!y) return undefined;
  const at = new Date(Number(y), Number(m) - 1, Number(d) + plus);
  return Number.isNaN(at.getTime()) ? undefined : at.toISOString();
}

export const askedOf = (search: URLSearchParams): AuditAsked => ({
  words: (search.get("words") ?? "").trim().slice(0, 100) || undefined, who: search.get("who")?.slice(0, 80) || undefined, action: search.get("what")?.slice(0, 80) || undefined, since: dayStart(search.get("from")), until: dayStart(search.get("to"), 1),
});
