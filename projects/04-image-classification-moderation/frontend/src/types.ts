export type Decision = "pending" | "approved" | "rejected";
export type UserRole = "uploader" | "moderator" | "admin";
export type ActorRole = UserRole | "system_policy";
export type Priority = "normal" | "high" | "critical";
export type SortMode = "priority" | "recent";
export type ProcessingState = "queued" | "running" | "done" | "failed";
export type RoutingLane = "red" | "yellow" | "green";
export type VisionMode =
  | "safety_gated"
  | "strict_cost_gated"
  | "always"
  | "off";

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

export interface QRCodeResult {
  found: boolean;
  payloads: string[];
  message: string;
}

export interface PipelineStep {
  stage: string;
  label: string;
  status: "passed" | "flagged" | "skipped" | "fallback" | "error";
  duration_ms: number;
  detail: string;
}

export interface PolicyConfig {
  version: string;
  min_short_side: number;
  dark_brightness: number;
  bright_brightness: number;
  blur_threshold: number;
  nsfw_review_threshold: number;
  phash_max_distance: number;
  vision_mode?: VisionMode;
  auto_approve_low_risk?: boolean;
}

export interface VisionAssessment {
  status: "not_configured" | "ready" | "fallback" | "skipped" | "error";
  model: string;
  summary_vi?: string | null;
  business_category?: string | null;
  safety_risk?: "low" | "medium" | "high" | null;
  flags: string[];
  reasoning_vi?: string | null;
  error_code?: string | null;
  skip_reason?: string | null;
  latency_ms?: number | null;
  message: string;
}

export interface PerceptualMatch {
  matched_image_id: string;
  matched_name: string;
  matched_status: Decision;
  hamming_distance: number;
  is_blocklist: boolean;
}

export interface Analysis {
  quality: {
    width: number;
    height: number;
    brightness: number;
    contrast: number;
    sharpness: number;
    dark_fraction: number;
    bright_fraction: number;
  };
  safety: {
    status: "ready" | "not_configured" | "unavailable" | "error";
    model: string;
    nsfw_score: number | null;
    message: string;
  };
  qr?: QRCodeResult;
  vision?: VisionAssessment;
  perceptual_hash?: string;
  perceptual_matches?: PerceptualMatch[];
  pipeline_trace?: PipelineStep[];
  signals: {
    code: string;
    level: "info" | "warning" | "attention";
    label: string;
    message: string;
  }[];
  recommendation: "review" | "check_quality" | "check_content";
  routing_lane?: RoutingLane;
  risk_score?: number;
  priority?: Priority;
  sensitive_blur?: boolean;
  policy: PolicyConfig;
  duration_ms: number;
}

export interface ImageSummary {
  id: string;
  name: string;
  width: number;
  height: number;
  status: Decision;
  revision: number;
  recommendation: string;
  routing_lane?: RoutingLane;
  risk_score?: number;
  priority?: Priority;
  sensitive_blur?: boolean;
  processing_state?: ProcessingState;
  processing_stage?: string;
  processing_error?: string;
  perceptual_hash?: string;
  qr_found?: boolean;
  vision_status?: string;
  signal_codes?: string[];
  business_group?: string | null;
  summary_vi?: string | null;
  category: string;
  reviewed_by?: string | null;
  reviewed_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface HistoryEvent {
  revision: number;
  action: string;
  analysis_id: number;
  actor_email?: string | null;
  actor_role?: ActorRole | null;
  created_at: string;
  changes: {
    before?: { status: Decision; reason: string; category?: string };
    after?: { status: Decision; reason: string; category?: string };
  };
}

export interface ImageDetail extends ImageSummary {
  analysis: Analysis;
  reason: string;
  history: HistoryEvent[];
}

export interface Sample {
  id: string;
  title: string;
  description: string;
}

export interface QueueStats {
  queued: number;
  running: number;
  failed: number;
  vlm_saved_count: number;
  vlm_called_count: number;
  auto_approved_count: number;
}

export interface Workspace {
  user?: UserAccount;
  images: ImageSummary[];
  queue_stats?: QueueStats;
  policy?: PolicyConfig;
  local_checks?: { dhash_enabled: boolean; qr_enabled: boolean };
  safety_enabled: boolean;
  vision?: { state: string; model?: string; message: string };
  async_worker_enabled?: boolean;
  max_images: number;
  samples: Sample[];
}

export interface ReviewDraft {
  decision: Decision;
  reason: string;
  category: string;
  inspected: boolean;
}

export const decisionLabels: Record<Decision, string> = {
  pending: "Chờ duyệt",
  approved: "Đã duyệt",
  rejected: "Đã từ chối",
};

export const priorityLabels: Record<Priority, string> = {
  critical: "Khẩn cấp",
  high: "Ưu tiên",
  normal: "Bình thường",
};

export const roleLabels: Record<ActorRole, string> = {
  admin: "Quản trị",
  moderator: "Kiểm duyệt",
  uploader: "Tải ảnh",
  system_policy: "Tự động (Policy)",
};

export const laneLabels: Record<RoutingLane, string> = {
  red: "Làn Đỏ",
  yellow: "Làn Vàng",
  green: "Làn Xanh",
};

export const stageLabels: Record<string, string> = {
  stage0_blocklist: "Tầng 0 · Blocklist",
  stage1_triage: "Tầng 1 · Chất lượng & QR",
  stage2_vision: "Tầng 2 · Vision AI",
  stage3_policy: "Tầng 3 · Policy",
};

export const visionModeLabels: Record<VisionMode, string> = {
  safety_gated: "An toàn thông minh (Safety-Aware — khuyên dùng)",
  strict_cost_gated: "Tiết kiệm quota (chỉ gọi khi có cờ QR / gần trùng)",
  always: "Luôn gọi Vision AI (trừ Blocklist)",
  off: "Tắt Vision AI (chỉ kiểm chất lượng, QR & dHash)",
};
