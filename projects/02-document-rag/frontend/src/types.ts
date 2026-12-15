export type RetrievalBackend = "cloudflare" | "tfidf" | "sentence_transformers";
export type GenerationMode = "cloudflare" | "extractive" | "ollama";
export interface IndexInfo {
  id: string;
  backend: RetrievalBackend;
  corpus_revision: number;
  chunk_count: number;
  dimension: number;
  created_at: string;
  state: "ready" | "stale";
}
export interface Workspace {
  corpus_revision: number;
  document_count: number;
  chunk_count: number;
  index: IndexInfo | null;
}
export interface LibraryDocument {
  id: string;
  title: string;
  filename: string;
  format: "md" | "txt" | "pdf";
  sha256: string;
  character_count: number;
  created_at: string;
  version?: number;
  family_id?: string;
  is_active?: boolean;
  page_count: number;
  chunk_count: number;
}
export interface Chunk {
  id: string;
  document_id: string;
  title: string;
  document_sha256: string;
  ordinal: number;
  page: number;
  start: number;
  end: number;
  text: string;
}
export interface DocumentDetail extends LibraryDocument {
  pages: string[];
  chunks: Chunk[];
}
export interface Evidence {
  chunk_id: string;
  document_id: string;
  document_title: string;
  document_sha256: string;
  page: number;
  start: number;
  end: number;
  quote: string;
  score: number;
  section_path?: string;
  source_type?: "ranked" | "adjacent";
}
export interface AskParameters {
  question: string;
  mode?: GenerationMode;
  top_k: number;
  min_score: number;
  document_ids: string[];
  request_id: string;
}
export interface TraceEntry {
  stage: string;
  title: string;
  duration_ms: number;
  detail: string;
}
export interface AnswerResult {
  id: string;
  question: string;
  mode: GenerationMode;
  retrieval_backend: RetrievalBackend;
  index_id: string;
  corpus_revision: number;
  answer: string;
  abstained: boolean;
  claims?: { text: string; evidence: { chunk_id: string; quote: string }[] }[];
  citations: Evidence[];
  retrieved: Evidence[];
  context_ids: string[];
  parameters: AskParameters;
  trace: TraceEntry[];
  diagnostics?: {
    retrieval?: {
      method?: string;
      query_embedding_ms?: number;
      query_cache_hit?: boolean;
      ranking_ms?: number;
      adjacent_count?: number;
      candidate_count?: number;
      context_chars?: number;
    };
    generation?: {
      prompt_version?: string;
      headers_ms?: number;
      body_read_ms?: number;
      http_total_ms?: number;
      claim_count?: number;
      output_chars?: number;
      usage?: {
        prompt_tokens?: number;
        completion_tokens?: number;
        total_tokens?: number;
      } | null;
    };
  };
  duration_ms: number;
  created_at: string;
  completed_at: string;
  replayed: boolean;
}
export interface QuestionSummary {
  id: string;
  question: string;
  mode: GenerationMode;
  status: "running" | "completed" | "failed";
  created_at: string;
  completed_at: string | null;
  corpus_revision: number;
  abstained: boolean | null;
  error_code: string | null;
  error_message: string | null;
}
export interface QuestionDetail extends QuestionSummary {
  parameters: AskParameters;
  result: AnswerResult | null;
  outdated: boolean;
}
export interface QuestionPage {
  items: QuestionSummary[];
  total: number;
}
export interface SystemInfo {
  app_name: string;
  version: string;
  model: string | null;
  generation: { state: string; message: string };
  embedding_model: string;
  default_retrieval: RetrievalBackend;
  default_generation: GenerationMode;
  limits: {
    file_bytes: number;
    documents: number;
    chunk_size: number;
    overlap: number;
  };
}

export interface User {
  id: string;
  email: string;
  name: string;
}
export interface AuthState {
  user: User | null;
  csrf_token: string;
}
