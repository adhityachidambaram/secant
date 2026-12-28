import { FlaskConical } from "lucide-react";
import { Link } from "react-router";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Wrong } from "@/components/ui/states";
import { useMeNow } from "@/hooks/queries";
import { useStart } from "@/hooks/use-start";
import { METHOD, lasted } from "@/lib/signals";
import { list } from "@/lib/words";
import { api } from "@/services/api";
import type { ServerSignal } from "@/types/api";

export function SignalList({ signals }: { signals: ServerSignal[] }) {
  const me = useMeNow(), { start, busy, wrong } = useStart();
  return (
    <>
      <ul className="scroll-thin max-h-112 divide-y divide-line overflow-y-auto">
        {signals.map((s) => (
          <li key={s.id} className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2 px-4 py-3">
            <div className="min-w-0 flex-1 basis-72">
              <p className="flex flex-wrap items-center gap-2"><Chip tone={s.closed_at ? "neutral" : "amber"}>{METHOD[s.method]}</Chip><Link to={`/signals?server=${s.asset_id}`} className="font-mono text-sm underline-offset-3 hover:text-cyan hover:underline">{s.asset}</Link><span className="text-xs text-faint">{lasted(s)}{s.severity === "HIGH" && !s.closed_at && ", urgent"}</span></p>
              <p className="mt-1">{s.text}</p>
              {s.together.length > 0 && <p className="text-sm text-soft">Moved together with it: {list(s.together.map((t) => t.toLowerCase()))}. That doesn't say which came first.</p>}
            </div>
            {s.incident_id ? <Button asChild><Link to={`/incidents/${encodeURIComponent(s.incident_id)}`}>Open the incident</Link></Button>
              : s.run_id !== null ? <Button asChild><Link to={`/runs/${s.run_id}`}>Open the investigation</Link></Button>
              : me.may.includes("check") && s.method !== "silence" && <Button disabled={busy !== null} onClick={() => void start(String(s.id), () => api.investigateSignal(s.id))}><FlaskConical />{busy === String(s.id) ? "Starting" : "Investigate"}</Button>}
          </li>
        ))}
      </ul>
      {wrong && <div className="px-4 pb-3"><Wrong>{wrong}</Wrong></div>}
    </>
  );
}
