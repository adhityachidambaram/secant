import { ArrowRight, Eye, FileSearch, FlaskConical, Hand, Wrench } from "lucide-react";
import { type FormEvent, useEffect, useState } from "react";
import { Backdrop } from "@/components/scene/backdrop";
import { Paths } from "@/components/scene/folded";
import { Button } from "@/components/ui/button";
import { Field, Input } from "@/components/ui/field";
import { Wrong } from "@/components/ui/states";
import { client, keys, useDemo } from "@/hooks/queries";
import { ball } from "@/lib/lowpoly";
import { count, sentence } from "@/lib/words";
import { api } from "@/services/api";
import { demo } from "@/services/demo";
import type { Me } from "@/types/api";
import { Logo } from "./logo";

const CORE = ball(1);
const STAGES = [
  [Eye, "Observe", "Finds what is out of the ordinary in the day's report."],
  [FileSearch, "Investigate", "Collects evidence and lists everything that could have caused it."],
  [FlaskConical, "Diagnose", "Undoes each suspect on a read-only copy and rebuilds the report."],
  [Wrench, "Recommend", "Names the change that brings the number back, with the smallest repair."],
  [Hand, "Stop", "Hands everything to a person. Only people change the platform."],
] as const;

export function SignIn({ note }: { note: string | null }) {
  const { data: about } = useDemo(), [busy, setBusy] = useState(false), [wrong, setWrong] = useState<string | null>(null);
  useEffect(() => { document.title = "Sign in | Secant"; }, []);
  const enter = async (how: () => Promise<Me>) => {
    setBusy(true);
    setWrong(null);
    try { const me = await how(); client.setQueryData(keys.me, me); } catch (problem) { setWrong(sentence((problem as Error).message)); setBusy(false); }
  };
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const given = new FormData(e.currentTarget);
    void enter(() => api.signIn(String(given.get("name")), String(given.get("password"))));
  };
  return (
    <main className="relative grid min-h-dvh lg:grid-cols-[minmax(0,1.25fr)_minmax(24rem,1fr)]">
      <Backdrop />
      <section className="relative flex flex-col justify-center gap-10 overflow-hidden border-line px-6 py-10 max-lg:border-b md:px-14 lg:border-r">
        <svg viewBox="-100 -100 200 200" className="absolute -top-10 -right-16 -z-1 size-[min(34rem,70%)] opacity-90 max-lg:hidden" aria-hidden><line x1={-96} y1={74} x2={96} y2={-74} strokeWidth={2.5} strokeLinecap="round" className="stroke-cyan" /><g opacity={0.9}><Paths mesh={CORE} scale={58} /></g></svg>
        <p className="flex items-center gap-2.5"><Logo className="size-7" /><span className="wide text-xl font-semibold">Secant</span></p>
        <div>
          <h1 className="max-w-[16ch] text-[clamp(2.2rem,4.6vw,3.6rem)] leading-[1.04] font-semibold">Root cause by experiment, not by suspicion.</h1>
          <p className="mt-4 max-w-[58ch] text-lg text-soft">When a data report goes wrong, many changes look guilty. Secant undoes them one at a time on a copy, and keeps the one that brings the number back.</p>
        </div>
        <ol className="max-w-160 space-y-3">
          {STAGES.map(([Icon, name, what]) => <li key={name} className="grid grid-cols-[2rem_7rem_1fr] items-baseline gap-x-3 max-sm:grid-cols-[2rem_1fr]"><Icon className={name === "Stop" ? "size-4.5 self-center text-amber" : name === "Diagnose" ? "size-4.5 self-center text-violet" : "size-4.5 self-center text-cyan"} aria-hidden /><span className="wide font-semibold">{name}</span><span className="text-soft max-sm:col-start-2">{what}</span></li>)}
        </ol>
      </section>
      <section className="flex flex-col justify-center px-6 py-10 md:px-14">
        <div className="w-full max-w-92 space-y-6">
          {note && <p role="status" className="rounded-md border border-amber/40 bg-amber/8 px-3 py-2">{note}</p>}
          {about && (
            <div className="space-y-3 border-b border-line pb-6">
              <h2 className="text-xl">Try it on a sample company</h2>
              <p className="text-soft">{about.company} is made up, with {count(about.history.length, "night")} of synthetic data. Break something in it and watch the investigation. You sign in as an approver, without a password.</p>
              <Button variant="primary" size="md" disabled={busy} onClick={() => void enter(demo.enter)} className="w-full">Enter the demo<ArrowRight /></Button>
            </div>
          )}
          <form onSubmit={submit} className="space-y-3">
            <h2 className="text-xl">{about ? "Or sign in with your account" : "Sign in"}</h2>
            <Field label="Name"><Input name="name" autoComplete="username" required maxLength={60} autoFocus={!about} /></Field>
            <Field label="Password"><Input name="password" type="password" autoComplete="current-password" required maxLength={200} /></Field>
            <Button type="submit" variant={about ? "secondary" : "primary"} size="md" disabled={busy} className="w-full">Sign in</Button>
            <Wrong>{wrong}</Wrong>
          </form>
        </div>
      </section>
    </main>
  );
}
