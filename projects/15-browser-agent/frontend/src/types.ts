export type BrowserChoice = "chrome" | "coccoc" | "auto";
export type ProviderChoice = "auto" | "cloudflare" | "gemini" | "groq" | "ollama" | "heuristic";
export type RunStatus =
  | "queued"
  | "running"
  | "awaiting_approval"
  | "blocked_captcha"
  | "completed"
  | "cancelled"
  | "failed";

export interface HealthResponse {
  status: string;
  service: string;
  api_port: number;
  sandbox_base_url: string;
  browsers: Record<string, string>;
  providers: string[];
  vision_models?: Record<string, string>;
  vision_ready?: boolean;
  default_browser: BrowserChoice;
}

export interface StarterTask {
  id: string;
  title: string;
  badge: string;
  start_url: string;
  goal: string;
  max_steps: number;
  require_hitl: boolean;
}

export interface AgentAction {
  action: "navigate" | "click" | "type" | "select" | "scroll" | "extract" | "done";
  element_id: number | null;
  url: string;
  text: string;
  option: string;
  direction: "down" | "up";
  reason: string;
  extracted_items: Record<string, unknown>[];
  final_answer: string;
}

export interface PendingApproval {
  step_index: number;
  kind?: "sensitive_action" | "captcha_handoff";
  action: AgentAction;
  element_summary: string;
  risk_reason: string;
  screenshot_url: string;
  element_bbox: Record<string, number>;
}

export interface StepRecord {
  step_index: number;
  timestamp: string;
  url: string;
  page_title: string;
  elements_count: number;
  screenshot_url: string;
  thought: string;
  action: AgentAction;
  status: "ok" | "awaiting_approval" | "approved" | "rejected" | "blocked" | "error";
  result_note: string;
  duration_ms: number;
  provider_used: string;
  used_vision?: boolean;
}

export interface PilotEvent {
  seq: number;
  timestamp: string;
  event_type: string;
  title: string;
  detail: string;
  step_index: number;
  payload: Record<string, unknown>;
}

export interface RunMetrics {
  total_duration_ms: number;
  steps_executed: number;
  hitl_pauses: number;
  hitl_approved: number;
  hitl_rejected: number;
  llm_calls: number;
  vision_calls?: number;
  provider_used: string;
  browser_used: string;
}

export interface RunSummary {
  run_id: string;
  goal: string;
  start_url: string;
  browser: string;
  status: RunStatus;
  steps_executed: number;
  hitl_pauses: number;
  created_at: string;
  updated_at: string;
}

export interface RunRecord {
  run_id: string;
  goal: string;
  start_url: string;
  browser: BrowserChoice;
  headed: boolean;
  keep_open?: boolean;
  use_persistent_profile?: boolean;
  browser_open?: boolean;
  max_steps: number;
  require_hitl: boolean;
  use_ai: boolean;
  use_vision?: boolean;
  provider: ProviderChoice;
  status: RunStatus;
  error: string | null;
  created_at: string;
  updated_at: string;
  current_url: string;
  current_title: string;
  latest_screenshot_url: string;
  pending_approval: PendingApproval | null;
  steps: StepRecord[];
  events: PilotEvent[];
  extracted_items: Record<string, unknown>[];
  final_answer: string;
  metrics: RunMetrics;
}

export interface EvalCase {
  id: string;
  title: string;
  passed: boolean;
  detail: string;
}

export interface EvalResult {
  passed: number;
  total: number;
  all_passed: boolean;
  browsers_detected: Record<string, string>;
  cases: EvalCase[];
}
