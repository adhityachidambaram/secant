import { useState } from "react";
import { Choice, Field } from "@/components/ui/field";
import { Panel } from "@/components/ui/panel";
import { Empty, Failed, Skeleton } from "@/components/ui/states";
import { useMoreBenchmarks } from "@/hooks/queries";
import { besides, detectorName, exact, groupName, share } from "@/lib/benchmarks";
import { cn } from "@/lib/cn";
import { amount, count, percent, sentence } from "@/lib/words";
import type { DetectorScore, LiveScore, MoreBenchmarks, VersionScore } from "@/types/api";
import { Synthetic } from "./built";
import { Of, ShareBar } from "./share";

const Loaded = ({ children }: { children: (data: MoreBenchmarks) => React.ReactNode }) => {
  const { data, isPending, error, refetch } = useMoreBenchmarks();
  return isPending ? <Skeleton rows={7} /> : data ? children(data) : <Failed problem={error} retry={() => void refetch()} />;
};
const Head = ({ names }: { names: string[] }) => <thead><tr className="border-b border-line text-left text-xs text-faint">{names.map((n, i) => <th key={n} scope="col" className={cn("px-3 py-2 font-medium first:pl-4 last:pr-4", i > 0 && "text-right")}>{n}</th>)}</tr></thead>;
const cell = "num px-3 py-2 text-right last:pr-4", first = "px-3 py-2 pl-4 text-left font-normal leading-snug", line = "border-b border-line last:border-0", wide = "scroll-thin overflow-x-auto";

export const ComparePanels = () => <Loaded>{(data) => <>{data.versions.length > 1 ? <Versions all={data.versions} /> : <Panel><Empty title="Only one version was measured" className="p-0" /></Panel>}{data.methods.length > 0 && <Methods data={data} />}</>}</Loaded>;

function Versions({ all }: { all: VersionScore[] }) {
  const [one, setOne] = useState(all.find((v) => v.key === "before")?.key ?? all[1]?.key), [two, setTwo] = useState(all[0]?.key), a = all.find((v) => v.key === one), b = all.find((v) => v.key === two);
  const whole = (v?: VersionScore) => v?.groups.find((g) => g.name === "all"), wa = whole(a), wb = whole(b);
  const facts = wa && wb ? ([["Cause named right", exact(share(wa)), exact(share(wb))], ["Sure, and wrong", amount(wa.settled_wrong), amount(wb.settled_wrong)], ["Innocent changes blamed", amount(wa.innocent_blamed), amount(wb.innocent_blamed)], ["Seconds, the middle one", wa.median_seconds.toFixed(1), wb.median_seconds.toFixed(1)], ["Seconds, the slowest", wa.slowest_seconds.toFixed(0), wb.slowest_seconds.toFixed(0)]] as const) : [];
  const pick = (label: string, value: string | undefined, set: (v: string) => void) => <Field label={label}><Choice value={value} onChange={(e) => set(e.target.value)}>{all.map((v) => <option key={v.key} value={v.key}>{v.name}</option>)}</Choice></Field>;
  return (
    <Panel flush title="Two versions, the same incidents" about={wa ? `${count(wa.n, "incident")} with a known cause, seed ${a?.seed}.` : undefined} aside={<Synthetic />}>
      <div className="grid gap-4 px-4 pt-3 pb-1 sm:grid-cols-2">{pick("Compare", one, setOne)}{pick("With", two, setTwo)}</div>
      {a && b && (
        <div className="grid items-start xl:grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)]">
          <table className="w-full text-base"><Head names={["All together", a.name, b.name]} /><tbody>{facts.map(([what, x, y]) => <tr key={what} className={line}><th scope="row" className={first}>{what}</th><td className={cell}>{x}</td><td className={cn(cell, "font-semibold")}>{y}</td></tr>)}</tbody></table>
          <div className={wide}><table className="w-full min-w-120 text-base"><Head names={["Kind of incident, the biggest difference first", a.name, b.name, "Difference"]} /><tbody>{besides(a, b).map((g) => <tr key={g.name} className={line}><th scope="row" className={first}>{groupName(g.name)}</th><td className={cell}><Of right={g.a.right} n={g.a.n} /></td><td className={cell}><Of right={g.b.right} n={g.b.n} /></td><td className={cn(cell, g.more > 0 ? "text-green" : g.more < 0 ? "text-red" : "text-faint")}>{Math.abs(g.more) < 0.0005 ? "none" : `${g.more > 0 ? "+" : "−"}${(100 * Math.abs(g.more)).toFixed(0)} points`}</td></tr>)}</tbody></table></div>
        </div>
      )}
    </Panel>
  );
}

function Methods({ data }: { data: MoreBenchmarks }) {
  return (
    <Panel flush title="The engine and language models" about={`The same ${count(data.methods[0]?.n ?? 0, "incident")}, solved in four ways. An earlier engine and an earlier set than the tables above.`} aside={<Synthetic />}>
      <div className={wide}><table className="w-full min-w-150 text-base"><Head names={["Way", "Cause named right", "", "Sure, and wrong", "Seconds", "Tokens"]} /><tbody>{data.methods.map((m) => <tr key={`${m.way} ${m.model}`} className={line}><th scope="row" className={first}>{m.way}{m.model && <span className="block font-mono text-xs text-faint">{m.model}</span>}</th><td className="w-1/4 px-3 py-2"><ShareBar right={m.right} n={m.n} hue={m.model ? "plain" : "ledger"} /></td><td className={cell}><Of right={m.right} n={m.n} /></td><td className={cn(cell, m.confidently_wrong > 0 && "text-red")}>{m.confidently_wrong}</td><td className={cell}>{m.seconds}</td><td className={cell}>{amount(m.tokens)}</td></tr>)}</tbody></table></div>
      <p className="border-t border-line px-4 py-2.5 text-xs text-faint">Small models that run on one's own computer. Larger ones were not measured.</p>
    </Panel>
  );
}

