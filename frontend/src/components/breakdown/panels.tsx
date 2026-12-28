import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Chip, type Tone } from "@/components/ui/chip";
import { Choice } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { FILE_STATUS, MOMENT, sizeOf, sparkline } from "@/lib/breakdown";
import { brief, clock, count, day, moment, sentence } from "@/lib/words";
import type { Breakdown, FileStatus, MomentKind, OddReading } from "@/types/api";

const FILE: Record<FileStatus, Tone> = { processed: "green", "partially processed": "amber", corrupted: "red", unsupported: "amber", irrelevant: "neutral", "needs a person": "amber" };
const KIND: Record<MomentKind, Tone> = { alert: "amber", change: "cyan", run: "neutral", failure: "red", error: "red", reading: "violet" };
const ONE: Record<MomentKind, string> = { alert: "Alert", change: "Change", run: "Run", failure: "Failed run", error: "Error line", reading: "Reading" };

export function FilesPanel({ found }: { found: Breakdown }) {
  const [only, setOnly] = useState<FileStatus | "all">("all"), states = [...new Set(found.files.map((f) => f.status))], shown = found.files.filter((f) => only === "all" || f.status === only);
  return (
    <Panel flush title="Files" about={found.source === "files" ? "What became of every file that was handed in." : "The evidence as Secant collected it."}
      aside={states.length > 1 && <Choice aria-label="Show files" value={only} onChange={(e) => setOnly(e.target.value as FileStatus | "all")} className="h-7.5 w-auto text-sm"><option value="all">All files</option>{states.map((s) => <option key={s} value={s}>{FILE_STATUS[s]}</option>)}</Choice>}>
      <ul className="scroll-thin max-h-96 divide-y divide-line overflow-y-auto">
        {shown.map((f, i) => (
          <li key={`${f.file}${i}`} className="px-4 py-2.5">
            <p className="flex flex-wrap items-center gap-x-2.5 gap-y-1"><span className="min-w-0 font-mono text-sm break-all">{f.file}</span><Chip tone={FILE[f.status]}>{FILE_STATUS[f.status]}</Chip><span className="ml-auto text-xs text-faint">{f.kind !== "unknown" && sentence(f.kind)}{f.bytes !== null && <span className="num">{f.kind !== "unknown" && ", "}{sizeOf(f.bytes)}</span>}</span></p>
            {f.note && <p className="mt-0.5 text-sm break-words text-soft">{sentence(f.note)}</p>}
          </li>
        ))}
      </ul>
      {found.more_files > 0 && <p className="border-t border-line px-4 py-2.5 text-sm text-soft">{count(found.more_files, "more file")} not listed here.</p>}
    </Panel>
  );
}

export function MomentsPanel({ found }: { found: Breakdown }) {
  const [only, setOnly] = useState<MomentKind | "all">("all"), [all, setAll] = useState(false), kinds = [...new Set(found.moments.map((m) => m.kind))], fits = found.moments.filter((m) => only === "all" || m.kind === only), shown = all ? fits : fits.slice(0, 14);
  if (!found.moments.length) return null;
  return (
    <Panel flush title="What happened, in order" about={`Taken from the evidence as it stands there, in the platform's own time. The order alone proves no cause.${found.source === "files" ? " Beside each stands the file and the line that says so." : ""}`}
      aside={kinds.length > 1 && <Choice aria-label="Show moments" value={only} onChange={(e) => setOnly(e.target.value as MomentKind | "all")} className="h-7.5 w-auto text-sm"><option value="all">Everything</option>{kinds.map((k) => <option key={k} value={k}>{MOMENT[k]}</option>)}</Choice>}>
      <ol className="divide-y divide-line">
        {shown.map((m, i) => (
          <li key={i} className="grid grid-cols-[4.5rem_minmax(0,1fr)] gap-x-3 px-4 py-2.5">
            <time className="num text-sm">{clock(m.at) || day(m.at, false)}<span className="block text-xs text-faint">{clock(m.at) && day(m.at, false)}</span></time>
            <div className="min-w-0">
              <p className="flex flex-wrap items-center gap-2"><Chip tone={KIND[m.kind]}>{ONE[m.kind]}</Chip>{m.part && <span className="font-mono text-sm break-all">{m.part}</span>}</p>
              <p className="mt-1 text-sm break-words">{sentence(m.what)}</p>
              {m.where && <p className="mt-0.5 font-mono text-xs break-all text-faint">{m.where.file}, line {m.where.line}</p>}
            </div>
          </li>
        ))}
      </ol>
      {(fits.length > 14 || found.more_moments > 0) && <div className="flex flex-wrap items-center gap-3 border-t border-line px-4 py-2.5 text-sm text-soft">{fits.length > 14 && <Button variant="ghost" onClick={() => setAll(!all)}>{all ? "Show fewer" : `Show ${count(fits.length - 14, "more moment")}`}</Button>}{found.more_moments > 0 && <span>{count(found.more_moments, "later moment")} not listed here.</span>}</div>}
    </Panel>
  );
}

