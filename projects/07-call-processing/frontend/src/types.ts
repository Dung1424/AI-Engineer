export interface Segment {
  id: number;
  start: number;
  end: number;
  text: string;
  flags: string[];
}
export interface Transcript {
  version: number;
  source: "reference" | "whisper" | "manual";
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
export interface Report {
  id: string;
  transcript_version: number;
  provider: string;
  engine: string;
  fingerprint: string;
  review_status: "draft" | "reviewed" | "needs_changes";
  review_note: string;
  content: {
    key_points: Point[];
    decisions: Point[];
    actions: Action[];
    warnings: string[];
  };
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
  duration_ms: number;
  revision: number;
  current_version: number;
  created_at: string;
}
export interface CallDetail extends CallRecord {
  transcript: Transcript | null;
  report: Report | null;
  versions: { version: number; source: string; created_at: string }[];
  reports: Omit<Report, "content">[];
  jobs: Job[];
}
export interface Snapshot {
  call: CallRecord;
  transcript: Transcript;
  report: Report | null;
}
export interface Workspace {
  calls: CallRecord[];
  samples: { id: string; title: string }[];
  capabilities: {
    ffmpeg: boolean;
    whisper: { ready: boolean; model: string; device: string };
    ollama: { ready: boolean; model: string; digest: string | null };
    extractive: { ready: boolean };
  };
}
export interface JobInput {
  request_id: string;
  revision: number;
  kind: "transcribe" | "summarize";
  provider: "whisper" | "extractive" | "ollama";
  language: "vi" | "en" | "auto";
}
