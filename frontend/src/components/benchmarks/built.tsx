import { useState } from "react";
import { Chip } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { Segmented } from "@/components/ui/segmented";
import { GROUP, exact, groupName, settled, share, testName, total } from "@/lib/benchmarks";
import { BAND, count, sentence } from "@/lib/words";
import type { Benchmarks } from "@/types/api";
import { Of, ShareBar, ShareTable } from "./share";

export const Synthetic = () => <Chip tone="violet">Synthetic</Chip>;

export function LedgerPanel({ data }: { data: Benchmarks }) {
  const sides = [["With a ledger", data.with_ledger, true], ["Without one", data.without_ledger, false]] as const;
  return (
    <Panel flush title="With and without a ledger" about={`${count(data.with_ledger.n, "incident")} with a known cause, solved twice.`} aside={<Synthetic />}>
      <div className="grid divide-line sm:grid-cols-2 sm:divide-x">
        {sides.map(([title, s, ledger]) => {
          const firm = settled(data, ledger), facts: [string, string][] = [["Settled answers that were right", `${firm.right} of ${firm.n}`], ["Innocent changes blamed", String(s.innocent_blamed)], ["Both causes named, when there were two", `${s.both_named} of ${s.both_n}`]];
          return (
            <div key={title} className="p-4 max-sm:border-b max-sm:border-line">
              <h3 className="text-base">{title}</h3>
              <p className="mt-1 flex items-baseline gap-2"><span className="num wide text-3xl font-semibold">{exact(share(s))}</span><span className="text-sm text-soft">of the causes named right</span></p>
              <div className="my-2.5"><ShareBar right={s.right} n={s.n} hue={ledger ? "ledger" : "plain"} range={s.right_95} /></div>
              <p className="text-xs text-faint"><Of right={s.right} n={s.n} />, 95% range {exact(s.right_95[0])} to {exact(s.right_95[1])}</p>
              <dl className="mt-3 space-y-1.5 border-t border-line pt-3 text-sm">{facts.map(([name, value]) => <div key={name} className="flex justify-between gap-3"><dt className="text-soft">{name}</dt><dd className="num font-medium whitespace-nowrap">{value}</dd></div>)}</dl>
            </div>
          );
        })}
      </div>
    </Panel>
  );
}

export function BandsPanel({ data }: { data: Benchmarks }) {
  const [side, setSide] = useState<"with" | "without">("with"), bare = side === "without";
  return (
    <Panel flush title="Does the stated confidence hold?" about="How often an answer was right, by how sure Secant said it was." aside={<Synthetic />}>
      <div className="px-4 pt-3"><Segmented label="Ledger" value={side} onChange={setSide} options={[{ value: "with", label: "With a ledger" }, { value: "without", label: "Without one" }]} /></div>
      <ShareTable hue={bare ? "plain" : "ledger"} head={["Secant said", "Was right", ""]} rows={data.bands.map((b) => ({ key: b.band, name: sentence(BAND[b.band]), right: bare ? b.right_without_ledger : b.right, n: bare ? b.n_without_ledger : b.n, note: bare && !b.n_without_ledger ? "Never given without a ledger" : b.band === "LOW" ? "A lead, not an answer" : undefined }))} />
    </Panel>
  );
}

export function GroupsPanel({ data }: { data: Benchmarks }) {
  return (
    <Panel flush title="By kind of incident" about="The bar is with a ledger, the notch without one." aside={<Synthetic />}>
      <ShareTable hue="ledger" head={["Incidents", "Cause named right", ""]} rows={data.groups.toSorted((a, b) => share(b) - share(a) || b.n - a.n).map((g) => ({ key: g.name, name: groupName(g.name), note: GROUP[g.name]?.[1], right: g.right, n: g.n, notch: g.right_without_ledger / g.n }))} />
    </Panel>
  );
}

export function TestsPanel({ data }: { data: Benchmarks }) {
  return (
    <Panel flush title="What each test carries" about={`The same ${count(data.switched_off[0]?.n ?? 0, "incident")}, each time with one test switched off.`} aside={<Synthetic />}>
      <ShareTable hue="ledger" head={["Engine", "Cause named right", ""]} last="Settled, but wrong" rows={data.switched_off.map((t) => ({ key: t.test ?? "all", name: testName(t)[0], note: testName(t)[1], strong: t.test === null, right: t.right, n: t.n, end: t.settled_wrong }))} />
      <p className="border-t border-line px-4 py-2.5 text-xs text-faint">Seed {data.switched_off_seed}, an earlier set than the tables above.</p>
    </Panel>
  );
}

export function PartsPanel({ title, about, rows }: { title: string; about: string; rows: Benchmarks["cloud"] }) {
  return <Panel flush title={title} about={about} aside={<Synthetic />}><ShareTable hue="ledger" head={["", "Cause named right", ""]} rows={[...rows.map((r) => ({ key: r.name, name: r.name.replaceAll("`", ""), right: r.right, n: r.n })), { key: "all", ...total(rows), strong: true }]} /></Panel>;
}