export const WatchPanels = () => <Loaded>{(data) => <>{data.live && <Live live={data.live} />}{data.detection.length > 0 && <Days rows={data.detection} />}{data.speed.length > 0 && <Speed data={data} />}</>}</Loaded>;

function Live({ live }: { live: LiveScore }) {
  const ways = live.healthy.map((h) => h.detector), faults = [...new Set(live.faults.map((f) => f.fault))];
  return (
    <Panel flush title="Live readings of servers" about={`${live.servers} made-up servers, seed ${live.seed}. Secant's rules were set on another seed.`} aside={<Synthetic />}>
      <div className={wide}><table className="w-full min-w-140 text-base"><Head names={["", ...ways.map(detectorName)]} /><tbody>
        <tr className={line}><th scope="row" className={first}>Signals a day on a healthy server<span className="block text-xs text-faint">after {live.learning_days} days of learning</span></th>{live.healthy.map((h) => <td key={h.detector} className={cell}>{h.later}</td>)}</tr>
        <tr className={line}><th scope="row" className={first}>The same in the first {live.learning_days} days</th>{live.healthy.map((h) => <td key={h.detector} className={cell}>{h.first_days}</td>)}</tr>
        {faults.map((f) => <tr key={f} className={line}><th scope="row" className={first}>{f}<span className="block text-xs text-faint">seen within {count((live.faults.find((x) => x.fault === f)?.within_minutes ?? 60) / 60, "hour")}</span></th>{ways.map((w) => { const s = live.faults.find((x) => x.fault === f && x.detector === w); return <td key={w} className={cell}>{s && <Of right={s.seen} n={s.n} />}{s?.median_minutes != null && <span className="block text-xs text-faint">after {s.median_minutes.toFixed(0)} min</span>}</td>; })}</tr>)}
      </tbody></table></div>
    </Panel>
  );
}

function Days({ rows }: { rows: DetectorScore[] }) {
  const kinds = [...new Set(rows.map((r) => r.series))], [kind, setKind] = useState(kinds[0] ?? ""), ways = [...new Set(rows.map((r) => r.detector))], faults = [...new Set(rows.map((r) => r.fault))].filter((f): f is string => f !== null), of = (w: string, f: string | null) => rows.find((r) => r.series === kind && r.detector === w && r.fault === f);
  return (
    <Panel flush title="Odd days in a report or a table" about="How many false alarms a healthy series raises, and how many faults are seen." aside={<Synthetic />}>
      <div className="px-4 pt-3 pb-1 sm:w-80"><Field label="Kind of number"><Choice value={kind} onChange={(e) => setKind(e.target.value)}>{kinds.map((k) => <option key={k} value={k}>{sentence(k)}</option>)}</Choice></Field></div>
      <div className={wide}><table className="w-full min-w-130 text-base"><Head names={["", ...ways.map(detectorName)]} /><tbody>
        <tr className={line}><th scope="row" className={first}>False alarms in 100 healthy days</th>{ways.map((w) => <td key={w} className={cell}>{of(w, null)?.false_alarms_per_100_days}</td>)}</tr>
        {faults.map((f) => <tr key={f} className={line}><th scope="row" className={first}>Seen: {f}</th>{ways.map((w) => { const s = of(w, f); return <td key={w} className={cell}>{s?.seen == null ? "" : percent(s.seen)}{s?.median_day != null && <span className="block text-xs text-faint">on day {s.median_day}</span>}</td>; })}</tr>)}
      </tbody></table></div>
      <p className="border-t border-line px-4 py-2.5 text-xs text-faint">{ways.map((w) => `${detectorName(w)}: ${count(of(w, null)?.n ?? 0, "series", "series")}`).join(". ")}.</p>
    </Panel>
  );
}

function Speed({ data }: { data: MoreBenchmarks }) {
  return (
    <Panel flush title="How long it takes on a larger platform" about="The same lost revenue in a company that grows. Seconds, the middle of three times." aside={<Synthetic />}>
      <div className={wide}><table className="w-full min-w-140 text-base"><Head names={["Rows copied", "Other models", "Suspects", "Reading", "Investigating", "Cause found"]} /><tbody>{data.speed.map((r) => <tr key={`${r.rows_copied} ${r.models}`} className={line}><th scope="row" className={cn(first, "num")}>{amount(r.rows_copied)}</th><td className={cell}>{r.models}</td><td className={cell}>{r.suspects}</td><td className={cell}>{r.read_seconds.middle.toFixed(1)}</td><td className={cell}>{r.investigate_seconds.middle.toFixed(1)}</td><td className={cell}>{r.right ? "yes" : "no"}</td></tr>)}</tbody></table></div>
    </Panel>
  );
}
