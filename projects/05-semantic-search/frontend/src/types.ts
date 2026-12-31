export type Kind = "text" | "image";
export type Mode = "all" | "text" | "description" | "similar" | "visual";
export type SearchStrategy = "hybrid" | "dense" | "lexical";
export type FeedbackVerdict = "positive" | "negative";

export interface RegionBox {
  id: string;
  label: string;
  box: [number, number, number, number];
}

export interface VisualMeta {
  dhash?: string;
  palette?: string[];
  color_names?: string[];
  caption_vi?: string;
  ocr_text?: string;
  regions?: RegionBox[];
  width?: number;
  height?: number;
  enriched_by?: string;
}

export interface Asset {
  id: string;
  title: string;
  body: string;
  tags: string[];
  category?: string;
  visual_meta?: VisualMeta | null;
  kind: Kind;
  created_at: string;
}

export interface Collection {
  kind: Kind;
  revision: number;
  indexed_revision: number;
  fingerprint: string;
  indexed_at: string;
}

export interface Model {
  ready: boolean;
  fingerprint: string;
  dimension: number;
}

export interface ColorOption {
  name: string;
  hex: string;
}

export interface Workspace {
  assets: Asset[];
  tags?: string[];
  categories?: string[];
  colors?: ColorOption[];
  feedback_count?: number;
  limits?: { text: number; image: number };
  collections: Collection[];
  models: Record<Kind, Model>;
  translator?: { state: string; model?: string; message: string };
  vision?: { state: string; provider?: string; model?: string; message: string };
  auto_index_on_write?: boolean;
}

export interface VisualSignals {
  semantic: number;
  color: number;
  dhash: number;
  lexical: number;
  caption_vi?: number;
  rerank?: number;
}

export interface SearchResult {
  asset_id: string;
  title: string;
  kind: Kind;
  snippet: string;
  tags?: string[];
  category?: string;
  palette?: string[];
  color_names?: string[];
  ocr_text?: string;
  matched_region?: RegionBox;
  is_near_duplicate?: boolean;
  signals?: VisualSignals;
  explanation?: string;
  reranked_by?: string;
  feedback?: FeedbackVerdict | null;
  score: number;
  dense_score?: number;
  lexical_score?: number;
  matched_terms?: string[];
}

export interface TranslationInfo {
  original: string;
  translated: string;
  expansions?: string[];
  used: boolean;
  provider: string;
  latency_ms: number;
  cached?: boolean;
}

export interface PipelineStage {
  stage: string;
  label: string;
  duration_ms: number;
  detail: string;
}

export interface QueryAnalysis {
  crop_box?: [number, number, number, number] | null;
  palette: string[];
  color_names: string[];
  dhash: string;
  regions: RegionBox[];
}

export interface SearchResponse {
  results: SearchResult[];
  mode: Mode;
  strategy?: SearchStrategy | string;
  query: string;
  source_id: string | null;
  revision: number;
  fingerprint: string;
  candidate_assets: number;
  candidate_vectors: number;
  dimension: number;
  duration_ms: number;
  metric: string;
  aggregation: string;
  translation?: TranslationInfo | null;
  applied_min_score?: number;
  auto_filtered?: boolean;
  pipeline_trace?: PipelineStage[];
  query_signature?: string | null;
  query_analysis?: QueryAnalysis | null;
}

export interface SearchInput {
  mode: Exclude<Mode, "visual">;
  strategy?: SearchStrategy;
  query: string;
  asset_id: string | null;
  tags?: string[];
  category?: string | null;
  color?: string | null;
  top_k: number;
  min_score: number | null;
}

export interface VisualSearchOptions {
  topK?: number;
  minScore?: number | null;
  tags?: string[];
  category?: string;
  color?: string;
  refineText?: string;
  textWeight?: number;
  cropBox?: [number, number, number, number] | null;
  useRerank?: boolean;
}
