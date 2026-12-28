// What the service sends and accepts. tests/test_web.py compares every field here with the models in service/ and schemas/.

export type Role = "viewer" | "investigator" | "approver" | "admin";
export type Permission = "read" | "check" | "decide" | "manage";
export type Status = "waiting" | "approved" | "rejected" | "sent_back" | "fixed" | "not_fixed";
export type RunState = "queued" | "running" | "quiet" | "incident" | "verified" | "failed";
export type Severity = "CRITICAL" | "HIGH" | "MEDIUM" | "LOW" | "INFO";
export type Band = "HIGH" | "MEDIUM" | "LOW";
export type Verdict = "ROOT_CAUSE" | "LIKELY_CAUSE" | "INSUFFICIENT_EVIDENCE" | "FALSE_ALARM" | "NOT_RUN";
export type SuspectVerdict = "CONFIRMED" | "PLAUSIBLE" | "OPEN" | "UNPLACED" | "NOT_TESTABLE" | "SYMPTOM" | "CLEARED";
export type Outcome = "SUPPORTS" | "CLEARED" | "NOT_TESTABLE" | "SYMPTOM";
export type DecisionKind = "approve" | "reject" | "send_back";
export type CheckResult = "PASS" | "FAIL" | "CANNOT_TELL";

export interface Me {
  name: string;
  role: Role;
  may: Permission[];
  csrf: string;
}

export interface User {
  id: number;
  name: string;
  role: Role;
  active: boolean;
  created_at: string;
}

export interface Run {
  id: number;
  kind: "check" | "verify";
  project: string;
  incident_id: string | null;
  day: string | null;
  state: RunState;
  message: string | null;
  created_at: string;
  finished_at: string | null;
}

export interface Intake {
  id: string;
  largest_file: number;
  most_bytes: number;
  most_files: number;
}

export interface TakenFile {
  path: string;
  bytes: number;
  sha256: string;
  kind: string;
  readable: boolean;
  note: string;
  same_as: string | null;
}

export type FileStatus = "processed" | "partially processed" | "corrupted" | "unsupported" | "irrelevant" | "needs a person";

export interface SortedFile {
  file: string;
  kind: string;
  status: FileStatus;
  note: string;
  bytes: number | null;
}

export interface Place {
  file: string;
  line: number;
}

export type MomentKind = "alert" | "change" | "run" | "failure" | "error" | "reading";

export interface Moment {
  at: string;
  kind: MomentKind;
  part: string;
  what: string;
  where: Place | null;
}

export type PartState = "ok" | "failed" | "skipped" | "abnormal" | "unknown";

export interface Part {
  id: string;
  kind: "report" | "job" | "table" | "service";
  state: PartState;
  why: string | null;
  layer: number;
}

export interface OddReading {
  part: string;
  measure: string;
  text: string;
  usual: number;
  since: string | null;
  points: [number, number][];
}

export interface Breakdown {
  source: "files" | "practice" | "project";
  refused: string | null;
  files: SortedFile[];
  more_files: number;
  understood: Record<string, number>;
  moments: Moment[];
  more_moments: number;
  parts: Part[];
  links: [string, string][];
  links_are: "stated" | "assumed" | "unknown";
  readings: OddReading[];
  readings_seen: number;
  assumed: string[];
  not_used: string[];
  missing: string[];
}

export type AssetKind = "server" | "virtual machine" | "container" | "database" | "other";

export interface Latest {
  measure: string;
  words: string;
  unit: string;
  at: string;
  value: number;
}

export interface Asset {
  id: number;
  name: string;
  kind: AssetKind;
  note: string;
  added_at: string;
  state: "live" | "silent" | "never";
  last_at: string | null;
  latest: Latest[];
  open_signals: number;
  uses: number[];
}

export interface NewKey {
  asset: Asset;
  key: string;
}

export interface Course {
  measure: string;
  words: string;
  unit: string;
  limit: number | null;
  usual: number | null;
  points: [number, number][];
}

export interface Courses {
  since: number;
  until: number;
  courses: Course[];
}

export type SignalMethod = "limit" | "usual range" | "steady growth" | "silence";

export interface ServerSignal {
  id: number;
  asset_id: number;
  asset: string;
  measure: string;
  words: string;
  unit: string;
  method: SignalMethod;
  severity: "HIGH" | "MEDIUM" | "LOW";
  text: string;
  value: number | null;
  usual: number | null;
  together: string[];
  opened_at: string;
  last_at: string;
  closed_at: string | null;
  run_id: number | null;
  incident_id: string | null;
}

export type LinkKind = "same cause" | "came from" | "related";

export interface HandOver {
  owner: string | null;
  by: string;
  at: string;
}

export interface Comment {
  id: number;
  who: string;
  text: string;
  version: number;
  at: string;
}

