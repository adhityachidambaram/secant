import type { DecisionKind, Incident } from "../types/api.ts";

export type Subject = "plan" | "conditional" | "diagnosis" | "dismissal" | "unproven";

// What an approval would mean for this incident. It is never the order to carry something out.
export function subjectOf(incident: Incident): Subject {
  const plan = incident.package.remediation_recommendation;
  if (incident.verdict === "FALSE_ALARM") return incident.band === "LOW" ? "unproven" : "dismissal";
  return plan?.only_if ? "conditional" : plan?.steps.length ? "plan" : "diagnosis";
}

const AGREE: Record<Subject, [label: string, button: string]> = {
  plan: ["Approve this plan", "Approve the plan"],
  conditional: ["Approve this plan: the change was not meant to move the number", "Approve the plan"],
  diagnosis: ["Agree with this diagnosis", "Agree with the diagnosis"],
  dismissal: ["Close it as a false alarm", "Close as a false alarm"],
  unproven: ["Close it: no fault was found", "Close it"],
};

export const choicesOf = (incident: Incident): { value: DecisionKind; label: string; button: string }[] => [
  { value: "approve", label: AGREE[subjectOf(incident)][0], button: AGREE[subjectOf(incident)][1] },
  { value: "reject", label: "Reject it", button: "Reject" },
  { value: "send_back", label: "Send it back with a question", button: "Send back" },
];

export function recorded(incident: Incident, decision: DecisionKind): string {
  if (decision !== "approve") return decision === "reject" ? "Rejected and recorded." : "Sent back and recorded.";
  return incident.package.remediation_recommendation?.steps.length ? "Approved and recorded. Nothing has been carried out: a person does that, outside Secant." : "Your agreement is recorded.";
}
