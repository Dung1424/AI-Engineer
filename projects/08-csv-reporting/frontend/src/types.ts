export interface Row {
  record: number;
  line: number;
  cells: string[];
}
export interface Column {
  name: string;
  kind: string;
  free_text?: boolean;
  missing: number;
  numbers: number;
  non_numeric: number;
  dates: number;
  outliers: number;
  distinct: number;
  sample_values?: string[];
}
export interface ColumnEnrichment {
  source_column: string;
  target_column: string;
  model: string;
  categories: string[];
  total_rows: number;
  processed: number;
  skipped_empty: number;
  cache_hits: number;
  created_at: string;
}
export interface EnrichResponse {
  dataset: Dataset;
  enrichment: ColumnEnrichment;
  analysis?: Analysis | null;
}
export interface SourceRelation {
  mode: "single" | "union" | "left_join" | string;
  files: string[];
  primary_file?: string;
  join_key?: string;
  matched_rows?: number;
  total_rows?: number;
  summary: string;
}
export interface Dataset {
  id: string;
  title: string;
  hash: string;
  delimiter: string;
  created_at: string;
  row_count: number;
  duplicate_rows: number;
  relation?: SourceRelation;
  enrichments?: ColumnEnrichment[];
  columns: Column[];
  rows: Row[];
}
export interface UploadResponse {
  dataset: Dataset;
  datasets?: Dataset[];
  primary_analysis?: Analysis | null;
  auto_note?: Note | null;
  duplicate: boolean;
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
  group_by_period?: string;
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
  share_pct?: number;
  records: number[];
}
export interface Fact {
  id: string;
  text: string;
  group_id?: string;
}
export interface BriefHighlight {
  fact_id: string;
  text: string;
}
export interface ExecutiveBrief {
  summary: string;
  highlights: BriefHighlight[];
  cautions: string[];
}
export interface NLQueryResponse {
  question: string;
  explanation: string;
  query: Query;
  model: string;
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
  brief?: ExecutiveBrief;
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
export interface AIStatus {
  ready: boolean;
  provider: string;
  model: string;
  message: string;
}
export interface Workspace {
  datasets: Dataset[];
  ai: AIStatus;
  samples: { id: string; title: string }[];
}
