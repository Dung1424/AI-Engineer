export interface Row {
  record: number;
  line: number;
  cells: string[];
}
export interface Column {
  name: string;
  kind: string;
  missing: number;
  numbers: number;
  non_numeric: number;
  distinct: number;
}
export interface Dataset {
  id: string;
  title: string;
  hash: string;
  delimiter: string;
  created_at: string;
  row_count: number;
  columns: Column[];
  rows: Row[];
}
export interface Filter {
  column: string;
  operator: string;
  value: string;
}
export interface Query {
  metric: string;
  value_column: string;
  group_by: string;
  invalid_policy: string;
  filters: Filter[];
}
export interface Value {
  exact: string;
  display: string;
  rounded: boolean;
}
export interface Group {
  id: string;
  key: string;
  missing: boolean;
  count: number;
  value: Value;
  records: number[];
}
export interface Fact {
  id: string;
  text: string;
  group_id?: string;
}
export interface Analysis {
  id: string;
  dataset_id: string;
  dataset_hash: string;
  created_at: string;
  query: Query;
  result: {
    engine: string;
    total_rows: number;
    matched_rows: number;
    used_rows: number;
    filtered_rows: number;
    missing_rows: number;
    invalid_rows: number;
    overall: Value;
    groups: Group[];
    excluded: { record: number; reason: string }[];
    facts: Fact[];
    warnings: string[];
  };
}
export interface Note {
  id: string;
  analysis_id: string;
  provider: string;
  status: string;
  selected_fact_ids: string[];
  engine: string;
  fingerprint: string;
  error: string;
  revision: number;
  review_status: string;
  review_note: string;
  created_at: string;
}
export interface AnalysisSummary {
  id: string;
  query: Query;
  overall: Value;
  used_rows: number;
  created_at: string;
}
export interface DatasetDetail {
  dataset: Dataset;
  page: number;
  page_size: number;
  analyses: AnalysisSummary[];
}
export interface AnalysisDetail {
  analysis: Analysis;
  notes: Note[];
}
export interface Evidence {
  rows: Row[];
  total: number;
  page: number;
  page_size: number;
  columns: Column[];
  dataset_hash: string;
}
export interface Workspace {
  datasets: Dataset[];
  ollama: { ready: boolean; model: string; digest: string };
  samples: { id: string; title: string }[];
}
