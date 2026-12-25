import { useEffect, useRef, useState } from "react";
import { sentence } from "@/lib/words";
import { api, follow } from "@/services/api";
import { useToasts } from "@/stores/toasts";
import type { Incident, RunEvent } from "@/types/api";
import { refresh } from "./queries";

// After a person carried out the plan: Secant copies the day again and runs the checks that were planned with it.
export function useVerify(incident: Incident) {
  const [steps, setSteps] = useState<RunEvent[]>([]), [busy, setBusy] = useState(false), [wrong, setWrong] = useState<string | null>(null), stop = useRef<(() => void) | null>(null), show = useToasts((s) => s.show);
  useEffect(() => () => stop.current?.(), []);
  const begin = async () => {
    setBusy(true);
    setSteps([]);
    setWrong(null);
    try {
      const run = await api.verify(incident.id), results: unknown[] = [];
      stop.current = follow(run.id, (step) => { if (step.detail.result) results.push(step.detail.result); setSteps((all) => (all.some((s) => s.id === step.id) ? all : [...all, step])); }, (end) => {
        setBusy(false);
        if (end.state === "verified") show({ tone: results.every((r) => r === "PASS") ? "good" : "bad", text: sentence(end.message) }); else setWrong(sentence(end.message ?? "the check did not finish"));
        void refresh(incident).then(() => setSteps([]));
      }, () => { setBusy(false); setWrong("The connection was lost. Reload the page to see how the check ended."); });
    } catch (problem) {
      setBusy(false);
      setWrong(sentence((problem as Error).message));
    }
  };
  return { begin, steps, busy, wrong };
}