export interface Alike {
  incident_id: string;
  number: string;
  headline: string;
  day: string;
  status: Status;
}

export interface LinkedIncident extends Alike {
  id: number;
  kind: LinkKind;
  back: boolean;
  by: string;
  at: string;
}

export interface Desk {
  number: string;
  owner: string | null;
  people: string[];
  history: HandOver[];
  comments: Comment[];
  links: LinkedIncident[];
  alike: Alike[];
}

export interface Note {
  id: number;
  incident_id: string;
  number: string;
  headline: string;
  text: string;
  at: string;
  read_at: string | null;
}

export interface Notes {
  unread: number;
  notes: Note[];
}

export type LessOutcome = "same" | "weaker" | "stronger" | "none" | "place" | "other" | "misled";

export interface LessKnown {
  key: string;
  what: string;
  outcome: LessOutcome;
  verdict: string;
  root: string | null;
  band: "HIGH" | "MEDIUM" | "LOW";
  says: string;
}

export interface Without {
  state: "none" | "running" | "done" | "failed";
  version: number;
  planned: number;
  at: string | null;
  engine: string | null;
  repeated: boolean | null;
  engine_changed: boolean | null;
  rows: LessKnown[];
}

export interface VersionGroup {
  name: string;
  n: number;
  right: number;
  settled_right: number;
  settled_wrong: number;
  innocent_blamed: number;
  median_seconds: number;
  slowest_seconds: number;
}

export interface VersionScore {
  key: string;
  name: string;
  ledger: boolean;
  seed: number;
  engine: string;
  groups: VersionGroup[];
}

export interface DetectorScore {
  series: string;
  fault: string | null;
  detector: string;
  n: number;
  false_alarms_per_100_days: number | null;
  seen: number | null;
  median_day: number | null;
}

export interface Seconds {
  middle: number;
  slowest: number;
}

export interface SpeedRow {
  shipments_a_day: number;
  rows_copied: number;
  models: number;
  suspects: number;
  replays: number;
  read_seconds: Seconds;
  investigate_seconds: Seconds;
  right: boolean;
}

export interface MethodScore {
  way: string;
  model: string | null;
  n: number;
  right: number;
  confidently_wrong: number;
  seconds: number;
  tokens: number;
}

export interface HealthyServers {
  detector: string;
  first_days: number;
  later: number;
}

export interface FaultSeen {
  fault: string;
  detector: string;
  n: number;
  seen: number;
  within_minutes: number;
  median_minutes: number | null;
}

export interface LiveScore {
  seed: number;
  servers: number;
  learning_days: number;
  healthy: HealthyServers[];
  faults: FaultSeen[];
}

export interface MoreBenchmarks {
  versions: VersionScore[];
  healthy_days: number;
  detection: DetectorScore[];
  speed: SpeedRow[];
  methods: MethodScore[];
  live: LiveScore | null;
}

export interface Project {
  id: number;
  name: string;
  added_at: string;
  last_run: Run | null;
}

export interface Example {
  name: string;
  title: string;
}

export interface IncidentLine {
  id: string;
  number: string;
  owner: string | null;
  comments: number;
  project: string;
  day: string;
  status: Status;
  version: number;
  headline: string;
  severity: Severity;
  band: Band;
  verdict: Verdict;
  root: string | null;
  opened_at: string;
  updated_at: string;
}

export interface Found {
  title: string;
  kind: "playbook" | "incident";
  link: string;
  excerpt: string;
  score: number;
}

export interface PastDecision {
  version: number;
  decision: DecisionKind;
  reviewer: string;
  reason: string;
  plan_hash: string;
  at: string;
}

export interface PlannedCheck {
  id: string;
  what: string;
  result: CheckResult;
  why: string;
}

export interface PastCheck {
  run_id: number;
  status: "FIXED" | "NOT_FIXED" | "CANNOT_TELL";
  checks: PlannedCheck[];
  at: string;
}

export interface Incident extends IncidentLine {
  live: boolean;
  shown_version: number;
  versions: number[];
  run_id: number;
  package: ApprovalPackage;
  picture: Picture;
  must_open: string[];
  obstacle: string | null;
  decisions: PastDecision[];
  checks_after: PastCheck[];
  similar: Found[];
}

export interface Review {
  ticket: string;
  version: number;
  plan_hash: string;
  must_open: string[];
  expires_at: string;
  obstacle: string | null;
}

export interface Evidence {
  id: string;
  kind: string;
  taint: "untrusted" | "computed";
  detail: unknown;
}

export interface Decided {
  decision: string;
  reviewer: string;
  reason: string;
  plan_hash: string;
  package_id: string;
  at: string;
  note: string;
}

export interface AuditLine {
  id: number;
  at: string;
  actor: string;
  action: string;
  object: string;
  detail: Record<string, unknown>;
}

