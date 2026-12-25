import { CheckCircle2, CircleAlert, FlaskConical } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { useDemoAnswer } from "@/hooks/queries";
import { list, nameOf, sentence } from "@/lib/words";
import type { Incident } from "@/types/api";

// Only on the sample company: what was really broken is known, so anybody can hold the answer against it.
export function SampleAnswer({ incident }: { incident: Incident }) {
  const { data } = useDemoAnswer(incident.run_id), [open, setOpen] = useState(false), name = (id: string) => nameOf(id, incident.picture.changes);
  if (!data?.done) return null;
  if (!open) {
    return (
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-dashed border-violet/45 px-4 py-2.5">
        <p className="flex items-center gap-2 text-sm text-soft"><FlaskConical className="size-4 shrink-0 text-violet" aria-hidden />This is the sample company, so it is known what was broken. Secant was not told.</p>
        <Button onClick={() => setOpen(true)}>Compare with the real cause</Button>
      </div>
    );
  }
  const Icon = data.right ? CheckCircle2 : CircleAlert;
  return (
    <div role="status" className="arrives grid gap-x-8 gap-y-3 rounded-lg border border-dashed border-violet/45 px-4 py-3 md:grid-cols-[1fr_1fr_auto]">
      <div><p className="text-xs text-faint">What was really broken</p><p className="font-medium">{data.title}</p><p className="text-sm text-soft">{sentence(data.what)}{data.expected.length > 0 && ` (${list(data.expected.map(name))})`}</p></div>
      <div><p className="text-xs text-faint">What Secant named</p><p className="font-medium">{data.said?.length ? sentence(list(data.said.map(name))) : "No fault"}</p></div>
      <p className={data.right ? "flex items-center gap-2 font-medium text-green" : "flex items-center gap-2 font-medium text-amber"}><Icon className="size-5" aria-hidden />{data.right ? "The same" : data.partly ? "Partly the same" : "Not the same"}</p>
    </div>
  );
}
