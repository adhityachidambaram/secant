import { Download, Gavel, Play } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";
import { SeverityChip, StatusChip } from "@/components/investigation/marks";
import { type Stage, StageRail } from "@/components/investigation/stage-rail";
import { Button } from "@/components/ui/button";
import { Choice } from "@/components/ui/field";
import { Tip } from "@/components/ui/tip";
import { cn } from "@/lib/cn";
import { agrees, causesOf, courtOf, describe, headline, isCalm, isLead, speaker, truthOf } from "@/lib/incident";
import { BAND, amount, chance, count, finding, here, kindOf, list, moment, nameOf, names, sentence } from "@/lib/words";
import { reportFile } from "@/services/api";
import type { Incident } from "@/types/api";

export function CauseLine({ incident }: { incident: Incident }) {
  const court = courtOf(incident), { say } = speaker(incident), causes = causesOf(incident), { changes } = incident.picture;
  if (isCalm(incident)) return <p>{say(court.why ?? incident.package.diagnosis.root_cause_summary)}</p>;
  if (!names(incident.verdict) || isLead(incident)) {
    const others = (court.suspect_set?.names ?? []).filter((n) => n !== court.root), root = court.root ? describe(incident, court.root) : null;
    if (!root) return <p>{others.length ? `No cause is settled. It is most likely among ${list(others.map((n) => nameOf(n, changes)))}.` : say(incident.package.diagnosis.root_cause_summary)}</p>;
    return <p>No cause is settled yet. The best lead is {root.name}{root.summary && <>: <q>{root.summary}</q></>}.{others.length > 0 && ` Still possible: ${list(others.map((n) => nameOf(n, changes)))}.`}</p>;
  }
  return (
    <ul className="space-y-0.5">
      {causes.length > 1 && <li>{count(causes.length, "cause")}. The number only comes back when all of them are repaired.</li>}
      {causes.map((id) => {
        const one = describe(incident, id), share = court.attribution?.contributions[id]?.amount;
        return <li key={id}><strong className="font-semibold">{sentence(one.name)}</strong>{one.summary && (one.change ? <>: <q>{one.summary}</q></> : `: ${one.summary}`)}{one.file && <span className="text-soft">, in {one.file}</span>}{typeof share === "number" && <span className="num text-soft">. It {share > 0 ? "took" : "put"} {amount(Math.abs(share))} {share > 0 ? "out of" : "into"} the report</span>}</li>;
      })}
    </ul>
  );
}

const Fact = ({ label, children }: { label: string; children: ReactNode }) => <div className="min-w-0"><dt className="text-xs text-faint">{label}</dt><dd className="num truncate">{children}</dd></div>;

export function Opening({ incident, stages, onVersion, decideAt }: { incident: Incident; stages: Stage[]; onVersion: (version: number) => void; decideAt: string }) {
  const court = courtOf(incident), truth = truthOf(incident), { alert, report } = incident.picture, lead = isLead(incident), calm = isCalm(incident), p = court.calibrated_p, gap = alert.observed !== null && truth.value !== null ? alert.observed - truth.value : null, sla = court.severity?.sla;
  const wrong = alert.observed === null || (gap !== null && !agrees(alert.observed, truth)), title = headline(incident);
  return (
    <header className="space-y-4">
      <div className="flex flex-wrap items-center gap-2">
        <SeverityChip severity={incident.package.observe.severity} />
        <StatusChip status={incident.status} />
        <span className="font-mono text-xs"><strong className="font-semibold">{incident.number}</strong><span className="ml-2 text-soft">{incident.id}</span></span>
        {incident.versions.length > 1 && <Choice aria-label="Version of the answer" value={incident.shown_version} onChange={(e) => onVersion(Number(e.target.value))} className="h-6.5 w-auto text-sm">{incident.versions.map((v) => <option key={v} value={v}>Version {v}{v === incident.version ? " (newest)" : ""}</option>)}</Choice>}
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <Button asChild><Link to={`/runs/${incident.run_id}`}><Play />Watch the run</Link></Button>
          <Tip tip="One page for reading offline"><Button asChild><a href={reportFile(incident.id, incident.shown_version, "html")} download><Download />Report</a></Button></Tip>
          {incident.status === "waiting" && <Button variant="primary" asChild><Link to={decideAt}><Gavel />Review and decide</Link></Button>}
        </div>
      </div>
      <div>
        <h1 className={cn("leading-tight", title.length > 70 ? "text-2xl" : "text-[clamp(1.5rem,2.35vw,2.125rem)]")}>{title}</h1>
        <div className="mt-1.5 max-w-[110ch] text-lg">{<CauseLine incident={incident} />}</div>
        <p className="mt-1 text-sm text-soft">
          <span className={cn("font-medium", calm ? "text-green" : names(incident.verdict) && !lead ? "text-ink" : "text-amber")}>{finding(incident.verdict, incident.band)}{!lead && !(calm && incident.band === "LOW") && `, ${BAND[incident.band]}`}</span>
          {typeof p === "number" && <>. Of the test incidents with an answer like this, <span className="num">{chance(p)}</span> had it right</>}.
        </p>
      </div>
      <div className="panel">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3 border-b border-line px-4 py-2.5 md:grid-cols-4 xl:grid-cols-[1fr_1fr_1fr_1.3fr_1.3fr_1.5fr]">
          <Fact label="Reported"><span className={cn("font-semibold", wrong && !calm && (incident.severity === "CRITICAL" ? "text-red" : "text-amber"))}>{alert.observed === null ? "nothing" : amount(alert.observed)}</span></Fact>
          <Fact label={truth.known ? "Independent ledger" : "Usual level"}><span className="font-semibold text-green">{truth.value === null ? "not known" : amount(truth.value)}</span></Fact>
          <Fact label="Detected">{alert.fired_at ? moment(alert.fired_at) : here(incident.opened_at)}</Fact>
          <Fact label="Affected report"><span title={report}>{report}</span></Fact>
          <Fact label="First affected"><span title={incident.package.observe.first_affected_component}>{incident.package.observe.first_affected_component}</span></Fact>
          <Fact label={sla ? "Deadline" : "Kind of failure"}>{sla ? <><span className={cn(sla.breached && "text-amber")}>{sla.breached ? "Missed" : "Met"}</span><span className="text-soft">, due {moment(sla.due)}</span></> : kindOf(court.domain) || "not classed"}</Fact>
        </dl>
        <StageRail stages={stages} className="px-4 py-3" />
      </div>
    </header>
  );
}
