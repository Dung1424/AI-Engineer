export type Features = Record<string, number>;
export interface FeatureInfo {
  name: string;
  label: string;
  min: number;
  max: number;
  step: number;
  unit: string;
}
export interface SourceRow {
  record: number;
  observed_at: string;
  features: Features;
  actual: number;
  incident: number | null;
}
export interface Dataset {
  id: string;
  title: string;
  hash: string;
  row_count: number;
  start_at: string;
  end_at: string;
  labeled_rows: number;
  created_at: string;
  rows?: SourceRow[];
}
export interface Metric {
  mae: number;
  rmse: number;
  r2: number | null;
  count: number;
}
export interface AlertMetric {
  labeled_rows: number;
  total_rows: number;
  alert_count: number;
  tp: number;
  fp: number;
  fn: number;
  tn: number;
  precision: number | null;
  recall: number | null;
  f1?: number | null;
}
export interface ThresholdPoint extends AlertMetric {
  tail_percent: number;
  threshold: number;
}
export interface FeatureStats {
  min: number;
  max: number;
  median: number;
  q25: number;
  q75: number;
  std?: number;
}
export interface FeatureReason {
  feature: string;
  value: number;
  train_median: number;
  zscore: number;
  direction: "high" | "low" | string;
}
export interface DriftFeature {
  name: string;
  psi: number;
  status: "stable" | "moderate" | "drift" | string;
  train_median: number;
  current_median: number;
}
export interface DriftReport {
  overall_status: "stable" | "moderate" | "drift" | string;
  max_psi: number;
  drifted_features: string[];
  moderate_features: string[];
  summary: string;
  features: DriftFeature[];
}
export interface OpsBrief {
  provider: string;
  model: string;
  verdict: "ready_to_deploy" | "tune_threshold" | "retrain_needed" | string;
  verdict_label: string;
  summary: string;
  findings: string[];
  actions: string[];
}
export interface Report {
  engine: string;
  sklearn_version: string;
  seed: number;
  dataset_hash: string;
  feature_order: string[];
  anomaly_features: string[];
  selected_model: string;
  selection_rule: string;
  split: Record<
    string,
    {
      count: number;
      start_at: string;
      end_at: string;
      first_record: number;
      last_record: number;
    }
  >;
  purged_records: number[];
  validation: Record<string, Metric>;
  test: Record<string, Metric>;
  test_improvement_percent: number | null;
  test_improvement_vs_naive_percent?: number | null;
  interval_confidence?: number;
  interval_half_width?: number;
  interval_coverage_test?: number;
  tail_percent: number;
  threshold: number;
  high_threshold?: number;
  threshold_rule: string;
  alert_evaluation: Record<string, AlertMetric>;
  threshold_curve?: ThresholdPoint[];
  drift?: DriftReport;
  feature_stats: Record<string, FeatureStats>;
  feature_importance: { name: string; value: number }[];
  warnings: string[];
}
export interface RunSummary {
  id: string;
  dataset_id: string;
  tail_percent: number;
  status: string;
  artifact_hash: string;
  error: string;
  created_at: string;
  finished_at: string;
  duration_ms: number;
  report: Report | null;
}
export interface Review {
  record: number;
  revision: number;
  status: string;
  note: string;
  updated_at: string;
}
export interface ScoreRow extends SourceRow {
  split: string;
  predicted: number;
  lower_bound?: number;
  upper_bound?: number;
  baseline: number;
  absolute_error: number;
  residual_zscore?: number;
  residual_anomaly?: boolean;
  raw_score: number;
  margin: number;
  is_alert: boolean;
  severity?: "normal" | "warning" | "critical" | string;
  top_reasons?: FeatureReason[];
  review: Review | null;
}
export interface RowsPage {
  rows: ScoreRow[];
  total: number;
  page: number;
  page_size: number;
  run_id: string;
  dataset_hash: string;
  artifact_hash: string;
}
export interface PredictionResult {
  predicted: number;
  lower_bound?: number;
  upper_bound?: number;
  interval_half_width?: number;
  baseline: number;
  selected_model: string;
  raw_score: number;
  threshold: number;
  margin: number;
  is_alert: boolean;
  severity?: "normal" | "warning" | "critical" | string;
  top_reasons?: FeatureReason[];
  deviations: ({
    name: string;
    value: number;
    scaled_distance: number;
    outside_training: boolean;
  } & FeatureStats)[];
  warnings: string[];
  interpretation: string;
  artifact_hash: string;
  reference_test_mae: number;
}
export interface Prediction {
  id: string;
  run_id: string;
  created_at: string;
  features: Features;
  result: PredictionResult;
}
export interface BatchRow {
  record: number;
  observed_at: string;
  features: Features;
  predicted: number;
  lower_bound: number;
  upper_bound: number;
  baseline: number;
  raw_score: number;
  margin: number;
  is_alert: boolean;
  severity: "normal" | "warning" | "critical" | string;
  top_reasons: FeatureReason[];
}
export interface BatchPredictionResult {
  run_id: string;
  artifact_hash: string;
  dataset_hash: string;
  selected_model: string;
  threshold: number;
  interval_half_width: number;
  summary: {
    total_rows: number;
    alert_count: number;
    critical_count: number;
    avg_predicted: number;
    max_predicted: number;
  };
  drift: DriftReport;
  rows: BatchRow[];
}
export interface RunDetail extends RunSummary {
  reviews: Review[];
  predictions: Prediction[];
}
export interface DatasetDetail {
  dataset: Dataset;
  page: number;
  page_size: number;
  runs: RunSummary[];
}
export interface EngineInfo {
  name: string;
  sklearn_version: string;
  models: string[];
  drift_method: string;
}
export interface AIStatus {
  ready: boolean;
  provider: string;
  model: string;
  message: string;
}
export interface Workspace {
  datasets: Dataset[];
  features: FeatureInfo[];
  samples: { id: string; title: string }[];
  engine?: EngineInfo;
  ai?: AIStatus;
}
