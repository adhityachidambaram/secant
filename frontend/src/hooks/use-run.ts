import { useQuery } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { api, follow } from "@/services/api";
import type { Outcome, RunEvent, Signal, SuspectVerdict } from "@/types/api";
import { client, refresh } from "./queries";

// A run while it happens, or again afterwards: the service streams every step with the time it was taken.
export function useRun(id: number) {
  const run = useQuery({ queryKey: ["run", id], queryFn: () => api.run(id) }), [state, setState] = useState<{ id: number; events: RunEvent[]; lost: boolean }>({ id, events: [], lost: false });
  useEffect(() => {
    setState({ id, events: [], lost: false });
    return follow(id, (step) => setState((s) => (s.events.some((e) => e.id === step.id) ? s : { ...s, events: [...s.events, step] })), (ended) => {
      client.setQueryData(["run", id], ended);
      void refresh(ended.incident_id ?? undefined);
    }, () => setState((s) => ({ ...s, lost: true })));
  }, [id]);
  return { run, events: state.id === id ? state.events : [], lost: state.lost };
}

export interface LiveSuspect { id: string; tests: Record<string, Outcome>; verdict: SuspectVerdict | null }
export interface LiveCase { signal: Signal | null; suspects: LiveSuspect[] }

// What the steps so far add up to: the signal, and the suspects with their tests.
export function useLiveCase(events: RunEvent[]): LiveCase {
  return useMemo(() => {
    const suspects = new Map<string, LiveSuspect>();
    let signal: Signal | null = null;
    for (const { stage, detail } of events) {
      const id = String(detail.id);
      if (stage === "signal") signal = detail as unknown as Signal;
      if (stage === "tested") suspects.set(id, { id, tests: detail.tests as Record<string, Outcome>, verdict: suspects.get(id)?.verdict ?? null });
      if (stage === "suspect") suspects.set(id, { id, tests: suspects.get(id)?.tests ?? {}, verdict: detail.verdict as SuspectVerdict });
    }
    return { signal, suspects: [...suspects.values()] };
  }, [events]);
}
