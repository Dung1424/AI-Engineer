export type Decision = "pending" | "approved" | "rejected";
export interface Prediction {
  class_id: number;
  label: string;
  display_label: string;
  score: number;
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
  classification: {
    status: "ready" | "unavailable" | "error";
    model: string;
    fingerprint: string | null;
    predictions: Prediction[];
    message: string;
  };
  safety: {
    status: "ready" | "not_configured" | "unavailable" | "error";
    model: string;
    nsfw_score: number | null;
    message: string;
  };
  signals: {
    code: string;
    level: "info" | "warning" | "attention";
    label: string;
    message: string;
  }[];
  recommendation: "review" | "check_quality" | "check_content";
  policy: {
    version: string;
    min_short_side: number;
    dark_brightness: number;
    bright_brightness: number;
    blur_threshold: number;
    uncertain_top1: number;
    nsfw_review_threshold: number;
  };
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
  top_label: string | null;
  category: string;
  created_at: string;
  updated_at: string;
}
export interface HistoryEvent {
  revision: number;
  action: string;
  analysis_id: number;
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
export interface Workspace {
  images: ImageSummary[];
  classifier: { model: string; weights_present: boolean };
  safety_enabled: boolean;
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
