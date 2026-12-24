export type RuleType = "polygon_intrusion" | "tripwire_line" | "speed_zone" | "fall_zone" | "face_zone";
export type AnalyticsProfileId = "traffic" | "people" | "fall_safety" | "face_analytics" | "mixed";
export type TrackerEngine =
  | "yolo_hybrid"
  | "yolo_hybrid_m"
  | "yolo_pose"
  | "face_onnx"
  | "yolo_bytetrack"
  | "motion_tracker";

export interface AnalyticsProfileSpec {
  id: AnalyticsProfileId;
  label: string;
  description: string;
  allowed_classes: string[];
  supported_rule_types: RuleType[];
  default_engine: TrackerEngine;
  default_fps: number;
  default_confidence: number;
  default_focus_crop: boolean;
}

export interface ObjectClassOption {
  id: string;
  label: string;
}

export interface ProviderStatus {
  engine: string;
  ultralytics_available: boolean;
  yolo_model: string;
  device?: string;
  weights_cached: boolean;
  engines: string[];
  cloudflare_available: boolean;
  llm_model: string;
  allowed_classes: ObjectClassOption[];
  message: string;
}

export interface ZoneRule {
  id: string;
  video_id: string;
  name: string;
  rule_type: RuleType;
  points: [number, number][];
  target_classes: string[];
  min_dwell_sec: number;
  cooldown_sec: number;
  real_width_m?: number;
  real_length_m?: number;
  speed_limit_kmh?: number;
  color: string;
  enabled: boolean;
  created_at: string;
}

export interface VideoAsset {
  id: string;
  title: string;
  description: string;
  scenario_type: string;
  analytics_profile: AnalyticsProfileId;
  source_path: string;
  poster_path: string;
  poster_url: string;
  media_url: string;
  width: number;
  height: number;
  fps: number;
  duration_sec: number;
  frame_count: number;
  is_sample: boolean;
  created_at: string;
  rules: ZoneRule[];
}

export interface DetectionEvent {
  id: string;
  job_id: string;
  video_id: string;
  rule_id: string;
  rule_name: string;
  event_type:
    | "line_in"
    | "line_out"
    | "zone_intrusion"
    | "speed_violation"
    | "fall_detected"
    | "emotion_alert";
  severity: "info" | "warning" | "high";
  track_id: number;
  object_class: string;
  confidence: number;
  timestamp_sec: number;
  frame_index: number;
  dwell_sec: number;
  speed_kmh?: number;
  snapshot_path: string;
  snapshot_url: string;
  detail_text: string;
  created_at: string;
}

export interface FaceMeta {
  estimated_age?: number;
  age_group?: string;
  gender?: string;
  dominant_emotion?: string;
  sentiment?: string;
}

export interface FaceSummary {
  faces_analyzed: number;
  avg_age: number;
  emotion_breakdown: Record<string, number>;
  sentiment_breakdown: Record<string, number>;
  age_group_breakdown: Record<string, number>;
  gender_breakdown: Record<string, number>;
}

export interface TrackSummary {
  track_id: number;
  object_class: string;
  first_seen_sec: number;
  last_seen_sec: number;
  max_dwell_sec: number;
  frames_seen: number;
  peak_confidence: number;
  avg_speed_kmh?: number;
  peak_speed_kmh?: number;
  crossed_directions: string[];
  face_meta?: FaceMeta;
}

export interface TimelineBucket {
  second: number;
  active_objects: number;
  in: number;
  out: number;
  intrusions: number;
}

export interface JobMetrics {
  unique_tracks?: number;
  raw_tracks?: number;
  filtered_short_tracks?: number;
  total_in?: number;
  total_out?: number;
  net_occupancy_delta?: number;
  total_intrusions?: number;
  total_speed_violations?: number;
  total_falls?: number;
  total_emotion_alerts?: number;
  face_summary?: FaceSummary | null;
  avg_speed_kmh?: number;
  max_speed_kmh?: number;
  measured_speed_tracks?: number;
  frames_processed?: number;
  effective_fps?: number;
  stride?: number;
  class_breakdown?: Record<string, number>;
}

export interface AnalysisJob {
  id: string;
  video_id: string;
  status: "queued" | "running" | "completed" | "failed";
  engine: TrackerEngine;
  target_fps: number;
  confidence_threshold: number;
  progress_pct: number;
  frames_processed: number;
  total_frames_sampled: number;
  annotated_media_url: string;
  metrics: JobMetrics;
  timeline: TimelineBucket[];
  summary_text: string;
  summary_source: string;
  error_message: string;
  created_at: string;
  completed_at: string;
  events?: DetectionEvent[];
  tracks?: TrackSummary[];
}

export interface WorkspaceData {
  scope: string;
  videos: VideoAsset[];
  jobs: AnalysisJob[];
  classes: ObjectClassOption[];
  profiles?: AnalyticsProfileSpec[];
}
