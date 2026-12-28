import { Link } from "react-router";
import { SeverityChip, StatusChip } from "@/components/investigation/marks";
import { ago, count, day, finding, here, inShort, BAND } from "@/lib/words";
import type { IncidentLine } from "@/types/api";

export function IncidentTable({ incidents, decide }: { incidents: IncidentLine[]; decide?: boolean }) {
  return (
    <div className="scroll-thin overflow-x-auto">
      <table className="w-full min-w-180 text-base">
        <thead><tr className="border-b border-line text-left text-xs text-faint"><th scope="col" className="py-2 pr-3 pl-4 font-medium">What Secant found</th><th scope="col" className="px-3 py-2 font-medium">How sure</th><th scope="col" className="px-3 py-2 font-medium">Severity</th><th scope="col" className="px-3 py-2 font-medium">Status</th><th scope="col" className="px-3 py-2 font-medium">Owner</th><th scope="col" className="py-2 pr-4 pl-3 text-right font-medium">Found</th></tr></thead>
        <tbody>
          {incidents.map((i) => (
            <tr key={i.id} className="border-b border-line align-top last:border-0 hover:bg-raised/40">
              <th scope="row" className="max-w-120 py-2.5 pr-3 pl-4 text-left font-normal"><Link to={`/incidents/${encodeURIComponent(i.id)}`} className="font-medium underline-offset-3 hover:text-cyan hover:underline">{inShort(i.headline)}</Link><span className="mt-0.5 block text-xs text-faint"><span className="font-mono">{i.number}</span>, {day(i.day)}, <span className="font-mono">{i.id}</span></span></th>
              <td className="px-3 py-2.5 text-sm">{finding(i.verdict, i.band)}{i.band !== "LOW" && <span className="block text-xs text-faint">{BAND[i.band]}</span>}</td>
              <td className="px-3 py-2.5"><SeverityChip severity={i.severity} /></td>
              <td className="px-3 py-2.5"><StatusChip status={i.status} />{decide && i.status === "waiting" && <Link to={`/approvals?incident=${encodeURIComponent(i.id)}`} className="mt-1 block text-sm font-medium text-cyan underline-offset-3 hover:underline">Review and decide</Link>}</td>
              <td className="px-3 py-2.5 text-sm">{i.owner ?? <span className="text-faint">Nobody yet</span>}{i.comments > 0 && <span className="block text-xs text-faint">{count(i.comments, "comment")}</span>}</td>
              <td className="num py-2.5 pr-4 pl-3 text-right text-sm whitespace-nowrap text-soft" title={here(i.opened_at)}>{ago(i.opened_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
