import { X } from "lucide-react";
import { Link } from "react-router";
import { Diff } from "@/components/investigation/diff";
import { Cite } from "@/components/investigation/evidence-context";
import { OutcomeMark, SuspectChip } from "@/components/investigation/marks";
import { Chip } from "@/components/ui/chip";
import { Button } from "@/components/ui/button";
import type { CausalGraph, CausalNode } from "@/lib/graph";
import { causesOf, courtOf, experimentsOf, offText, speaker, suspectsOf, truthOf } from "@/lib/incident";
import { TESTS, amount, clock, count, moment, sentence } from "@/lib/words";
import type { Incident, TableDay } from "@/types/api";
import { History } from "./history";
import { KIND } from "./nodes";

const MARK = { root: ["The fault entered here", "red"], abnormal: ["Unusual that day", "amber"], hit: ["Built from the damage", "amber"], ok: ["Nothing unusual", "neutral"], unknown: ["Not measured", "neutral"] } as const;

export function Inspector({ incident, graph, node, onSelect }: { incident: Incident; graph: CausalGraph; node: CausalNode; onSelect: (id: string | null) => void }) {
  const { picture } = incident, court = courtOf(incident), { say, name } = speaker(incident), asked = node.kind === "change" || node.kind === "shared", suspects = suspectsOf(incident), own = suspects.filter((s) => s.id === node.suspect || (!asked && picture.changes.some((c) => c.id === s.id && c.target === node.id)));
  const change = picture.changes.find((c) => c.id === node.id), run = picture.runs.find((r) => r.job === node.id), history = (picture.tables[node.id] ?? []) as TableDay[], experiment = experimentsOf(incident).find((e) => e.key === node.id), truth = truthOf(incident), root = causesOf(incident).includes(node.id);
  const near = (from: "from" | "to") => graph.edges.filter((e) => e.kind === "feeds" && e[from === "from" ? "to" : "from"] === node.id).map((e) => e[from]), feeds = near("to"), fed = near("from"), [kind, Icon] = KIND[node.kind], [mark, tone] = MARK[node.mark];
  const answer = { root: court.root, causes: court.causes, answer: incident.verdict, band: incident.band };
  return (
    <>
      <header className="relative pr-9">
        <Button variant="ghost" size="icon" aria-label="Choose nothing" className="absolute -top-1 right-0" onClick={() => onSelect(null)}><X /></Button>
        <p className="flex items-center gap-1.5 text-xs text-faint"><Icon className="size-3.5" aria-hidden />{kind}</p>
        <h2 className="mt-0.5 text-lg break-words">{asked ? sentence(name(node.id)) : node.title}</h2>
        {change && <p className="mt-0.5"><q>{change.summary}</q><span className="block text-sm text-soft">{moment(change.at)}, on {change.target}</span></p>}
        <div className="mt-2 flex flex-wrap gap-1.5">{asked ? <SuspectChip id={node.id} verdict={node.verdict} answer={answer} /> : <Chip tone={tone}>{mark}</Chip>}{root && !asked && <Chip tone="red">Cause</Chip>}</div>
        {!asked && node.note && !["The fault entered here", "Built from the damage", "Nothing unusual", "Not measured"].includes(sentence(node.note)) && <p className="mt-2">{say(node.note)}</p>}
      </header>
      <div className="mt-4 gap-x-8 *:mb-4 *:break-inside-avoid md:columns-2 min-[1700px]:columns-1">
      {history.length > 1 && <History days={history} why={node.note} bad={node.mark === "root" || node.mark === "abnormal"} />}
      {run && <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm"><dt className="text-faint">That night's run</dt><dd>{sentence(run.status.toLowerCase())}{run.start && `, ${clock(run.start)}${run.end ? ` to ${clock(run.end)}` : ""}`}</dd>{run.error && <><dt className="text-faint">It said</dt><dd className="font-mono text-xs break-words">{run.error}</dd></>}</dl>}
      {experiment && <div className="rounded-md border border-violet/40 bg-violet/6 px-3 py-2"><p className="text-xs text-faint">Undone on the copy</p><p className="num">The report says <strong className="font-semibold">{experiment.total === null ? "nothing" : amount(experiment.total)}</strong>, {offText(experiment, truth)}.</p><Button variant="link" asChild><Link to={`/incidents/${encodeURIComponent(incident.id)}/replay?experiment=${encodeURIComponent(experiment.key)}`}>Open this experiment</Link></Button></div>}
      {own.map((s) => (
        <section key={s.id}>
          {!asked && <div className="mb-1.5 flex flex-wrap items-center gap-2"><h3 className="text-base">{s.label}</h3><SuspectChip id={s.id} verdict={s.verdict} answer={answer} /></div>}
          {!asked && s.about && <p className="text-sm text-soft">{s.about}</p>}
          {s.why && <p className="mt-1 text-sm">{s.why}</p>}
          <ul className="mt-2 space-y-1">{Object.entries(s.tests).map(([test, outcome]) => <li key={test} className="flex gap-2 text-sm text-soft"><OutcomeMark outcome={outcome} className="mt-0.5" /><span>{s.reasons[test] ? sentence(s.reasons[test]) : (TESTS[test]?.[1] ?? test)}</span></li>)}</ul>
          {s.evidence && <p className="mt-2 text-sm text-soft">Record <Cite id={s.evidence} /></p>}
        </section>
      ))}
      {change && change.diff.length > 0 && <div><p className="mb-1.5 text-sm font-medium">What it changed</p><Diff lines={change.diff} /></div>}
      {!asked && (fed.length > 0 || feeds.length > 0) && <dl className="space-y-2 text-sm">{([["Built from", fed], ["Feeds", feeds]] as const).map(([label, ids]) => ids.length > 0 && <div key={label}><dt className="text-faint">{label} {ids.length > 1 && count(ids.length, "step")}</dt><dd className="flex flex-wrap gap-x-3">{ids.map((id) => <button key={id} type="button" onClick={() => onSelect(id)} className="text-cyan underline-offset-3 hover:underline">{id}</button>)}</dd></div>)}</dl>}
      </div>
    </>
  );
}
