import { FlaskConical, LoaderCircle, Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Wrong } from "@/components/ui/states";
import { Tip } from "@/components/ui/tip";
import { useStart } from "@/hooks/use-start";
import { sentence } from "@/lib/words";
import { demo } from "@/services/demo";
import { useConsole } from "@/stores/console";
import type { Demo } from "@/types/demo";

// The quickest way for somebody new: break one thing for real in the sample company, then watch.
export function TryIt({ about }: { about: Demo }) {
  const { start, busy, wrong } = useStart(), groups = [...new Set(about.faults.map((f) => f.group))];
  return (
    <section className="panel flex flex-col gap-3 p-4" aria-labelledby="try">
      <div><h2 id="try" className="flex items-center gap-2 text-lg"><FlaskConical className="size-4.5 text-violet" aria-hidden />Try it: break {about.company}</h2><p className="mt-1 text-sm text-soft">Pick a fault. It goes into the sample company as a real commit or file, the night's run is made with it, and Secant has to find it.</p></div>
      {groups.map((g) => (
        <div key={g}>
          <h3 className="mb-1.5 text-sm font-medium text-soft">{g}</h3>
          <ul className="grid gap-1.5 sm:grid-cols-2">
            {about.faults.filter((f) => f.group === g).map((f) => (
              <li key={f.id}><Tip tip={sentence(f.what)}><button type="button" disabled={busy !== null} onClick={() => void start(f.id, () => demo.breakIt(f.id))} className="group flex h-full w-full items-center gap-2 rounded-md border border-line bg-sunk px-2.5 py-1.5 text-left text-sm hover:border-cyan disabled:opacity-60">{busy === f.id ? <LoaderCircle className="turns size-3.5 shrink-0 text-violet" aria-hidden /> : <Play className="size-3.5 shrink-0 text-faint group-hover:text-cyan" aria-hidden />}{busy === f.id ? "Making the night's run" : f.title}</button></Tip></li>
            ))}
          </ul>
        </div>
      ))}
      <Wrong>{wrong}</Wrong>
    </section>
  );
}

export function StartHere() {
  const start = useConsole((s) => s.setStarting);
  return (
    <section className="panel flex flex-col items-start gap-3 p-4"><h2 className="text-lg">Start an investigation</h2><p className="text-soft">Pick a day of a connected project, hand in the files of one incident, or take a practice incident that comes with Secant.</p><Button variant="primary" size="md" onClick={() => start(true)}>New investigation</Button></section>
  );
}
