// Every request the console makes to the service. tests/test_web.py compares this list with the API itself.
import type { Asset, AssetKind, AuditAsked, AuditPage, Benchmarks, Breakdown, Courses, Decided, DecisionKind, Desk, Evidence, Example, Found, Health, Incident, IncidentLine, Intake, LinkKind, Me, MoreBenchmarks, NewKey, Notes, Project, ReasoningTrace, Review, Role, Run, RunEvent, RunState, ServerSignal, Status, TakenFile, User, Without } from "../types/api.ts";

let csrf = "";
let onSignedOut: () => void = () => {};
export const whenSignedOut = (fn: () => void): void => { onSignedOut = fn; };

export class Problem extends Error {
  readonly status: number;
  readonly reference: string | undefined;
  constructor(status: number, message: string, reference?: string) {
    super(message);
    this.name = "Problem";
    this.status = status;
    this.reference = reference;
  }
}

type Query = Record<string, string | number | null | undefined>;
// `raw` goes out as it is, a file for example; `body` goes out as JSON.
interface Options { query?: Query; body?: unknown; raw?: Blob | string; headers?: Record<string, string> }

export async function request<T>(method: string, path: string, { query, body, raw, headers }: Options = {}): Promise<T> {
  const given = Object.entries(query ?? {}).filter(([, v]) => v !== undefined && v !== null && v !== "").map(([k, v]) => [k, String(v)]);
  let answer: Response;
  try {
    answer = await fetch(path + (given.length ? `?${new URLSearchParams(given)}` : ""), {
      method,
      credentials: "same-origin",
      body: raw ?? (body === undefined ? undefined : JSON.stringify(body)),
      headers: { ...(raw !== undefined ? { "content-type": "application/octet-stream" } : body !== undefined && { "content-type": "application/json" }), ...(method !== "GET" && { "x-csrf-token": csrf }), ...headers },
    });
  } catch {
    throw new Problem(0, "Secant can't be reached. Check that the service is running, then try again.");
  }
  if (answer.status === 204) return null as T;
  const said = (await answer.json().catch(() => ({}))) as { error?: string; reference?: string };
  if (answer.ok) return said as T;
  if (answer.status === 401 && path !== "/api/session") onSignedOut();
  throw new Problem(answer.status, said.error ?? `the service answered ${answer.status}`, said.reference);
}

export const get = <T>(path: string, query?: Query, headers?: Record<string, string>): Promise<T> => request<T>("GET", path, { query, headers });
export const send = <T>(method: string, path: string, body?: unknown): Promise<T> => request<T>(method, path, { body });
export const known = (me: Me): Me => { csrf = me.csrf; return me; };
const safe = encodeURIComponent;

export interface DecisionBody { ticket: string; decision: DecisionKind; reason: string; plan_hash: string }
export interface NewUser { name: string; role: Role; password: string }

