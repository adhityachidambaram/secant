import { ChevronRight, Download } from "lucide-react";
import { type ReactNode, useState } from "react";
import { Link } from "react-router";
import { Cite } from "@/components/investigation/evidence-context";
import { Button } from "@/components/ui/button";
import { Panel } from "@/components/ui/panel";
import { Failed, Working } from "@/components/ui/states";
import { useTrace } from "@/hooks/queries";
import { courtOf, speaker } from "@/lib/incident";
import { amount, clock, count, list, sentence } from "@/lib/words";
import { reportFile } from "@/services/api";
import type { Incident } from "@/types/api";

function Fold({ title, about, children, onOpen }: { title: string; about: string; children: ReactNode; onOpen?: () => void }) {
  return (
    <details className="group border-b border-line last:border-0" onToggle={(e) => e.currentTarget.open && onOpen?.()}>
      <summary className="flex list-none items-center gap-2 px-4 py-3 hover:bg-raised/50 [&::-webkit-details-marker]:hidden"><ChevronRight className="size-4 shrink-0 text-faint transition-transform group-open:rotate-90" aria-hidden /><span className="font-medium">{title}</span><span className="truncate text-sm text-soft max-sm:hidden">{about}</span></summary>
      <div className="px-4 pb-4 pl-10">{children}</div>
    </details>
  );
}

export function RecordsPanel({ incident, className }: { incident: Incident; className?: string }) {
  const court = courtOf(incident), { source } = incident.picture, [wanted, setWanted] = useState(false), trace = useTrace(incident.id, incident.shown_version, wanted), { say } = speaker(incident), pack = incident.package, usage = court.usage, reading = court.reading;
  const masked = court.secrets_masked ?? 0, file = (form: "html" | "json") => reportFile(incident.id, incident.shown_version, form);
  return (
    <Panel flush className={className} title="Records" about="Everything behind this page, to check or to take along." aside={<><Button asChild><a href={file("html")} download><Download />Page for reading offline</a></Button><Button asChild><a href={file("json")} download><Download />Data as JSON</a></Button></>}>
      <Fold title="Trace" about="Every step in order, each one sealed with the hash of the one before" onOpen={() => setWanted(true)}>
        {trace.isPending && wanted && <Working className="p-0">Reading the trace</Working>}
        {trace.isError && <Failed problem={trace.error} className="p-0" />}
        {trace.data && (
          <div className="scroll-thin max-h-120 overflow-auto rounded-md border border-line">
            <table className="w-full min-w-150 text-sm">
              <thead className="sticky top-0 bg-raised"><tr className="text-left text-xs text-faint">{["Step", "Time", "Phase", "What", "Records", "Seal"].map((t) => <th key={t} scope="col" className="px-3 py-1.5 font-medium">{t}</th>)}</tr></thead>
              <tbody>
                {trace.data.steps.map((s) => <tr key={s.step_index} className="border-t border-line align-top"><td className="num px-3 py-1.5 text-faint">{s.step_index}</td><td className="num px-3 py-1.5 text-faint">{clock(s.timestamp)}</td><td className="px-3 py-1.5 text-soft">{sentence(s.phase)}</td><td className="px-3 py-1.5"><span className="font-mono text-xs break-all">{s.action}</span>{s.notes && <span className="block text-soft">{say(s.notes)}</span>}</td><td className="px-3 py-1.5"><span className="flex flex-wrap gap-1">{s.evidence_ids.map((id) => <Cite key={id} id={id} />)}</span></td><td className="px-3 py-1.5 font-mono text-xs text-faint">{s.step_hash?.slice(0, 10)}</td></tr>)}
              </tbody>
            </table>
          </div>
        )}
      </Fold>
      <Fold title="What was read, and what it took" about="The copy, the queries and the run" onOpen={() => setWanted(true)}>
        <dl className="grid gap-x-8 gap-y-2 sm:grid-cols-[12rem_1fr]">
          {usage && <><dt className="text-soft">Work on the copy</dt><dd>{count(usage.read_queries, "read-only query", "read-only queries")}, {count(usage.replays, "rebuild")} of the report{trace.data && `, ${trace.data.usage.wall_clock_seconds.toFixed(1)} seconds in all`}</dd></>}
          {usage && <><dt className="text-soft">Language model</dt><dd>{usage.model_calls || trace.data?.usage.llm_calls_answered ? `${count(usage.model_calls || trace.data?.usage.llm_calls_answered || 0, "answer")} used. The verdict comes from the tests.` : "None was used. Every step here is a query, a test or a rule."}</dd></>}
          {source.days_copied !== undefined && <><dt className="text-soft">Copied</dt><dd>{count(source.days_copied, "day")}{source.rows_copied && `: ${list(Object.entries(source.rows_copied).map(([table, rows]) => `${amount(rows)} rows of ${table}`))}`}</dd></>}
          {source.head && <><dt className="text-soft">Repository at</dt><dd className="font-mono text-sm">{source.head.slice(0, 12)}</dd></>}
          {source.text_columns_left_out && Object.keys(source.text_columns_left_out).length > 0 && <><dt className="text-soft">Text left out</dt><dd>{list(Object.entries(source.text_columns_left_out).map(([table, columns]) => `${columns.join(", ")} of ${table}`))}</dd></>}
          {reading && <><dt className="text-soft">Files understood</dt><dd>{list(Object.entries(reading.understood).map(([what, n]) => `${amount(n)} ${what.replaceAll("_", " ")}`)) || "none"}</dd></>}
          {reading?.assumed?.length ? <><dt className="text-soft">Taken as given</dt><dd>{reading.assumed.map(sentence).join(". ")}</dd></> : null}
          {reading?.not_used?.length ? <><dt className="text-soft">Not used</dt><dd>{reading.not_used.map(sentence).join(". ")}</dd></> : null}
          <dt className="text-soft">Secrets masked</dt><dd>{masked ? count(masked, "value") : "none found"}</dd>
          {court.run && <><dt className="text-soft">Engine</dt><dd>version {court.run.version}, <span className="font-mono text-sm">{court.run.code_config_sha256.slice(0, 16)}</span></dd></>}
          {pack.plan_hash && <><dt className="text-soft">Seal of this answer</dt><dd className="font-mono text-sm break-all">{pack.plan_hash}</dd></>}
        </dl>
      </Fold>
      {incident.similar.length > 0 && (
        <Fold title="Similar cases" about="Playbooks and past incidents that read like this one. They decide nothing.">
          <ul className="space-y-2">{incident.similar.map((f) => <li key={f.link}><Link to={f.kind === "incident" ? `/incidents/${encodeURIComponent(f.link)}` : `/playbooks?q=${encodeURIComponent(f.title)}`} className="font-medium text-cyan underline-offset-3 hover:underline">{f.title}</Link><p className="text-sm text-soft">{f.excerpt}</p></li>)}</ul>
        </Fold>
      )}
    </Panel>
  );
}
