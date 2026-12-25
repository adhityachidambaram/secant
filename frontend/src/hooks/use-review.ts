import { useState } from "react";
import { recorded } from "@/lib/decide";
import { sentence } from "@/lib/words";
import { Problem, api } from "@/services/api";
import { useReview } from "@/stores/review";
import { useToasts } from "@/stores/toasts";
import type { DecisionKind, Incident } from "@/types/api";
import { refresh } from "./queries";

// A review of one incident: take a ticket, open the evidence with it, decide. The service checks each of these again by itself.
export function useIncidentReview(incident: Incident) {
  const { review, opened, begin, end } = useReview(), show = useToasts((s) => s.show), [busy, setBusy] = useState(false), [wrong, setWrong] = useState<string | null>(null);
  const mine = review?.incident === incident.id && review.version === incident.version ? review : null, unread = incident.must_open.filter((id) => !mine || !opened.includes(id));
  const attempt = async (action: () => Promise<void>) => {
    setBusy(true);
    setWrong(null);
    try { await action(); } catch (problem) {
      setWrong(sentence((problem as Error).message));
      if (problem instanceof Problem && problem.status === 409 && /start (it|the review) again/.test(problem.message)) end();
    } finally { setBusy(false); }
  };
  const start = () => attempt(async () => {
    const got = await api.startReview(incident.id);
    if (got.plan_hash === incident.package.plan_hash) return begin(incident.id, got);
    await refresh(incident);
    show({ tone: "wait", text: "The incident changed while you were reading. This is the new version." });
  });
  const decide = (decision: DecisionKind, reason: string) => attempt(async () => {
    if (!mine) return;
    await api.decide(incident.id, { ticket: mine.ticket, decision, reason, plan_hash: incident.package.plan_hash ?? "" });
    end();
    show({ tone: decision === "approve" ? "good" : "neutral", text: recorded(incident, decision) });
    await refresh(incident);
  });
  return { ticket: mine, unread, start, decide, busy, wrong };
}
