import type { Claim, Evidence, Incident, SuspectRecord } from "../types/api.ts";
import { causesOf, courtOf } from "./incident.ts";
import { RECORD, amount, inShort, nameOf, sentence } from "./words.ts";

export type Standing = "cited" | "cause" | "kept";
export interface EvidenceRow {
  id: string;
  kind: string;
  word: string;
  from: "platform" | "secant";
  at: string | null;
  ours: boolean;
  suspect: string | null;
  gist: string;
  claims: Claim[];
  required: boolean;
  standing: Standing;
  piece: Evidence | null;
}

export const TOOLS: Record<string, string> = {
  get_metrics: "Measurements", get_lineage: "Pipeline map", get_logs: "Logs", get_metadata: "Table layout", fetch_git_diffs: "Commits", read_source_data: "Source rows", read_config: "Settings", search_incidents: "Past incidents",
};
type Detail = Record<string, unknown>;
const text = (v: unknown): string => (typeof v === "string" ? v : typeof v === "number" ? amount(v) : "");
const detailOf = (piece: Evidence | null | undefined): Detail => (piece && typeof piece.detail === "object" && piece.detail !== null ? (piece.detail as Detail) : {});

// One line that says what a record holds.
export function gistOf(piece: Evidence, incident: Incident): string {
  const d = detailOf(piece), { changes } = incident.picture;
  switch (piece.kind) {
    case "change": return `${text(d.summary)}, on ${text(d.target)}`;
    case "run": return `${text(d.job)} ended ${text(d.status).toLowerCase()}${d.error ? `: ${text(d.error)}` : ""}`;
    case "lineage": return `${text(d.job)} wrote ${text(d.writes)}${d.unlike_other_days ? `: ${text(d.unlike_other_days)}` : ""}`;
    case "replay": return `${inShort(text(d.taken_out).replace(/change (?=[\w-])/, "change:").replace(/change:([\w-]+)/, (id) => nameOf(id, changes)))}: from ${d.before === null ? "no report" : text(d.before)} to ${d.after === null ? "no report" : text(d.after)}`;
    case "census": return `${text(d.stopped)} of ${text(d.used_by)} jobs that use ${text(d.called)} stopped`;
    default: {
      const payload = (d.payload ?? d) as Detail, about = text(payload.table ?? payload.component ?? payload.target_node ?? payload.path ?? payload.query);
      return `${TOOLS[piece.kind] ?? sentence(piece.kind.replaceAll("_", " "))}${about ? ` of ${about}` : ""}`;
    }
  }
}

const timeOf = (piece: Evidence | null): { at: string | null; ours: boolean } => {
  const d = detailOf(piece);
  if (typeof d.collected_at === "string") return { at: d.collected_at, ours: true };
  return { at: [d.at, d.start, d.fired_at].find((v): v is string => typeof v === "string") ?? null, ours: false };
};

// Every record of an incident, tied to the suspect it is about and to the claims that rest on it.
export function evidenceRows(incident: Incident, pieces: Map<string, Evidence>, tools: { id: string; kind: string }[]): EvidenceRow[] {
  const court = courtOf(incident), causes = new Set(causesOf(incident)), owner = new Map<string, string>(), must = new Set(incident.must_open);
  for (const [id, s] of Object.entries(court.suspects ?? {}) as [string, SuspectRecord][]) if (s.evidence) owner.set(s.evidence, owner.get(s.evidence) ?? id);
  return [...(court.evidence ?? []).map((e) => ({ id: e.id, kind: e.kind, taint: e.taint })), ...tools.map((t) => ({ ...t, taint: null }))].map(({ id, kind, taint }) => {
    const piece = pieces.get(id) ?? null, d = detailOf(piece), claims = (court.claims ?? []).filter((c) => c.cited.includes(id)), shared = typeof d.shared === "string" ? d.shared : null, suspect = owner.get(id) ?? shared;
    const standing: Standing = claims.some((c) => c.status === "VERIFIED") ? "cited" : suspect && causes.has(suspect) ? "cause" : "kept";
    return { id, kind, word: RECORD[kind] ?? TOOLS[kind] ?? sentence(kind.replaceAll("_", " ")), from: (piece?.taint ?? taint) === "computed" ? "secant" : "platform", ...timeOf(piece), suspect, gist: piece ? gistOf(piece, incident) : "", claims, required: must.has(id), standing, piece };
  });
}

const WEIGHT: Record<Standing, number> = { cited: 2, cause: 1, kept: 0 };
export const SORTS: Record<string, [string, (a: EvidenceRow, b: EvidenceRow) => number]> = {
  weight: ["By weight", (a, b) => WEIGHT[b.standing] + Number(b.required) - WEIGHT[a.standing] - Number(a.required)],
  time: ["Oldest first", (a, b) => (a.at ?? "9").localeCompare(b.at ?? "9")],
  id: ["By number", (a, b) => a.id.localeCompare(b.id, "en", { numeric: true })],
  suspect: ["By suspect", (a, b) => (a.suspect ?? "~").localeCompare(b.suspect ?? "~")],
};