export const api = {
  me: () => get<Me>("/api/session").then(known),
  signIn: (name: string, password: string) => send<Me>("POST", "/api/session", { name, password }).then(known),
  signOut: () => send<null>("DELETE", "/api/session"),
  changePassword: (old: string, fresh: string) => send<null>("POST", "/api/session/password", { old, new: fresh }),
  users: () => get<User[]>("/api/users"),
  addUser: (user: NewUser) => send<User>("POST", "/api/users", user),
  changeUser: (id: number, change: { role?: Role; active?: boolean }) => send<User>("PATCH", `/api/users/${id}`, change),
  projects: () => get<Project[]>("/api/projects"),
  addProject: (file: string) => send<Project>("POST", "/api/projects", { file }),
  check: (id: number, day?: string | null) => send<Run>("POST", `/api/projects/${id}/check`, { day: day || null }),
  runs: (state?: RunState, limit = 100) => get<Run[]>("/api/runs", { state, limit }),
  run: (id: number) => get<Run>(`/api/runs/${id}`),
  incidents: (status?: Status) => get<IncidentLine[]>("/api/incidents", { status, limit: 200 }),
  incident: (id: string, version?: number | null) => get<Incident>(`/api/incidents/${safe(id)}`, { version }),
  evidence: (id: string, piece: string, version?: number | null, ticket?: string | null) =>
    get<Evidence>(`/api/incidents/${safe(id)}/evidence/${safe(piece)}`, { version }, ticket ? { "x-review-ticket": ticket } : undefined),
  trace: (id: string, version?: number | null) => get<ReasoningTrace>(`/api/incidents/${safe(id)}/trace`, { version }),
  startReview: (id: string) => send<Review>("POST", `/api/incidents/${safe(id)}/review`, {}),
  decide: (id: string, decision: DecisionBody) => send<Decided>("POST", `/api/incidents/${safe(id)}/decision`, decision),
  verify: (id: string) => send<Run>("POST", `/api/incidents/${safe(id)}/verify`, {}),
  search: (q: string) => get<Found[]>("/api/knowledge", { q }),
  examples: () => get<Example[]>("/api/examples"),
  runExample: (name: string) => send<Run>("POST", `/api/examples/${safe(name)}`, {}),
  upload: (files: { path: string; content: string }[]) => send<Run>("POST", "/api/uploads", { files }),
  openIntake: () => send<Intake>("POST", "/api/intake", {}),
  handIn: (intake: string, path: string, file: Blob | string) => request<TakenFile>("PUT", `/api/intake/${safe(intake)}/files`, { query: { path }, raw: file }),
  takeBack: (intake: string, path: string) => request<null>("DELETE", `/api/intake/${safe(intake)}/files`, { query: { path } }),
  startIntake: (intake: string, description: string) => send<Run>("POST", `/api/intake/${safe(intake)}/start`, { description }),
  breakdown: (run: number) => get<Breakdown>(`/api/runs/${run}/breakdown`),
  assets: () => get<Asset[]>("/api/assets"),
  addAsset: (asset: { name: string; kind: AssetKind; note: string }) => send<NewKey>("POST", "/api/assets", asset),
  renewKey: (asset: number) => send<NewKey>("POST", `/api/assets/${asset}/key`, {}),
  linkAsset: (asset: number, uses: number[]) => send<Asset>("PUT", `/api/assets/${asset}/uses`, { uses }),
  retireAsset: (asset: number) => send<null>("DELETE", `/api/assets/${asset}`),
  courses: (asset: number, hours: number) => get<Courses>(`/api/assets/${asset}/readings`, { hours }),
  serverSignals: (limit = 60) => get<ServerSignal[]>("/api/signals", { limit }),
  investigateSignal: (id: number) => send<Run>("POST", `/api/signals/${id}/investigate`, {}),
  desk: (id: string) => get<Desk>(`/api/incidents/${safe(id)}/desk`),
  giveTo: (id: string, owner: string | null) => send<Desk>("PUT", `/api/incidents/${safe(id)}/owner`, { owner }),
  comment: (id: string, text: string) => send<Desk>("POST", `/api/incidents/${safe(id)}/comments`, { text }),
  linkIncident: (id: string, other: string, kind: LinkKind) => send<Desk>("POST", `/api/incidents/${safe(id)}/links`, { other, kind }),
  unlinkIncident: (id: string, link: number) => send<Desk>("DELETE", `/api/incidents/${safe(id)}/links/${link}`),
  notes: () => get<Notes>("/api/notifications"),
  notesSeen: (upto: number) => send<Notes>("POST", "/api/notifications/read", { upto }),
  without: (id: string, version: number) => get<Without>(`/api/incidents/${safe(id)}/without`, { version }),
  askWithout: (id: string, version: number) => send<Without>("POST", `/api/incidents/${safe(id)}/without?version=${version}`, {}),
  moreBenchmarks: () => get<MoreBenchmarks>("/api/benchmarks/more"),
  benchmarks: () => get<Benchmarks>("/api/benchmarks"),
  audit: (asked: AuditAsked, before?: number) => get<AuditPage>("/api/audit", { ...asked, before, limit: 100 }),
  health: () => get<Health>("/api/health"),
};

export const reportFile = (id: string, version: number, form: "html" | "json"): string => `/api/incidents/${safe(id)}/report.${form}?version=${version}`;

// Follows a run step by step over server-sent events. Returns a function that stops following.
export function follow(id: number, onStep: (step: RunEvent) => void, onEnd: (run: Run) => void, onLost: () => void): () => void {
  const source = new EventSource(`/api/runs/${id}/events`);
  source.onmessage = (e: MessageEvent<string>) => onStep(JSON.parse(e.data) as RunEvent);
  source.addEventListener("end", (e) => {
    source.close();
    onEnd(JSON.parse((e as MessageEvent<string>).data) as Run);
  });
  source.onerror = () => { if (source.readyState === EventSource.CLOSED) onLost(); };
  return () => source.close();
}
