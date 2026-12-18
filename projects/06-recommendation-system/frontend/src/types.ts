export type Mode = "popular" | "content" | "collaborative" | "hybrid";
export type Tab = "recommendations" | "catalog" | "activity" | "studio";
export type UserRole = "admin" | "member";

export interface UserAccount {
  id: string;
  email: string;
  name: string;
  role: UserRole;
  created_at?: string;
}

export interface AuthState {
  user: UserAccount | null;
  csrf_token: string;
}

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
  custom?: boolean;
}

export interface ItemState {
  item_id: string;
  views: number;
  liked: boolean;
  hidden: boolean;
  updated_at?: string;
}

export interface Feedback {
  request_id: string;
  revision: number;
  action: "view" | "like" | "hide" | "preset" | "reset" | "onboarding";
  item_id?: string;
  value?: boolean;
  preset_id?: "foundation" | "backend" | "vision";
  categories?: string[];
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
  preferred_categories?: string[];
  states: ItemState[];
  history: HistoryEvent[];
}

export interface Policy {
  content_weight: number;
  collaborative_weight: number;
  popular_weight: number;
  diversity_lambda: number;
  negative_penalty: number;
  cold_item_boost: number;
  recency_half_life_days: number;
  updated_at?: string;
  updated_by?: string;
}

export interface OnlineAnalytics {
  impressions: number;
  clicks: number;
  likes: number;
  hides: number;
  ctr: number;
  like_rate: number;
  hide_rate: number;
  cold_impressions: number;
  cold_ctr: number;
  avg_click_rank: number;
  by_mode: Record<
    string,
    { impressions: number; clicks: number; likes: number; hides: number; ctr: number }
  >;
}

export interface Workspace {
  user?: UserAccount;
  catalog: Item[];
  profile: Profile;
  policy?: Policy;
  analytics?: OnlineAnalytics;
  model: {
    ready: boolean;
    fingerprint: string;
    synthetic: boolean;
    training_users: number;
    training_events: number;
    live_events_included?: number;
    cold_items: number;
    total_items?: number;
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
  is_cold_item?: boolean;
  reason: string;
  components: Record<"content" | "collaborative" | "popular", number>;
  contributions: Record<"content" | "collaborative" | "popular", number>;
  evidence: {
    content: Evidence | null;
    collaborative: Evidence | null;
    community_users: number;
    negative_penalty?: number;
    cold_item_adaptive?: boolean;
    onboarding_match?: boolean;
  };
}

export interface RecommendationResponse {
  results: Recommendation[];
  requested_mode: Mode;
  effective_mode: Mode;
  fallback_reason: string | null;
  active_weights: Record<"content" | "collaborative" | "popular", number>;
  diversity_lambda?: number;
  intra_list_diversity?: number;
  candidate_count: number;
  positive_seeds: number;
  hidden_count?: number;
  profile_weight: number;
  revision: number;
  fingerprint: string;
  duration_ms: number;
}

export interface SimilarItem {
  item_id: string;
  title: string;
  category: string;
  category_label: string;
  minutes: number;
  level: string;
  score: number;
  shared_tags: string[];
  reason: string;
}

export interface CatalogItemInput {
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

export const roleLabels: Record<UserRole, string> = {
  admin: "Quản trị",
  member: "Thành viên",
};
