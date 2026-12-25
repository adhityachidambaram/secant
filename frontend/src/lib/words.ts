// The words for what the service sends as codes, numbers and times. report/words.py says the same on the offline page; tests/test_web.py compares the two.
import type { Band, Change, CheckResult, DecisionKind, Outcome, RunState, Severity, Status, SuspectVerdict, Verdict } from "../types/api.ts";

export const VERDICT: Record<Verdict, string> = {
  ROOT_CAUSE: "Cause proven",
  LIKELY_CAUSE: "Most likely cause, not proven",
  INSUFFICIENT_EVIDENCE: "Not enough evidence to name a cause",
  FALSE_ALARM: "False alarm",
  NOT_RUN: "Nothing could be tested",
};

export const names = (verdict: Verdict): boolean => verdict === "ROOT_CAUSE" || verdict === "LIKELY_CAUSE";

// How sure the answer may sound. Below medium confidence a named cause is a lead, whatever a single test said about it.
export function finding(verdict: Verdict, band: Band): string {
  if (names(verdict) && band === "LOW") return "Not settled, a lead only";
  if (verdict === "FALSE_ALARM" && band === "LOW") return "No fault found, not proven";
  return verdict === "ROOT_CAUSE" && band !== "HIGH" ? "Cause found" : VERDICT[verdict];
}

export const STATUS: Record<Status, string> = {
  waiting: "Waiting for a decision",
  approved: "Approved",
  rejected: "Rejected",
  sent_back: "Sent back",
  fixed: "Fixed and checked",
  not_fixed: "Not fixed yet",
};

export const BAND: Record<Band, string> = { HIGH: "high confidence", MEDIUM: "medium confidence", LOW: "low confidence" };

export const RUN: Record<RunState, string> = {
  queued: "Waiting to start",
  running: "Running",
  quiet: "Nothing unusual",
  incident: "Incident found",
  verified: "Checked",
  failed: "Did not finish",
};

export const SUSPECT: Record<SuspectVerdict, string> = {
  CONFIRMED: "Cause",
  PLAUSIBLE: "Possible",
  OPEN: "Open",
  UNPLACED: "Not on the map",
  NOT_TESTABLE: "Could not be settled",
  SYMPTOM: "Downstream",
  CLEARED: "Ruled out",
};
export const RANK = Object.keys(SUSPECT) as SuspectVerdict[];

export interface Answer {
  root?: string | null;
  causes?: string[] | null;
  answer?: Verdict | null;
  band?: Band | null;
}

// What the table of suspects says about one of them. The answer as a whole decides what its first name may be called.
export function standing(id: string, verdict: SuspectVerdict | null, { root = null, causes = [], answer = null, band = null }: Answer = {}): string {
  if (id === root) return band === "LOW" ? "Best lead" : answer === "LIKELY_CAUSE" ? "Most likely" : "Cause";
  if (verdict === "CONFIRMED") return answer === null ? "Speaks against it" : band === "LOW" ? "Possible" : "Cause";
  if (causes?.includes(id)) return "Needed as well";
  return verdict ? SUSPECT[verdict] : "Being tested";
}

export const OUTCOME: Record<Outcome, string> = {
  SUPPORTS: "speaks against it",
  CLEARED: "rules it out",
  NOT_TESTABLE: "could not tell",
  SYMPTOM: "downstream of the fault",
};

export const RECORD: Record<string, string> = {
  change: "A change",
  run: "A run",
  metric: "A measurement",
  replay: "A replay on the copy",
  lineage: "What a job wrote",
  order: "The order of two runs",
  census: "Who shares it",
  contract: "The metric's definition",
  telemetry: "Readings",
};

export const SEVERITY: Record<Severity, string> = { CRITICAL: "Critical", HIGH: "High severity", MEDIUM: "Medium severity", LOW: "Low severity", INFO: "No impact" };
export const DECISION: Record<DecisionKind, string> = { approve: "Approved", reject: "Rejected", send_back: "Sent back" };
export const RESULT: Record<CheckResult, string> = { PASS: "Passes", FAIL: "Fails", CANNOT_TELL: "Could not be read" };

// Short name for the column, and the question the test asks.
export const TESTS: Record<string, [column: string, question: string]> = {
  T1: ["Before", "Did it happen before the alert?"],
  T2: ["Path", "Does it feed the report?"],
  T3: ["Output", "Does what it writes look unusual that day?"],
  T3n: ["New error", "Is the error new?"],
  T4: ["Sharing", "Do other jobs that share it fail the same way?"],
  LINK: ["Names it", "Does the change name what the error names?"],
  T5: ["Undo", "Does the number come back when it is undone on the copy?"],
  T8: ["Entry", "Does the number come back when what it wrote is repaired?"],
  T9: ["Order", "Was its table read before it was written?"],
  T7: ["Bad input", "Was it handed bad data by a step before it?"],
  T7u: ["First bad", "Were its inputs normal while its output was not?"],
  T7c: ["First bad", "Is it the first step whose output was off?"],
  T10: ["Readings", "Did its own measurements move before the first failure?"],
  T1h: ["Fine since", "Did healthy runs follow it?"],
  T6: ["Precedent", "Does it match a past incident?"],
};

const digits = new Intl.NumberFormat("en-GB", { maximumFractionDigits: 2 });
const money = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const compact = new Intl.NumberFormat("en-GB", { notation: "compact", maximumFractionDigits: 1 });

