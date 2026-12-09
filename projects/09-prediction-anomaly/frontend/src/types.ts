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
}
export interface FeatureStats {
  min: number;
  max: number;
  median: number;
  q25: number;
  q75: number;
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
  tail_percent: number;
  threshold: number;
  threshold_rule: string;
  alert_evaluation: Record<string, AlertMetric>;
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
  baseline: number;
  absolute_error: number;
  raw_score: number;
  margin: number;
  is_alert: boolean;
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
  baseline: number;
  selected_model: string;
  raw_score: number;
  threshold: number;
  margin: number;
  is_alert: boolean;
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
export interface Workspace {
  datasets: Dataset[];
  features: FeatureInfo[];
  samples: { id: string; title: string }[];
}
