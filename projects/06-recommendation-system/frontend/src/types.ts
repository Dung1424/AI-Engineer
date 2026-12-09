export type Mode = "popular" | "content" | "collaborative" | "hybrid";
export type Tab = "recommendations" | "catalog" | "activity";
export interface Item {
  id: string;
  title: string;
  description: string;
  body: string;
  category: string;
  category_label: string;
  tags: string[];
  minutes: number;
  level: string;
}
export interface ItemState {
  item_id: string;
  views: number;
  liked: boolean;
  hidden: boolean;
}
export interface Feedback {
  request_id: string;
  revision: number;
  action: "view" | "like" | "hide" | "preset" | "reset";
  item_id?: string;
  value?: boolean;
  preset_id?: "foundation" | "backend" | "vision";
}
export interface HistoryEvent {
  id: number;
  action: string;
  details: Partial<Feedback>;
  revision: number;
  created_at: string;
}
export interface Profile {
  revision: number;
  states: ItemState[];
  history: HistoryEvent[];
}
export interface Workspace {
  catalog: Item[];
  profile: Profile;
  model: {
    ready: boolean;
    fingerprint: string;
    synthetic: boolean;
    training_users: number;
    training_events: number;
    cold_items: number;
    cutoff: string;
  };
}
export interface Evidence {
  item_id: string;
  title: string;
  similarity: number;
  signal_weight: number;
  shared_tags?: string[];
  cooccurrence?: number;
}
export interface Recommendation {
  item_id: string;
  rank: number;
  score: number;
  reason: string;
  components: Record<"content" | "collaborative" | "popular", number>;
  contributions: Record<"content" | "collaborative" | "popular", number>;
  evidence: {
    content: Evidence | null;
    collaborative: Evidence | null;
    community_users: number;
  };
}
export interface RecommendationResponse {
  results: Recommendation[];
  requested_mode: Mode;
  effective_mode: Mode;
  fallback_reason: string | null;
  active_weights: Record<"content" | "collaborative" | "popular", number>;
  candidate_count: number;
  positive_seeds: number;
  profile_weight: number;
  revision: number;
  fingerprint: string;
  duration_ms: number;
}
