export type Status =
  | "queued"
  | "running"
  | "awaiting_review"
  | "completed"
  | "rejected"
  | "stopped"
  | "limited"
  | "blocked"
  | "failed"
  | "interrupted";
export interface Ticket {
  id: string;
  title: string;
  category: string;
  severity: string;
  description: string;
  revision: number;
  team_id: string;
  priority: string;
  note: string;
}
export interface Team {
  id: string;
  name: string;
  capacity: number;
  assigned: number;
  available: number;
}
export interface Source {
  id: string;
  title: string;
  version: number;
  text: string;
}
export interface Proposal {
  ticket_id: string;
  ticket_revision: number;
  team_id: string;
  priority: string;
  rationale: string;
  draft_note: string;
  citation_ids: string[];
  sources: Source[];
  ticket_snapshot: Ticket;
  team_snapshot: Team;
  scope: string;
  goal: string;
}
export interface Receipt {
  run_id: string;
  proposal_hash: string;
  ticket_id: string;
  before: Ticket;
  after: Ticket;
  applied_at: string;
  scope: string;
}
export interface TraceEvent {
  id: number;
  key: string;
  kind: string;
  payload: Record<string, unknown>;
  created_at: string;
}
export interface Run {
  id: string;
  ticket_id: string;
  goal: string;
  mode: "demo" | "ollama";
  provider: { label: string; model: string; base_url?: string };
  engine: string;
  status: Status;
  proposal: Partial<Proposal>;
  proposal_hash: string;
  decision: { decision?: string };
  result: { message?: string; steps?: number; next?: string[] };
  error: string;
  created_at: string;
  updated_at: string;
}
export interface RunDetail extends Run {
  events: TraceEvent[];
  receipt: Receipt | null;
}
export interface Workspace {
  tickets: Ticket[];
  teams: Team[];
  handbook: Source[];
  runs: Run[];
  engine: string;
}
export interface Provider {
  model: string;
  available: boolean;
  message: string;
  base_url: string;
}
export interface StartInput {
  request_id: string;
  ticket_id: string;
  goal: string;
  mode: "demo" | "ollama";
}
export interface DecisionInput {
  request_id: string;
  proposal_hash: string;
  decision: "approve" | "reject";
}
export type Pending =
  | { kind: "start"; body: StartInput }
  | { kind: "decision"; id: string; body: DecisionInput };