export interface AuditPage {
  first_broken_line: number | null;
  found: number;
  people: string[];
  actions: string[];
  lines: AuditLine[];
}

export interface AuditAsked {
  words?: string;
  who?: string;
  action?: string;
  since?: string;
  until?: string;
}

export interface Health {
  ok: boolean;
  database_version: number;
  level: number;
  runs_waiting: number;
}

// The approval package: schemas/approval_package.py ----------------------------------------------------------------------------------

export interface ObserveResult {
  is_false_alarm: boolean;
  failure_class: string | null;
  severity: Severity;
  first_affected_component: string;
  rationale: string;
}

export interface ToolFailure {
  source: string;
  tool_name: string;
  reason: string;
  occurred_at: string;
}

export interface DiagnosisResult {
  symptom_summary: string;
  root_cause_summary: string;
  confidence_score: number;
  confidence_band: Band;
  missing_evidence: string[];
  tool_failures: ToolFailure[];
}

export interface RemedyStep {
  cause: string;
  kind: string;
  action: string;
  reverse: string;
  patch: string | null;
  file: string | null;
}

export interface RiskEstimate {
  level: Band;
  score: number;
  reasons: string[];
}

export interface ReplayCheck {
  method: string;
  result: number | null;
  reference: number | null;
  gap_closed_pct: number | null;
  passes: boolean;
  why: string | null;
}

export interface RemediationRecommendation {
  target_file: string | null;
  proposed_change: string;
  only_if: string | null;
  steps: RemedyStep[];
  keeps: string[];
  risk: RiskEstimate | null;
  replay: ReplayCheck | null;
  risks: string[];
  blast_radius: string;
  validation_plan: string[];
  rollback_plan: string;
}

export interface ApprovalPackage {
  package_id: string;
  generated_at: string;
  gate_status: string;
  observe: ObserveResult;
  diagnosis: DiagnosisResult;
  remediation_recommendation: RemediationRecommendation | null;
  redaction_summary: Record<string, number>;
  injection_flags: string[];
  court: CourtPackage | null;
  scope_level: number;
  evidence_digest: string | null;
  plan_hash: string | null;
}

// The Court's answer: schemas/court_package.py ---------------------------------------------------------------------------------------

export interface SuspectRecord {
  verdict: SuspectVerdict;
  tests: Record<string, Outcome>;
  reasons: Record<string, string>;
  summary: string;
  name: string | null;
  why: string | null;
  explained_by: string | null;
  p: number | null;
  evidence: string | null;
}

export interface Undo {
  undo: string;
  what: string;
  suspects: string[];
  total: number | null;
  within_pct: number;
}

export interface Explanation {
  undone: string[];
  total: number | null;
  belief: number;
}

export interface Repair {
  status: string;
  members: string[];
  value: number | null;
  residual: number | null;
  exact: boolean;
  support: Record<string, number>;
  legitimate: Record<string, number>;
  amounts: Record<string, number>;
  undecided: string[];
  worlds_compared: number;
  alone: Undo[];
  explanations: Explanation[];
}

export interface SuspectSet {
  names: string[];
  holds_the_cause: number;
  measured_on: string;
}

export interface NextCheck {
  check: string;
  if_yes: string;
  if_no: string;
  bits: number;
}

export interface Claim {
  status: "VERIFIED" | "UNVERIFIED";
  text: string;
  cited: string[];
  claim_type: string | null;
}

export interface CourtEvidence {
  id: string;
  kind: string;
  taint: "untrusted" | "computed";
}

export interface Closure {
  passed: boolean;
  reasons: string[];
}

export interface Reference {
  kind: string;
  value: number | null;
  within: number | null;
}

export interface Attribution {
  baseline: number | null;
  contributions: Record<string, { amount: number; share_of_gap: number }>;
  explained_pct: number | null;
  estimated_within_pct: number | null;
}

export interface Impact {
  level: string;
  reason: string;
  sla: { due: string; breached: boolean; detail: string } | null;
}

export interface ReplayScope {
  replayed: string[];
  where: string;
  never_replayed: string[];
  if_not_replayable: string;
}

export interface Reading {
  understood: Record<string, number>;
  assumed: string[] | null;
  not_used: string[] | null;
}

export interface Usage {
  model_calls: number;
  tokens: number;
  read_queries: number;
  replays: number;
}

export interface EngineRun {
  version: string;
  code_config_sha256: string;
  model: string;
}

