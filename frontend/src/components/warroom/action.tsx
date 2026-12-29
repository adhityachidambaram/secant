import { Ban, Gavel, ShieldCheck, Undo2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router";
import { Diff, patchLines } from "@/components/investigation/diff";
import { Button } from "@/components/ui/button";
import { Chip } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { approvalOf, courtOf, isCalm, speaker, truthOf } from "@/lib/incident";
import { amount, count, list, sentence } from "@/lib/words";
import type { Incident, RemediationRecommendation } from "@/types/api";

const RISK = { LOW: "green", MEDIUM: "amber", HIGH: "red" } as const;
export const RiskChip = ({ plan }: { plan: RemediationRecommendation }) => (plan.risk ? <Chip tone={RISK[plan.risk.level]}>{sentence(plan.risk.level.toLowerCase())} risk</Chip> : null);

export function noPlan(incident: Incident): string {
  if (isCalm(incident)) return "No fault was found, so there is nothing to repair.";
  if (incident.package.scope_level === 1) return "This service runs at level 1: it finds the cause and leaves the repair to people. Start it at level 2 to have a plan prepared as well.";
  return `No cause is settled well enough to act on, so there is no plan.${courtOf(incident).next_checks?.length ? " What to look at next is listed with the open questions." : ""}`;
}

export function Tried({ incident, plan }: { incident: Incident; plan: RemediationRecommendation }) {
  const { replay } = plan, truth = truthOf(incident), { say } = speaker(incident);
  if (!replay) return <p className="text-sm text-soft">This repair can't be tried on the copy, because no stored query or row holds the fault.</p>;
  return (
    <p className="text-sm">
      <strong className={replay.passes ? "font-semibold text-green" : "font-semibold text-amber"}>{replay.passes ? `Tried on the copy, and ${incident.picture.alert.observed === null ? "the report builds again" : "the number comes back"}.` : "Tried on the copy, and it is not enough."}</strong>{" "}
      {replay.result !== null && <span className="num text-soft">The report then says {amount(replay.result)}; {truth.known ? "the ledger says" : "its usual level is"} {amount(replay.reference)}.</span>}{replay.why && <span className="text-soft"> {say(replay.why)}.</span>}
    </p>
  );
}

export function Steps({ incident, plan, patches = true }: { incident: Incident; plan: RemediationRecommendation; patches?: boolean }) {
  const { say } = speaker(incident), [open, setOpen] = useState<number | null>(patches ? 0 : null);
  return (
    <ol className="space-y-3">
      {plan.steps.map((s, i) => (
        <li key={i} className="grid grid-cols-[1.75rem_1fr] gap-x-2">
          <span className="num grid size-6 place-items-center rounded-full border border-edge text-xs text-soft">{i + 1}</span>
          <div className="min-w-0 space-y-1.5">
            <p>{say(s.action)}</p>
            {s.patch && (open === i ? <><Diff lines={patchLines(s.patch)} /><Button variant="link" onClick={() => setOpen(null)}>Hide the patch</Button></> : <Button variant="link" onClick={() => setOpen(i)}>Show the patch{s.file ? ` for ${s.file}` : ""}</Button>)}
            <p className="flex items-start gap-1.5 text-sm text-soft"><Undo2 className="mt-1 size-3.5 shrink-0" aria-hidden />To take it back: {say(s.reverse)}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}

export function ActionPanel({ incident, className }: { incident: Incident; className?: string }) {
  const plan = incident.package.remediation_recommendation, approval = approvalOf(incident), { name, say } = speaker(incident), id = encodeURIComponent(incident.id);
  return (
    <Panel flush className={className} title="Recommended action" about={plan?.steps.length ? "The smallest repair, prepared and not carried out." : undefined} aside={plan && <RiskChip plan={plan} />}>
      <div className="space-y-4 p-4">
        {plan?.steps.length ? (
          <>
            {plan.only_if && <p className="rounded-md border border-amber/40 bg-amber/8 px-3 py-2 text-sm">{sentence(plan.only_if)}</p>}
            <Steps incident={incident} plan={plan} patches={false} />
            <Tried incident={incident} plan={plan} />
            <dl className="space-y-2 border-t border-line pt-3 text-sm">
              {plan.risks.length > 0 && <div><dt className="text-faint">Risks</dt><dd>{plan.risks.map(say).join(" ")}</dd></div>}
              {plan.keeps.length > 0 && <div><dt className="text-faint">Leave alone</dt><dd>{list(plan.keeps.map(name))}. {plan.keeps.length === 1 ? "It was" : "They were"} tested and found innocent.</dd></div>}
            </dl>
            <Button variant="link" asChild><Link to={`/remediation?incident=${id}`}>Read the full recommendation</Link></Button>
          </>
        ) : <p className="text-soft">{noPlan(incident)}</p>}
      </div>
      <div className="hatch border-t border-line p-4">
        <div className="rounded-md border border-edge bg-panel p-3">
          <p className="flex items-center gap-2 font-medium"><Ban className="size-4 text-faint" aria-hidden />Secant can't carry this out</p>
          <p className="mt-1 text-sm text-soft">{approval.about}</p>
          <div className="mt-3 flex flex-wrap items-center gap-3">
            <Chip tone={approval.tone}>{incident.status === "waiting" ? <Gavel aria-hidden /> : <ShieldCheck aria-hidden />}{approval.word}</Chip>
            {incident.status === "waiting" && <Button variant="primary" asChild><Link to={`/approvals?incident=${id}`}>Review and decide</Link></Button>}
            {incident.status === "waiting" && incident.must_open.length > 0 && <span className="text-xs text-faint">{count(incident.must_open.length, "piece")} of evidence to open first</span>}
          </div>
        </div>
      </div>
    </Panel>
  );
}
