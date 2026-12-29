import { FlaskConical, Gavel, HardHat, type LucideIcon, ScanSearch } from "lucide-react";
import { cn } from "@/lib/cn";
import { approvalOf } from "@/lib/incident";
import { count } from "@/lib/words";
import type { Incident } from "@/types/api";

interface Part { icon: LucideIcon; title: string; who: string; state: string; look: "done" | "now" | "ahead" | "off"; outside?: boolean }

// From a recommendation to a repaired platform. The hatched part happens outside Secant, and nothing on this page can start it.
export function Lane({ incident }: { incident: Incident }) {
  const plan = incident.package.remediation_recommendation, { status } = incident, checked = incident.checks_after.at(-1), agreed = ["approved", "fixed", "not_fixed"].includes(status), refused = ["rejected", "sent_back"].includes(status), steps = plan?.steps.length ?? 0;
  const parts: Part[] = [
    { icon: FlaskConical, title: "Recommended", who: "by Secant", state: steps ? `${count(steps, "step")} prepared${plan?.replay?.passes ? ", tried on the copy" : ""}` : "No repair proposed", look: steps ? "done" : "off" },
    { icon: Gavel, title: "Decided", who: "by an approver", state: ["approved", "not_fixed", "fixed"].includes(status) ? "Approved" : approvalOf(incident).word, look: status === "waiting" ? "now" : "done" },
    { icon: HardHat, title: "Carried out", who: "by an engineer, outside Secant", outside: true, state: !steps || refused ? "Nothing to carry out" : status === "waiting" ? "Not before an approval" : checked ? "The day was read again since" : "Not seen yet", look: !steps || refused ? "off" : status === "fixed" ? "done" : agreed ? "now" : "ahead" },
    { icon: ScanSearch, title: "Checked again", who: "by Secant, reading only", state: !steps || refused ? "Nothing to check" : checked ? (checked.status === "FIXED" ? "Every planned check passes" : checked.status === "NOT_FIXED" ? "At least one check fails" : "Some checks could not be read") : "After the repair", look: !steps || refused ? "off" : status === "fixed" ? "done" : checked ? "now" : "ahead" },
  ];
  return (
    <ol aria-label="From the recommendation to the repair" className="grid overflow-hidden rounded-lg border border-line sm:grid-cols-2 lg:grid-cols-4">
      {parts.map((p) => (
        <li key={p.title} aria-current={p.look === "now" ? "step" : undefined} className={cn("flex gap-3 border-line bg-panel px-4 py-3 not-first:border-l max-lg:border-b", p.outside && "hatch border-l-2! border-dashed border-l-edge!")}>
          <span className={cn("grid size-8 shrink-0 place-items-center rounded-full border", p.look === "done" ? "border-green/60 bg-panel text-green" : p.look === "now" ? "border-amber bg-panel text-amber" : "border-edge bg-panel text-faint")}><p.icon className="size-4" aria-hidden /></span>
          <div className="min-w-0"><p className={cn("wide leading-tight font-semibold", (p.look === "ahead" || p.look === "off") && "text-soft")}>{p.title}</p><p className="text-xs text-faint">{p.who}</p><p className={cn("mt-1 text-sm leading-snug", p.look === "now" ? "text-amber" : p.look === "done" ? "text-ink" : "text-soft")}>{p.state}</p></div>
        </li>
      ))}
    </ol>
  );
}
