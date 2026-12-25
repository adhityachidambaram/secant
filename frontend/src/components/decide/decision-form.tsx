import { CheckCircle2, Circle, FileSearch, Gavel } from "lucide-react";
import { type FormEvent, useState } from "react";
import { useEvidence } from "@/components/investigation/evidence-context";
import { Button } from "@/components/ui/button";
import { Area, Field } from "@/components/ui/field";
import { Wrong } from "@/components/ui/states";
import { useMeNow } from "@/hooks/queries";
import { useIncidentReview } from "@/hooks/use-review";
import { cn } from "@/lib/cn";
import { choicesOf } from "@/lib/decide";
import { courtOf, speaker } from "@/lib/incident";
import { RECORD, count, here, list } from "@/lib/words";
import type { DecisionKind, Incident } from "@/types/api";

export function DecisionForm({ incident }: { incident: Incident }) {
  const me = useMeNow(), { open } = useEvidence(), { say } = speaker(incident), { ticket, unread, start, decide, busy, wrong } = useIncidentReview(incident), [chosen, setChosen] = useState<DecisionKind | null>(null), [reason, setReason] = useState("");
  const choices = choicesOf(incident), court = courtOf(incident), must = incident.must_open;
  if (!me.may.includes("decide")) return <p className="text-soft">Nobody has decided yet. An approver signs here; you are signed in as {me.role}.</p>;
  if (!ticket) {
    return (
      <div className="space-y-3">
        {incident.obstacle && <p className="rounded-md border border-amber/40 bg-amber/8 px-3 py-2">{incident.obstacle}</p>}
        <p className="text-soft">{must.length ? `Approving rests on ${count(must.length, "piece")} of evidence that you open yourself. Rejecting and sending back only need a reason.` : "Every decision needs a reason."}</p>
        <Button variant="primary" size="md" disabled={busy} onClick={() => void start()}><Gavel />Start the review</Button>
        <Wrong>{wrong}</Wrong>
      </div>
    );
  }
  const blocked = chosen === "approve" ? (incident.obstacle ?? (unread.length ? `Open ${list(unread)} before approving.` : null)) : null, submit = (e: FormEvent) => { e.preventDefault(); if (chosen && !blocked) void decide(chosen, reason.trim()); };
  return (
    <form onSubmit={submit} className="space-y-5">
      {must.length > 0 && (
        <fieldset>
          <legend className="mb-2 font-medium">Open what the answer rests on</legend>
          <ul className="divide-y divide-line rounded-md border border-line">
            {must.map((id) => {
              const read = !unread.includes(id), claim = court.claims?.find((c) => c.cited.includes(id)), kind = court.evidence?.find((e) => e.id === id)?.kind ?? "";
              return (
                <li key={id} className="flex items-start gap-3 px-3 py-2.5">
                  {read ? <CheckCircle2 className="mt-0.5 size-4.5 shrink-0 text-green" aria-hidden /> : <Circle className="mt-0.5 size-4.5 shrink-0 text-faint" aria-hidden />}
                  <span className="min-w-0 flex-1"><span className="font-medium">{RECORD[kind] ?? "Evidence"} <span className="font-mono text-xs text-soft">{id}</span></span>{claim && <span className="block text-sm text-soft">{say(claim.text)}</span>}</span>
                  <Button onClick={() => open(id)} aria-label={`${read ? "Read again" : "Open"} ${id}`}><FileSearch />{read ? "Read again" : "Open"}</Button>
                </li>
              );
            })}
          </ul>
        </fieldset>
      )}
      <fieldset>
        <legend className="mb-2 font-medium">Your decision</legend>
        <div className="grid gap-2">
          {choices.map((c) => <label key={c.value} className={cn("flex cursor-pointer items-start gap-2.5 rounded-md border px-3 py-2", chosen === c.value ? "border-cyan bg-cyan/6" : "border-edge hover:border-faint")}><input type="radio" name="decision" value={c.value} checked={chosen === c.value} onChange={() => setChosen(c.value)} className="mt-1 accent-[var(--cyan)]" />{c.label}</label>)}
        </div>
      </fieldset>
      <Field label="Reason"><Area rows={3} required maxLength={2000} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="What you looked at, and why you decide this way" /></Field>
      <div className="space-y-2">
        <p className={cn("text-sm", blocked ? "text-amber" : "text-soft")}>{blocked ?? `Your name, the reason and plan ${incident.package.plan_hash?.slice(0, 12) ?? ""} go into the record. This review ends ${here(ticket.expires_at)}.`}</p>
        <Button type="submit" variant="primary" size="md" disabled={busy || !chosen || Boolean(blocked) || !reason.trim()}>{choices.find((c) => c.value === chosen)?.button ?? "Decide"}</Button>
        <Wrong>{wrong}</Wrong>
      </div>
    </form>
  );
}
