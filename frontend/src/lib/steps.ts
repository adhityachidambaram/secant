import type { Band, CheckResult, Run, RunEvent, Verdict } from "../types/api.ts";
import { BAND, RESULT, amount, count, finding, list, nameOf, plain, readable, sentence } from "./words.ts";

export interface StepLine { id: number; seconds: number; text: string; items: string[]; tone: "plain" | "strong" | "wait" | "copy" }

const TOOL: Record<string, string> = {
  get_metrics: "Read the measurements of every table", get_lineage: "Read the pipeline map", get_logs: "Read the logs", get_metadata: "Read the table layouts", fetch_git_diffs: "Read the commits",
  read_source_data: "Read the source rows", read_config: "Read the settings", search_incidents: "Looked for similar past incidents",
};
const kind = (name: string): string => name.replace(/^\d+_/, "").replaceAll("_", " ");

// The steps a run streams, each as a line for people. Tests of single suspects are counted together.
export function stepLines(events: RunEvent[]): StepLine[] {
  const began = Date.parse(events[0]?.at ?? ""), lines: StepLine[] = [], tested = new Set<string>();
  const add = (e: RunEvent, text: string, more: Partial<StepLine> = {}) => lines.push({ id: e.id, seconds: (Date.parse(e.at) - began) / 1000, text, items: [], tone: "plain", ...more });
  for (const e of events) {
    const d = e.detail, [what = "", which = ""] = String(d.action ?? "").split(":");
    switch (e.stage) {
      case "tested": {
        tested.add(String(d.id));
        const text = `Put ${count(tested.size, "suspect")} through the first tests`, known = lines.find((l) => l.text.startsWith("Put "));
        if (known) known.text = text; else add(e, text);
        break;
      }
      case "scan": {
        const found = (d.found as string[] | undefined) ?? [];
        add(e, found.length ? `Looked at every table and found ${count(found.length, "thing")} out of the ordinary` : "Looked at every table: nothing out of the ordinary", { items: found.slice(0, 8).map((f) => readable(plain(f))) });
        break;
      }
      case "signal": {
        const alert = d.alert as { observed: number | null; expected: number | null } | undefined;
        if (alert) add(e, alert.observed === null ? `${d.report} was not built` : `${d.report} says ${amount(alert.observed)}${alert.expected === null ? "" : ` where ${amount(alert.expected)} was expected`}`);
        break;
      }
      case "replayed": {
        const members = (d.members as string[] | undefined) ?? [];
        add(e, `Rebuilt the report ${count(Number(d.replays), "time")} on the read-only copy. ${members.length ? `The number comes back with ${list(members.map((m) => (m.includes(":") ? `${nameOf(m)} undone` : `the rows of ${m} repaired`)))}.` : "No undo brings the number back."}`, { tone: "copy" });
        break;
      }
      case "verdict": {
        const causes = (d.causes as string[] | undefined)?.length ? (d.causes as string[]) : d.root ? [String(d.root)] : [], band = d.band as Band;
        add(e, `${finding(d.verdict as Verdict, band)}${band === "LOW" ? "" : `, ${BAND[band]}`}${causes.length ? `: ${list(causes.map((c) => nameOf(c)))}` : ""}`, { tone: "strong" });
        break;
      }
      case "sorted": add(e, `Sorted the evidence: ${list([count(Number(d.files), "file"), count(Number(d.parts), "part"), count(Number(d.moments), "moment")])}${d.unread ? `. ${count(Number(d.unread), "file")} could not be used in full` : ""}`); break;
      case "gate": add(e, "Stopped. A person decides from here.", { tone: "wait" }); break;
      case "verify": add(e, `${sentence(String(d.action ?? ""))}${d.result ? `. ${RESULT[d.result as CheckResult]}` : ""}`, { items: d.why ? [sentence(String(d.why))] : [], tone: d.result ? "strong" : "plain" }); break;
      case "suspect": case "weighed": case "diagnose": break;
      default:
        if (what) add(e, what === "executed" ? (TOOL[which] ?? `Read with ${which.replaceAll("_", " ")}`) : what === "classified" ? `Looks like: ${kind(which)}` : what === "loaded_playbook" ? `Took the playbook for ${kind(which)}` : sentence(String(d.action)));
        else if (d.alert) add(e, `Opened the alert on ${String(d.node ?? e.stage)}`);
    }
  }
  return lines;
}

export const lastWord = (run: Run): string => sentence(plain((run.message ?? "").replaceAll(`${run.day}: `, "")));
