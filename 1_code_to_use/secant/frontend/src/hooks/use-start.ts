import { useState } from "react";
import { useNavigate } from "react-router";
import { sentence } from "@/lib/words";
import { useConsole } from "@/stores/console";
import { refresh } from "./queries";

// Starts an investigation, whatever kind it is, and goes to watch it.
export function useStart() {
  const go = useNavigate(), setStarting = useConsole((s) => s.setStarting), [busy, setBusy] = useState<string | null>(null), [wrong, setWrong] = useState<string | null>(null);
  const start = async (key: string, how: () => Promise<{ id: number } | { run_id: number }>) => {
    setBusy(key);
    setWrong(null);
    try {
      const run = await how();
      void refresh();
      setStarting(false);
      await go(`/runs/${"run_id" in run ? run.run_id : run.id}`);
    } catch (problem) {
      setWrong(sentence((problem as Error).message));
    } finally {
      setBusy(null);
    }
  };
  return { start, busy, wrong };
}