export interface CourtPackage {
  verdict: Verdict;
  root: string | null;
  band: Band;
  confidence: number;
  suspects: Record<string, SuspectRecord>;
  evidence: CourtEvidence[];
  missing_evidence: string[];
  lead: { kind: string; id: string; summary: string; file: string | null; commit: string | null } | null;
  entry_point: string | null;
  why: string | null;
  domain: string | null;
  outcome: string | null;
  calibrated_p: number | null;
  suspect_set: SuspectSet | null;
  closure: Closure | null;
  reference: Reference | null;
  severity: Impact | null;
  causal_chain: string[];
  blast_radius: string[];
  causes: string[];
  first_affected: string | null;
  others_confirmed: string[];
  others_plausible: string[];
  repair: Repair | null;
  attribution: Attribution | null;
  uncertainty_bits: number | null;
  next_checks: NextCheck[];
  verification: Record<string, unknown>[];
  claims: Claim[];
  confidence_caps: { why: string }[];
  injection_flags: string[];
  secrets_masked: number;
  reading: Reading | null;
  replay_scope: ReplayScope | null;
  run: EngineRun | null;
  usage: Usage | null;
}

// Drawing data: service/picture.py ---------------------------------------------------------------------------------------------------

export type NodeState = "ok" | "abnormal" | "failed" | "skipped" | "unknown";

export interface PipelineNode {
  id: string;
  kind: "job" | "table" | "report";
  state: NodeState;
  why: string | null;
  layer: number;
  on_path: boolean;
  root: boolean;
  hit: boolean;
}

export interface Change {
  id: string;
  at: string;
  kind: string;
  target: string;
  summary: string;
  file: string | null;
  commit: string | null;
  verdict: SuspectVerdict | null;
  diff: string[];
  cut: boolean;
}

export interface JobRun {
  job: string;
  status: string;
  start: string | null;
  end: string | null;
  error: string;
}

export interface DayTotal {
  day: string;
  report: number | null;
  ledger: number | null;
}

export interface TableDay {
  day: string;
  rows: number | null;
  mean: number | null;
  dup_share: number | null;
}

export interface Alert {
  fired_at: string | null;
  kind: string | null;
  metric: string | null;
  observed: number | null;
  expected: number | null;
}

export interface Finding {
  kind: string;
  where: string;
  why: string;
}

export interface Source {
  head?: string;
  days_copied?: number;
  rows_copied?: Record<string, number>;
  text_columns_left_out?: Record<string, string[]>;
  not_available?: string[];
}

export interface Signal {
  day: string;
  report: string;
  alert: Alert;
  totals: DayTotal[];
}

export interface Picture extends Signal {
  nodes: PipelineNode[];
  edges: [string, string][];
  tables: Record<string, TableDay[]>;
  runs: JobRun[];
  changes: Change[];
  findings: Finding[];
  source: Source;
}

// The trace of an investigation: schemas/reasoning_trace.py ----------------------------------------------------------------------------

export interface TraceStep {
  step_index: number;
  phase: "observe" | "route" | "investigate" | "diagnose" | "gate";
  action: string;
  tool_name: string | null;
  evidence_ids: string[];
  notes: string;
  timestamp: string;
  prev_hash: string | null;
  step_hash: string | null;
}

export interface UsageMetrics {
  model_id: string;
  wall_clock_seconds: number;
  total_tool_calls: number;
  blocked_tool_calls: number;
  llm_calls_answered: number;
}

export interface ReasoningTrace {
  trace_id: string;
  steps: TraceStep[];
  usage: UsageMetrics;
}

// One step of a run, as it is streamed -------------------------------------------------------------------------------------------------

export interface RunEvent {
  id: number;
  at: string;
  stage: string;
  detail: Record<string, unknown>;
}

// What was measured: docs/results/summary.json ---------------------------------------------------------------------------------------

export interface Score {
  n: number;
  right: number;
  right_95: [number, number];
  settled_right: number;
  settled_wrong: number;
  innocent_blamed: number;
  fault_cleared: number;
  both_named: number;
  both_n: number;
}

export interface BandScore {
  band: Band;
  n: number;
  right: number;
  n_without_ledger: number;
  right_without_ledger: number;
}

export interface GroupScore {
  name: string;
  n: number;
  right: number;
  settled_right: number;
  settled_wrong: number;
  right_without_ledger: number;
}

export interface WithoutTest {
  test: string | null;
  n: number;
  right: number;
  settled_wrong: number;
}

export interface PartScore {
  name: string;
  n: number;
  right: number;
}

export interface Ranked {
  name: string;
  n: number;
  secant: number;
  secant_three: number;
  baro: number;
  baro_three: number;
}

export interface BlindTest extends Ranked {
  right_95: [number, number];
}

export interface PublicFailures {
  source: string;
  systems: Ranked[];
  faults: Ranked[];
  blind: BlindTest[];
}

export interface Benchmarks {
  seed: number;
  engine: string;
  with_ledger: Score;
  without_ledger: Score;
  bands: BandScore[];
  groups: GroupScore[];
  switched_off_seed: number;
  switched_off: WithoutTest[];
  cloud: PartScore[];
  formats: PartScore[];
  public: PublicFailures;
  tests_at: string;
  tests_passed: number;
  tests_failed: number;
}
