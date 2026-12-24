// The words for what the service sends as codes, numbers and times.
export const VERDICT = {
  ROOT_CAUSE: "Cause proven", LIKELY_CAUSE: "Most likely cause, not proven", INSUFFICIENT_EVIDENCE: "Not enough evidence to name a cause",
  FALSE_ALARM: "False alarm", NOT_RUN: "Nothing could be tested",
};
export const named = (verdict) => ["ROOT_CAUSE", "LIKELY_CAUSE"].includes(verdict);
// How sure the answer may sound. Below medium confidence a named cause is a lead, whatever a single test said about it.
export const finding = (verdict, band) => (named(verdict) && band === "LOW" ? "Not settled, a lead only" : verdict === "FALSE_ALARM" && band === "LOW" ? "No fault found, not proven" : verdict === "ROOT_CAUSE" && band !== "HIGH" ? "Cause found" : VERDICT[verdict]);
export const STATUS = {
  waiting: "Waiting for a decision", approved: "Approved", rejected: "Rejected", sent_back: "Sent back", fixed: "Fixed and checked", not_fixed: "Not fixed yet",
};
export const BAND = { HIGH: "high confidence", MEDIUM: "medium confidence", LOW: "low confidence" };
export const RUN = { queued: "Waiting to start", running: "Running", quiet: "Nothing unusual", incident: "Incident found", verified: "Checked", failed: "Did not finish" };
export const SUSPECT = {
  CONFIRMED: "Cause", PLAUSIBLE: "Possible", OPEN: "Open", UNPLACED: "Not on the map", NOT_TESTABLE: "Could not be settled", SYMPTOM: "Downstream", CLEARED: "Ruled out",
};
export const RANK = Object.keys(SUSPECT);
// What the table of suspects says about one of them. The answer as a whole decides what its first name may be called.
export function standing(id, verdict, { root = null, causes = [], answer = null, band = null } = {}) {
  if (id === root) return band === "LOW" ? "Best lead" : answer === "LIKELY_CAUSE" ? "Most likely" : "Cause";
  if (verdict === "CONFIRMED") return answer === null ? "Speaks against it" : band === "LOW" ? "Possible" : "Cause";
  return causes.includes(id) ? "Needed as well" : SUSPECT[verdict] ?? "Being tested";
}
export const OUTCOME = { SUPPORTS: "speaks against it", CLEARED: "rules it out", NOT_TESTABLE: "could not tell", SYMPTOM: "downstream of the fault" };
export const RECORD = {
  change: "A change", run: "A run", metric: "A measurement", replay: "A replay on the copy", lineage: "What a job wrote", order: "The order of two runs", census: "Who shares it",
  contract: "The metric's definition", telemetry: "Readings",
};
export const SEVERITY = { CRITICAL: "Critical", HIGH: "High severity", MEDIUM: "Medium severity", LOW: "Low severity", INFO: "No impact" };
export const DECISION = { approve: "Approved", reject: "Rejected", send_back: "Sent back" };

// Short name for the column, and the question the test asks.
export const TESTS = {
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
const short = new Intl.NumberFormat("en-GB", { notation: "compact", maximumFractionDigits: 1 });
export const amount = (n) => (n === null || n === undefined ? "none" : Number.isInteger(n) ? digits.format(n) : money.format(n));
export const brief = (n) => (Math.abs(n) < 10000 ? digits.format(n) : short.format(n));
export const signed = (n) => `${n > 0 ? "+" : n < 0 ? "−" : ""}${amount(Math.abs(n))}`;
export const percent = (share) => `${digits.format(Math.round(share * 1000) / 10)}%`;
// What was measured on a few hundred cases never honestly reads 0 or 100.
export const chance = (p) => (p >= 0.995 ? "over 99%" : p < 0.005 ? "under 1%" : `${Math.round(p * 100)}%`);
export const count = (n, one, many = `${one}s`) => `${digits.format(n)} ${n === 1 ? one : many}`;
export const some = (items, most = 12) => list(items.length <= most ? items : [...items.slice(0, most), `${digits.format(items.length - most)} more`]);
export const list = (items) => (items.length < 2 ? items.join("") : `${items.slice(0, -1).join(", ")} and ${items.at(-1)}`);
// Starts a sentence with a capital letter, but never touches a name such as raw_orders.
export const sentence = (text) => (/^[a-z]+(?![\w:./-])/.test(text ?? "") ? text[0].toUpperCase() + text.slice(1) : text ?? "");

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const parts = (iso) => iso.match(/^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d:\d\d))?/) ?? [];
// Times of the platform are shown as the platform wrote them, in its own time zone.
export function day(iso, long = true) {
  const [, year, month, date] = parts(iso ?? "");
  return year ? (long ? `${+date} ${MONTHS[month - 1]} ${year}` : `${+date} ${MONTHS[month - 1].slice(0, 3)}`) : iso ?? "";
}
export const clock = (iso) => parts(iso ?? "")[4] ?? "";
export const moment = (iso) => `${day(iso, false)}, ${clock(iso)}`;
// Times of the service itself are in UTC, and are shown in the reader's time zone.
export const here = (iso) => new Date(/[Z+]/.test(iso.slice(10)) ? iso : `${iso}Z`).toLocaleString("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
export function apart(from, to) {
  const minutes = Math.round((Date.parse(to) - Date.parse(from)) / 60000), size = Math.abs(minutes);
  if (!Number.isFinite(minutes) || !size) return "";
  const text = size >= 2880 ? count(Math.round(size / 1440), "day") : size >= 60 ? count(Math.round(size / 60), "hour") : count(size, "minute");
  return `${text} ${minutes > 0 ? "before" : "after"}`;
}

// What to call a suspect. A commit that touched several files is told apart by the file.
const KIND = { api: "the API", service: "the region", access: "the account", rule: "the rule", table: "the table" };
export function nameOf(id, changes = []) {
  const [kind, rest] = [id.slice(0, id.indexOf(":")), id.slice(id.indexOf(":") + 1)];
  const change = changes.find((c) => c.id === id);
  if (change?.commit) return `commit ${change.commit.slice(0, 10)}${changes.filter((c) => c.commit === change.commit).length > 1 ? ` in ${change.file ?? change.target}` : ""}`;
  return kind ? `${KIND[kind] ?? kind} ${rest}` : id;
}
// The engine's sentences carry ids and evidence marks. The page names a suspect the same way everywhere and cites with buttons.
export function plain(text, ids = [], changes = []) {
  const bare = String(text ?? "").replace(/^Court: /, "").replace(/\s*\[E\d+(?:, ?E\d+)*\]/g, "");
  return ids.toSorted((a, b) => b.length - a.length).reduce((said, id) => said.replaceAll(id, nameOf(id, changes)).replaceAll(id.replace(":", " "), nameOf(id, changes)), bare);
}
// The first sentence of an answer, for a list, with every other cause it names. How sure it is stands beside it.
export function inShort(headline) {
  const text = plain(headline).replace(/^(Not settled\. |Leading suspect \(not proven\): |No active incident\. )/, ""), also = text.match(/The full repair also needs (.+?)\.?$/)?.[1];
  return sentence(text.split(/\.\s+(?=[A-Z])/)[0]) + (also ? `, together with ${also}` : "");
}
// The class of the failure without its number, or nothing when no playbook knows it.
export const kindOf = (domain) => (!domain || domain.startsWith("unclassified") ? "" : domain.replace(/^\d+ /, ""));
export const metric = (name) => sentence(name.split(":").at(-1).replaceAll("_", " "));
