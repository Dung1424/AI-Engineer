export type ComplexityLevel = "simple" | "moderate" | "complex";
export type TaskStatus =
  | "todo"
  | "in_progress"
  | "review"
  | "revision"
  | "done"
  | "cancelled"
  | "failed";
export type TaskStage =
  | "planning"
  | "subagent"
  | "followup"
  | "synthesis"
  | "citation"
  | "revision";
export type RunStatus =
  | "queued"
  | "planning"
  | "awaiting_approval"
  | "running"
  | "completed"
  | "cancelled"
  | "failed";

export interface HealthInfo {
  status: string;
  service: string;
  architecture: string;
  cloudflare_ai_ready: boolean;
  lead_model: string;
  worker_model: string;
  max_subagents: number;
}

export interface StarterPrompt {
  id: string;
  category: string;
  title: string;
  query: string;
}

export interface SubagentSpec {
  subagent_id: string;
  name: string;
  focus: string;
  queries: string[];
  expected_output: string;
  is_followup?: boolean;
}

export interface ResearchPlan {
  complexity: ComplexityLevel;
  effort_rationale: string;
  research_goal: string;
  subagents: SubagentSpec[];
}

export interface SourceItem {
  source_id: string;
  title: string;
  url: string;
  domain: string;
  snippet: string;
  full_excerpt?: string;
  fetched_full_page?: boolean;
  origin: "web" | "internal_doc";
  reliability: "high" | "medium" | "low";
  retrieved_at: string;
  found_by_subagent?: string;
}

export interface SubagentBrief {
  subagent_id: string;
  name: string;
  focus: string;
  compressed_summary: string;
  key_findings: string[];
  evidence_quotes: string[];
  gaps_found: string[];
  source_ids: string[];
  raw_chars_read: number;
  compressed_chars: number;
  compression_ratio_pct: number;
  model_used: string;
  duration_ms: number;
  is_followup?: boolean;
}

export interface ReportSection {
  heading: string;
  content: string;
  key_points: string[];
  source_ids: string[];
}

export interface SourceConflict {
  topic: string;
  view_a: string;
  source_a: string;
  view_b: string;
  source_b: string;
  note: string;
}

export interface DeepResearchReport {
  version: number;
  title: string;
  executive_answer: string;
  sections: ReportSection[];
  key_takeaways: string[];
  conflicts: SourceConflict[];
  limitations: string[];
}

export interface CitationIssue {
  issue_type: string;
  severity: "high" | "medium" | "low";
  detail: string;
  fix_instruction: string;
}

export interface CitationVerdict {
  version: number;
  decision: "APPROVE" | "REVISE";
  grounding_score: number;
  valid_citations: string[];
  invalid_citations: string[];
  unsupported_claims: string[];
  claim_overlap_pct: number;
  issues: CitationIssue[];
  summary: string;
}

export interface TaskCard {
  task_id: string;
  title: string;
  description: string;
  owner_agent: string;
  agent_label: string;
  stage: TaskStage;
  status: TaskStatus;
  depends_on: string[];
  model_tier: "lead" | "worker" | "code";
  tool_calls: number;
  duration_ms: number;
  active_action: string;
  artifact_summary: string;
  artifact_data: Record<string, unknown>;
  started_at: string | null;
  finished_at: string | null;
}

export interface AgentEvent {
  seq: number;
  timestamp: string;
  event_type: string;
  agent_id: string;
  task_id: string;
  title: string;
  detail: string;
  payload: Record<string, unknown>;
}

export interface RunMetrics {
  total_duration_ms: number;
  parallel_saved_ms: number;
  total_tool_calls: number;
  subagents_spawned: number;
  followup_spawned: number;
  revisions_triggered: number;
  llm_calls_lead: number;
  llm_calls_worker: number;
  llm_used: boolean;
  crewai_executed: boolean;
  lead_model_name: string;
  worker_model_name: string;
  web_sources_count: number;
  deep_pages_fetched: number;
  raw_chars_total: number;
  compressed_chars_total: number;
  compression_ratio_pct: number;
}

export interface RunRecord {
  run_id: string;
  query: string;
  require_plan_approval: boolean;
  max_subagents: number;
  use_ai: boolean;
  use_web_search: boolean;
  simulate_citation_demo: boolean;
  status: RunStatus;
  error: string | null;
  created_at: string;
  updated_at: string;
  plan: ResearchPlan | null;
  tasks: TaskCard[];
  events: AgentEvent[];
  sources: SourceItem[];
  subagent_briefs: SubagentBrief[];
  report_v1: DeepResearchReport | null;
  citation_v1: CitationVerdict | null;
  report_final: DeepResearchReport | null;
  citation_final: CitationVerdict | null;
  metrics: RunMetrics;
  markdown_report: string;
}

export interface RunSummary {
  run_id: string;
  query: string;
  complexity: ComplexityLevel;
  status: RunStatus;
  grounding_score: number | null;
  decision: string | null;
  subagents_count: number;
  sources_count: number;
  tasks_done: number;
  tasks_total: number;
  created_at: string;
  updated_at: string;
}

export interface GoldenEvalResult {
  passed: number;
  total: number;
  pass_rate: number;
  cases: Array<{
    id: string;
    title: string;
    passed: boolean;
    grounding_score: number;
    detail: string;
  }>;
}