export const amount = (n: number | null | undefined): string => (n === null || n === undefined ? "none" : Number.isInteger(n) ? digits.format(n) : money.format(n));
export const brief = (n: number): string => (Math.abs(n) < 10000 ? digits.format(n) : compact.format(n));
export const signed = (n: number): string => `${n > 0 ? "+" : n < 0 ? "−" : ""}${amount(Math.abs(n))}`;
export const percent = (share: number): string => `${digits.format(Math.round(share * 1000) / 10)}%`;
// What was measured on a few hundred cases never honestly reads 0 or 100.
export const chance = (p: number): string => (p >= 0.995 ? "over 99%" : p < 0.005 ? "under 1%" : `${Math.round(p * 100)}%`);
export const count = (n: number, one: string, many = `${one}s`): string => `${digits.format(n)} ${n === 1 ? one : many}`;
export const list = (items: string[]): string => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`);
export const some = (items: string[], most = 12): string => list(items.length <= most ? items : [...items.slice(0, most), `${digits.format(items.length - most)} more`]);

// Starts a sentence with a capital letter, but never touches a name such as raw_orders.
export function sentence(text: string | null | undefined): string {
  const said = text ?? "";
  return /^[a-z]+(?![\w:./-])/.test(said) ? said.charAt(0).toUpperCase() + said.slice(1) : said;
}

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const parts = (iso: string | null | undefined): string[] => (iso ?? "").match(/^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d:\d\d))?/) ?? [];

// Times of the platform are shown as the platform wrote them, in its own time zone.
export function day(iso: string | null | undefined, long = true): string {
  const [, year, month, date] = parts(iso);
  if (!year) return iso ?? "";
  const name = MONTHS[Number(month) - 1] ?? "";
  return long ? `${Number(date)} ${name} ${year}` : `${Number(date)} ${name.slice(0, 3)}`;
}
export const clock = (iso: string | null | undefined): string => parts(iso)[4] ?? "";
export const moment = (iso: string | null | undefined): string => `${day(iso, false)}, ${clock(iso)}`;

// Times of the service itself are in UTC, and are shown in the reader's time zone.
export const instant = (iso: string): number => Date.parse(/[Z+]/.test(iso.slice(10)) ? iso : `${iso}Z`);
export const here = (iso: string): string => new Date(instant(iso)).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
export function ago(iso: string, now = Date.now()): string {
  const seconds = Math.max(0, Math.round((now - instant(iso)) / 1000));
  if (seconds < 45) return "just now";
  if (seconds < 3600) return `${Math.max(1, Math.round(seconds / 60))} min ago`;
  return seconds < 172800 ? `${count(Math.round(seconds / 3600), "hour")} ago` : `${count(Math.round(seconds / 86400), "day")} ago`;
}
export function apart(from: string | null | undefined, to: string | null | undefined): string {
  const minutes = Math.round((Date.parse(to ?? "") - Date.parse(from ?? "")) / 60000), size = Math.abs(minutes);
  if (!Number.isFinite(minutes) || !size) return "";
  const text = size >= 2880 ? count(Math.round(size / 1440), "day") : size >= 60 ? count(Math.round(size / 60), "hour") : count(size, "minute");
  return `${text} ${minutes > 0 ? "before" : "after"}`;
}

// What to call a suspect. A commit that touched several files is told apart by the file.
type Named = Pick<Change, "id" | "target" | "file" | "commit">;
const KIND: Record<string, string> = { api: "the API", service: "the region", access: "the account", rule: "the rule", table: "the table" };
export function nameOf(id: string, changes: Named[] = []): string {
  const colon = id.indexOf(":"), kind = colon < 0 ? "" : id.slice(0, colon), rest = id.slice(colon + 1);
  const change = changes.find((c) => c.id === id);
  if (change?.commit) return `commit ${change.commit.slice(0, 10)}${changes.filter((c) => c.commit === change.commit).length > 1 ? ` in ${change.file ?? change.target}` : ""}`;
  return kind ? `${KIND[kind] ?? kind} ${rest}` : id;
}

// The engine's sentences carry ids and evidence marks. The page names a suspect the same way everywhere and cites with buttons.
export function plain(text: string | null | undefined, ids: string[] = [], changes: Named[] = []): string {
  const bare = String(text ?? "").replace(/^Court: /, "").replace(/\s*\[E\d+(?:, ?E\d+)*\]/g, "");
  return ids.toSorted((a, b) => b.length - a.length).reduce((said, id) => said.replaceAll(id, nameOf(id, changes)).replaceAll(id.replace(":", " "), nameOf(id, changes)), bare);
}

// The engine writes figures and times bare. In a sentence for people they look like everywhere else on the page; names that contain a date stay as they are.
export const readable = (text: string): string => text
  .replace(/(?<![\w./-])(\d{4}-\d\d-\d\d)T(\d\d:\d\d)(?::\d\d)?(?![\w/-])/g, (_, date: string, time: string) => `${time} on ${day(date)}`)
  .replace(/(?<![\w./-])\d{4}-\d\d-\d\d(?![\w/-]|\.\w)/g, (date) => day(date))
  .replace(/(?<![\w.,])\d{4,}\.\d+(?![\w.])/g, (figure) => amount(Number(figure)));

// The first sentence of an answer, for a list, with every other cause it names. How sure it is stands beside it.
export function inShort(headline: string): string {
  const text = plain(headline).replace(/^(Not settled\. |Leading suspect \(not proven\): |No active incident\. )/, ""), also = text.match(/The full repair also needs (.+?)\.?$/)?.[1];
  return sentence(text.split(/\.\s+(?=[A-Z])/)[0]) + (also ? `, together with ${also}` : "");
}

// The class of the failure without its number, or nothing when no playbook knows it.
export const kindOf = (domain: string | null | undefined): string => (!domain || domain.startsWith("unclassified") ? "" : domain.replace(/^\d+ /, ""));
export const metric = (name: string): string => sentence((name.split(":").at(-1) ?? name).replaceAll("_", " "));
