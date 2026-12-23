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

export interface Order {
  id: string;
  customer_name: string;
  customer_tier: "vip" | "standard" | string;
  item: string;
  amount_vnd: number;
  days_since_purchase: number;
  payment_status: string;
  delivery_status: string;
  resolution_status: string;
  refund_amount_vnd: number;
  voucher_code: string;
}

export interface Ticket {
  id: string;
  title: string;
  order_id?: string | null;
  category: string;
  severity: string;
  description: string;
  revision: number;
  team_id: string;
  priority: string;
  note: string;
  security_flags?: string[];
}

export interface CreateTicketInput {
  title: string;
  description: string;
  order_id?: string | null;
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

export interface SlaTarget {
  severity: string;
  response_hours: number;
  resolution_hours: number;
  escalation: string;
  citation_id?: string;
}

export interface Proposal {
  ticket_id: string;
  ticket_revision: number;
  team_id: string;
  priority: string;
  action_type:
    | "approve_refund"
    | "issue_voucher"
    | "escalate_incident"
    | "reply_only";
  action_label?: string;
  order_id?: string | null;
  refund_amount_vnd: number;
  voucher_code?: string;
  rationale: string;
  customer_reply: string;
  draft_note: string;
  citation_ids: string[];
  sources: Source[];
  ticket_snapshot: Ticket;
  order_snapshot?: Order | null;
  team_snapshot: Team;
  sla_target?: SlaTarget | null;
  related_tickets?: string[];
  security_flags?: string[];
  scope: string;
  goal: string;
}

export interface Receipt {
  run_id: string;
  proposal_hash: string;
  ticket_id: string;
  order_id?: string | null;
  action_type?: string;
  action_label?: string;
  refund_amount_vnd?: number;
  voucher_code?: string;
  before: Ticket;
  after: Ticket;
  order_after?: Order | null;
  original_draft_note?: string;
  final_note?: string;
  original_customer_reply?: string;
  final_customer_reply?: string;
  edited_by_human?: boolean;
  sla_target?: SlaTarget | null;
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
  mode: "cloudflare" | "demo";
  provider: { provider?: string; label: string; model: string };
  engine: string;
  status: Status;
  proposal: Partial<Proposal>;
  proposal_hash: string;
  decision: {
    decision?: string;
    edited_note?: string | null;
    edited_reply?: string | null;
  };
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
  orders?: Order[];
  teams: Team[];
  handbook: Source[];
  runs: Run[];
  engine: string;
}

export interface Provider {
  provider: string;
  model: string;
  available: boolean;
  engine: string;
  tools_count: number;
  message: string;
}

export interface StartInput {
  request_id: string;
  ticket_id: string;
  goal: string;
  mode: "cloudflare" | "demo";
}

export interface DecisionInput {
  request_id: string;
  proposal_hash: string;
  decision: "approve" | "reject";
  edited_note?: string;
  edited_reply?: string;
}

export type Pending =
  | { kind: "start"; body: StartInput }
  | { kind: "decision"; id: string; body: DecisionInput };
