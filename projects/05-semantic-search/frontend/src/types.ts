export type Kind = "text" | "image";
export type Mode = "text" | "description" | "similar";
export interface Asset {
  id: string;
  title: string;
  body: string;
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
export interface Workspace {
  assets: Asset[];
  collections: Collection[];
  models: Record<Kind, Model>;
}
export interface SearchResult {
  asset_id: string;
  title: string;
  kind: Kind;
  snippet: string;
  score: number;
}
export interface SearchResponse {
  results: SearchResult[];
  mode: Mode;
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
}
export interface SearchInput {
  mode: Mode;
  query: string;
  asset_id: string | null;
  top_k: number;
  min_score: number;
}
