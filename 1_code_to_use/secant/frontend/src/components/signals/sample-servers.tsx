import { FlaskConical } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Wrong } from "@/components/ui/states";
import { client, useDemo, useMeNow } from "@/hooks/queries";
import { sentence } from "@/lib/words";
import { demo } from "@/services/demo";
import type { Demo } from "@/types/demo";

// Only in the demonstration: the servers are made up, and here a visitor breaks one. A plain service never shows this.
export function SampleServers() {
  const me = useMeNow(), { data } = useDemo(), [wrong, setWrong] = useState<string | null>(null), broken = data?.servers.faults.find((f) => f.id === data.servers.now);
  if (!data) return null;
  const set = (fault: string) => { setWrong(null); demo.breakServer(fault).then((servers) => client.setQueryData<Demo | null>(["demo"], (old) => (old ? { ...old, servers } : old)), (problem: Error) => setWrong(sentence(problem.message))); };
  return (
    <section aria-label="Sample servers" className="panel flex flex-wrap items-center gap-x-4 gap-y-2.5 border-dashed px-4 py-3">
      <Chip tone="violet"><FlaskConical aria-hidden />Made-up servers and readings</Chip>
      {broken ? <><p className="min-w-60 flex-1 text-sm"><strong className="font-semibold">{broken.title}.</strong> <span className="text-soft">{broken.what} The signals come after about three minutes. Really at fault: {broken.culprit}.</span></p>{me.may.includes("check") && <Button onClick={() => set("none")}>Make it well again</Button>}</>
        : <><p className="min-w-60 flex-1 text-sm text-soft">Everything is quiet. Break something and see what Secant notices.</p>{me.may.includes("check") && <span className="flex flex-wrap gap-2">{data.servers.faults.map((f) => <Button key={f.id} onClick={() => set(f.id)}>{f.title}</Button>)}</span>}</>}
      <Wrong>{wrong}</Wrong>
    </section>
  );
}
