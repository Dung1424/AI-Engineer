export interface Segment {
  id: number;
  start: number;
  end: number;
  text: string;
  speaker?: "agent" | "customer" | "unknown";
  flags: string[];
}

export interface Transcript {
  version: number;
  source: "reference" | "cloudflare_whisper" | "manual";
  engine: string;
  fingerprint: string;
  language: string;
  segments: Segment[];
  warnings: string[];
  created_at: string;
}

export interface Citation {
  segment_id: number;
  quote: string;
}

export interface Point {
  text: string;
  citations: Citation[];
}

export interface Action extends Point {
  assignee: string | null;
  due: string | null;
}

export interface QACriterion {
  key: string;
  label: string;
  score: number;
  max_score: number;
  reason: string;
  citations: Citation[];
}

export interface FatalViolation {
  key: string;
  label: string;
  reason: string;
  citations: Citation[];
}

export interface AgentScorecard {
  rubric_name?: string;
  total_score: number;
  grade: string;
  criteria: QACriterion[];
  fatal_violations?: FatalViolation[];
  strengths: string[];
  coaching_tips: string[];
}

export interface RubricCriterion {
  key: string;
  label: string;
  max_score: number;
  scoring_guide: string;
}

export interface FatalRule {
  key: string;
  label: string;
  description: string;
}

export interface QARubric {
  name: string;
  criteria: RubricCriterion[];
  fatal_rules: FatalRule[];
  updated_at?: string;
}

export interface RubricPreset extends QARubric {
  id: string;
  description: string;
}

export type SentimentLabel = "positive" | "neutral" | "negative" | "frustrated";
export type EscalationRisk = "low" | "medium" | "high";

export interface SentimentSignal {
  segment_id: number;
  sentiment: SentimentLabel;
  quote: string;
}

export interface CustomerSentiment {
  label: SentimentLabel;
  score: number;
  escalation_risk: EscalationRisk;
  summary: string;
  trajectory: {
    opening: SentimentLabel;
    middle: SentimentLabel;
    closing: SentimentLabel;
  };
  signals: SentimentSignal[];
}

export interface ReportContent {
  summary?: string;
  speaker_labels?: Record<string, "agent" | "customer" | "unknown">;
  key_points: Point[];
  decisions: Point[];
  actions: Action[];
  agent_scorecard?: AgentScorecard | null;
  customer_sentiment?: CustomerSentiment | null;
  warnings: string[];
}

export interface Report {
  id: string;
  transcript_version: number;
  provider: string;
  engine: string;
  fingerprint: string;
  review_status: "draft" | "reviewed" | "needs_changes";
  review_note: string;
  qa_score?: number | null;
  final_qa_score?: number | null;
  sentiment_label?: string;
  sentiment_score?: number | null;
  escalation_risk?: string;
  content: ReportContent;
  created_at: string;
}

export interface ReviewEvent {
  id: number;
  report_id: string;
  actor_email: string;
  actor_role: string;
  status: string;
  note: string;
  final_qa_score: number | null;
  created_at: string;
}

export interface Job {
  id: string;
  kind: string;
  provider: string;
  language: string;
  status: "queued" | "running" | "succeeded" | "failed" | "interrupted";
  error_code: string;
  error_message: string;
  duration_ms: number;
  created_at: string;
  finished_at: string;
}

export interface CallRecord {
  id: string;
  title: string;
  agent_name?: string;
  duration_ms: number;
  revision: number;
  current_version: number;
  created_at: string;
  review_status?: string | null;
  qa_score?: number | null;
  ai_qa_score?: number | null;
  final_qa_score?: number | null;
  sentiment_label?: SentimentLabel | null;
  sentiment_score?: number | null;
  escalation_risk?: EscalationRisk | null;
  report_provider?: string | null;
}

export interface CallDetail extends CallRecord {
  transcript: Transcript | null;
  report: Report | null;
  versions: { version: number; source: string; created_at: string }[];
  reports: Omit<Report, "content">[];
  jobs: Job[];
  review_events?: ReviewEvent[];
}

export interface Snapshot {
  call: CallRecord;
  transcript: Transcript;
  report: Report | null;
}

export interface QASummary {
  total_calls: number;
  analyzed_calls: number;
  avg_qa_score: number | null;
  high_risk_calls: number;
  negative_sentiment_calls: number;
  low_qa_calls: number;
  pending_review_calls: number;
  reviewed_calls: number;
}

export interface SampleItem {
  id: string;
  title: string;
  agent_name?: string;
  description?: string;
}

export interface Workspace {
  calls: CallRecord[];
  samples: SampleItem[];
  qa_summary?: QASummary;
  rubric?: QARubric;
  rubric_presets?: RubricPreset[];
  capabilities: {
    ffmpeg: boolean;
    cloudflare?: {
      ready: boolean;
      asr_ready?: boolean;
      llm_ready?: boolean;
      asr_model: string;
      llm_model: string;
      message?: string;
    };
  };
}

export type AsrProvider = "cloudflare_whisper";
export type SummaryProvider = "cloudflare_llm";

export interface JobInput {
  request_id: string;
  revision: number;
  kind: "transcribe" | "summarize";
  provider: AsrProvider | SummaryProvider;
  language: "vi" | "en" | "auto";
  auto_summarize?: boolean;
}
