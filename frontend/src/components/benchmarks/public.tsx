import { Chip } from "@/components/ui/chip";
import { Panel } from "@/components/ui/panel";
import { exact, together } from "@/lib/benchmarks";
import { cn } from "@/lib/cn";
import type { Benchmarks, Ranked } from "@/types/api";
import { Of, ShareBar } from "./share";

const External = () => <Chip tone="cyan">External data</Chip>;

type Row = Ranked & { right_95?: [number, number] };
function Ranking({ rows, first, sum }: { rows: Row[]; first: string; sum?: boolean }) {
  const shown: Row[] = sum ? [...rows, together(rows)] : rows;
  return (
    <div className="scroll-thin overflow-x-auto">
      <table className="w-full min-w-140 text-base">
        <thead>
          <tr className="text-left text-xs text-faint"><th scope="col" rowSpan={2} className="border-b border-line py-2 pr-3 pl-4 align-bottom font-medium">{first}</th><th scope="colgroup" colSpan={3} className="px-3 pt-2 font-medium text-soft">Secant</th><th scope="colgroup" colSpan={2} className="pt-2 pr-4 pl-3 text-right font-medium text-soft">BARO, for comparison</th></tr>
          <tr className="border-b border-line text-left text-xs text-faint"><th scope="col" className="w-1/4 px-3 pb-2 font-medium">Faulty service first</th><th scope="col" className="px-3 pb-2 text-right font-medium">first</th><th scope="col" className="px-3 pb-2 text-right font-medium">in three</th><th scope="col" className="px-3 pb-2 text-right font-medium">first</th><th scope="col" className="pr-4 pb-2 pl-3 text-right font-medium">in three</th></tr>
        </thead>
        <tbody>
          {shown.map((r, i) => (
            <tr key={r.name} className={cn("border-b border-line last:border-0", i === rows.length && "font-semibold")}>
              <th scope="row" className="py-2 pr-3 pl-4 text-left font-[inherit]">{r.name}{r.right_95 && <span className="block text-xs font-normal text-faint">95% range {exact(r.right_95[0])} to {exact(r.right_95[1])}</span>}</th>
              <td className="px-3 py-2"><ShareBar right={r.secant} n={r.n} hue="public" range={r.right_95} /></td>
              <td className="px-3 py-2 text-right text-sm"><Of right={r.secant} n={r.n} /></td><td className="px-3 py-2 text-right text-sm"><Of right={r.secant_three} n={r.n} /></td>
              <td className="px-3 py-2 text-right text-sm"><Of right={r.baro} n={r.n} /></td><td className="py-2 pr-4 pl-3 text-right text-sm"><Of right={r.baro_three} n={r.n} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function PublicPanels({ data }: { data: Benchmarks }) {
  const { systems, faults, blind, source } = data.public;
  return (
    <>
      <Panel flush title="Blind tests" about="The rule was frozen before these files were downloaded." aside={<External />}><Ranking rows={blind} first="Set" /></Panel>
      <Panel flush title={`${source}, by system`} about="Failures that other researchers injected into three running systems. The rule was developed on these." aside={<External />}><Ranking rows={systems} first="System" sum /></Panel>
      <Panel flush title={`${source}, by what was injected`} aside={<External />}><Ranking rows={faults} first="Fault" /></Panel>
    </>
  );
}
