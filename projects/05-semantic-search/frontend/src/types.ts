export type Kind = "text" | "image";
export type Mode = "all" | "text" | "description" | "similar" | "visual";
export type SearchStrategy = "hybrid" | "dense" | "lexical";
export type UserRole = "admin" | "editor" | "viewer";

export interface UserAccount {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  workspace_id: string;
  created_at?: string;
}

export interface AuthState {
  user: UserAccount | null;
  csrf_token: string;
}

export interface Asset {
  id: string;
  title: string;
  body: string;
  tags: string[];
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
  user?: UserAccount;
  assets: Asset[];
  tags?: string[];
  collections: Collection[];
  models: Record<Kind, Model>;
  translator?: { state: string; model?: string; message: string };
  auto_index_on_write?: boolean;
}

export interface SearchResult {
  asset_id: string;
  title: string;
  kind: Kind;
  snippet: string;
  tags?: string[];
  score: number;
  dense_score?: number;
  lexical_score?: number;
  matched_terms?: string[];
}

export interface TranslationInfo {
  original: string;
  translated: string;
  used: boolean;
  provider: string;
  latency_ms: number;
  cached?: boolean;
}

export interface SearchResponse {
  results: SearchResult[];
  mode: Mode;
  strategy?: SearchStrategy;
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
}

export interface SearchInput {
  mode: Exclude<Mode, "visual">;
  strategy?: SearchStrategy;
  query: string;
  asset_id: string | null;
  tags?: string[];
  top_k: number;
  min_score: number | null;
}

export const roleLabels: Record<UserRole, string> = {
  admin: "Quản trị",
  editor: "Biên tập",
  viewer: "Người xem",
};
