import { useQueries } from "@tanstack/react-query";
import { useMemo } from "react";
import { courtOf } from "@/lib/incident";
import type { Evidence, Incident } from "@/types/api";
import { evidenceQuery, useTrace } from "./queries";

// Every record of an incident. Reading them this way does not count as a review: that needs a ticket.
export function useEvidencePieces(incident: Incident, kinds?: string[]) {
  const court = courtOf(incident), trace = useTrace(incident.id, incident.shown_version, !kinds), wanted = (court.evidence ?? []).filter((e) => !kinds || kinds.includes(e.kind)).map((e) => e.id);
  const tools = useMemo(() => (kinds ? [] : (trace.data?.steps ?? []).flatMap((s) => (s.tool_name ? s.evidence_ids.map((id) => ({ id, kind: s.tool_name ?? "" })) : [])).filter((t, i, all) => t.id.startsWith("ev-") && all.findIndex((o) => o.id === t.id) === i)), [kinds, trace.data]);
  const ids = [...wanted, ...tools.map((t) => t.id)], answers = useQueries({ queries: ids.map((id) => evidenceQuery(incident.id, id, incident.shown_version)) });
  const pieces = new Map<string, Evidence>(answers.flatMap((a, i) => (a.data ? [[ids[i] ?? "", a.data] as const] : [])));
  return { pieces, tools, loading: answers.some((a) => a.isPending) || (!kinds && trace.isPending), failed: answers.filter((a) => a.isError).length };
}