const W = 260, H = 64;
function Reading({ r }: { r: OddReading }) {
  const line = sparkline(r.points, r.usual, W, H), since = r.since ? Date.parse(`${r.since}Z`) / 1000 : null, last = r.points.at(-1)?.[1];
  return (
    <li className="min-w-0 rounded-md border border-line bg-sunk p-3">
      <p className="truncate font-mono text-sm" title={r.part}>{r.part}</p>
      <p className="text-sm break-words text-soft">{sentence(r.text)}</p>
      {r.points.length > 1 && (
        <svg viewBox={`0 -3 ${W} ${H + 6}`} preserveAspectRatio="none" className="mt-2 h-16 w-full" role="img" aria-label={`${r.measure} of ${r.part}: usually ${brief(r.usual)}, last ${brief(last ?? 0)}`}>
          <line x1={0} x2={W} y1={line.usual} y2={line.usual} strokeDasharray="4 4" vectorEffect="non-scaling-stroke" className="stroke-faint" />
          {since !== null && <line x1={line.x(since)} x2={line.x(since)} y1={-3} y2={H + 3} vectorEffect="non-scaling-stroke" className="stroke-amber" />}
          <path d={line.path} fill="none" strokeWidth={1.5} vectorEffect="non-scaling-stroke" className="stroke-violet" />
        </svg>
      )}
      <p className="num mt-1.5 flex justify-between gap-2 text-xs text-faint"><span>usually {brief(r.usual)}</span>{r.since && <span className="text-amber">since {moment(r.since)}</span>}</p>
    </li>
  );
}

export function ReadingsPanel({ found }: { found: Breakdown }) {
  if (!found.readings_seen) return null;
  return (
    <Panel title="Readings out of their range" about={`${count(found.readings_seen, "reading")} were looked at${found.readings.length ? ". The dashed line is the usual level, the upright one marks when it left it." : ", and none left its usual range."}`}>
      {found.readings.length > 0 && <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">{found.readings.map((r) => <Reading key={`${r.part}${r.measure}`} r={r} />)}</ul>}
    </Panel>
  );
}

export function GapsPanel({ found }: { found: Breakdown }) {
  const lists = [["Assumed", "Not written in the evidence. A wrong one can change the answer.", found.assumed], ["Not used", "Seen, but left out, with the reason.", found.not_used], ["Missing", "What would make the answer surer.", found.missing]] as const, some = lists.filter(([, , l]) => l.length);
  if (!some.length) return null;
  return (
    <Panel flush title="What the evidence leaves open">
      <div className="divide-y divide-line">
        {some.map(([title, about, items]) => (
          <section key={title} className="px-4 py-3.5"><h3 className="text-base font-medium">{title}</h3><p className="text-sm text-faint">{about}</p><ul className="scroll-thin mt-2 max-h-64 list-disc space-y-1 overflow-y-auto pl-4.5 text-sm text-soft">{items.map((t, i) => <li key={i} className="break-words">{sentence(t)}</li>)}</ul></section>
        ))}
      </div>
    </Panel>
  );
}
