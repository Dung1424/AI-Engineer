export type Severity = "critical" | "high" | "medium" | "low";
export type Category = "security" | "bug" | "performance" | "maintainability";
export type MergeDecision = "BLOCK" | "COMMENT" | "APPROVE";
export type FindingSource = "static" | "ast" | "llm";
export type SourceKind =
  | "sample"
  | "diff"
  | "git_repo"
  | "repo_upload"
  | "repo_full"
  | "github_url";

export interface DiffLine {
  kind: "add" | "del" | "context";
  old_line: number | null;
  new_line: number | null;
  content: string;
}

export interface DiffHunk {
  header: string;
  old_start: number;
  new_start: number;
  lines: DiffLine[];
}

export interface DiffFile {
  path: string;
  language: string;
  added_count: number;
  deleted_count: number;
  hunks: DiffHunk[];
}

export interface AstImpact {
  file: string;
  symbol: string;
  kind: "function" | "class" | "method";
  line: number;
  callers: string[];
}

export interface ReviewFinding {
  id: string;
  file: string;
  line: number;
  severity: Severity;
  category: Category;
  source: FindingSource;
  rule_id: string;
  title: string;
  evidence: string;
  explanation: string;
  suggested_patch: string;
  verified: boolean;
}

export interface StageTimings {
  t1_diff_ast_ms: number;
  t2_static_ms: number;
  t3_llm_ms: number;
  t4_verify_ms: number;
  total_ms: number;
}

export interface RepoOverview {
  tech_stack: string[];
  total_lines_scanned: number;
  llm_files_reviewed: number;
  llm_batches_run: number;
  dependencies_checked?: number;
  cve_findings_count?: number;
  architecture_summary: string;
  top_priorities: string[];
}

export interface ReviewReport {
  id: string;
  title: string;
  source_kind: SourceKind;
  created_at: string;
  ai_mode: "cloudflare" | "heuristic";
  model_used: string;
  score: number;
  decision: MergeDecision;
  summary: string;
  scanned_files_count: number;
  repo_overview?: RepoOverview;
  files: DiffFile[];
  ast_impacts: AstImpact[];
  findings: ReviewFinding[];
  dropped_hallucinations: number;
  deduplicated_count: number;
  timings: StageTimings;
  markdown_comment: string;
}

export type ScopeProfile = "production_code" | "security_critical" | "all_code";

export interface FolderGroup {
  folder: string;
  total_files: number;
  prod_files: number;
  critical_files: number;
  selected_by_default: boolean;
}

export interface ReviewRequestPayload {
  title?: string;
  diff_text?: string;
  sample_id?: string;
  repo_path?: string;
  github_url?: string;
  scan_mode?: "full_repo" | "git_diff";
  scope_profile?: ScopeProfile;
  include_dirs?: string[];
  git_scope?: "working" | "staged" | "last_commit";
  use_ai?: boolean;
}

export interface SamplePrMeta {
  id: string;
  title: string;
  description: string;
  badge: "vulnerable" | "buggy" | "clean";
  expected_decision: MergeDecision;
  diff_preview_files: string[];
}

export interface HistoryItem {
  id: string;
  title: string;
  source_kind: SourceKind;
  created_at: string;
  score: number;
  decision: MergeDecision;
  findings_count: number;
}

export interface BenchmarkCaseResult {
  sample_id: string;
  title: string;
  expected_rules: string[];
  matched_rules: string[];
  false_positives: number;
  decision_expected: MergeDecision;
  decision_actual: MergeDecision;
  passed: boolean;
}

export interface BenchmarkSummary {
  total_cases: number;
  passed_cases: number;
  precision: number;
  recall: number;
  f1: number;
  hallucinations_dropped: number;
  cases: BenchmarkCaseResult[];
}

export interface HealthReady {
  status: string;
  service: string;
  cloudflare_ai_ready: boolean;
  model: string;
  overview_model?: string;
}
