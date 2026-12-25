import { useState } from "react";
import { sentence } from "@/lib/words";

// Runs one request at a time and keeps the words of the last failure.
export function useAttempt() {
  const [busy, setBusy] = useState(false), [wrong, setWrong] = useState<string | null>(null);
  const attempt = async (action: () => Promise<unknown>): Promise<boolean> => {
    setBusy(true);
    setWrong(null);
    try { await action(); return true; } catch (problem) { setWrong(sentence((problem as Error).message)); return false; } finally { setBusy(false); }
  };
  return { busy, wrong, attempt };
}
