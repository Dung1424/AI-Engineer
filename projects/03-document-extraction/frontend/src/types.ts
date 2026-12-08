export type DocumentKind = "invoice" | "contract";
export interface Evidence {
  page: number;
  start: number;
  end: number;
  quote: string;
  ocr_score: number | null;
}
export interface DocumentField {
  key: string;
  label: string;
  required: boolean;
  suggested_value: string | null;
  value: string | null;
  normalized: string | null;
  reviewed: boolean;
  evidence: Evidence[];
}
export interface Check {
  code: string;
  severity: "error" | "warning" | "info";
  message: string;
  field_keys: string[];
}
export interface DocumentSummary {
  id: string;
  name: string;
  kind: DocumentKind;
  status: "needs_review" | "approved";
  revision: number;
  created_at: string;
  updated_at: string;
  field_count: number;
  reviewed_count: number;
  error_count: number;
  engine: string;
}
export interface DocumentPage {
  number: number;
  text: string;
  method: string;
  lines: {
    text: string;
    start: number;
    end: number;
    score: number | null;
    box: number[] | null;
  }[];
}
export interface ReviewEvent {
  revision: number;
  action: string;
  created_at: string;
  changes: {
    key: string;
    before: string | null;
    after: string | null;
    reviewed_before: boolean;
    reviewed_after: boolean;
  }[];
}
export interface DocumentDetail extends DocumentSummary {
  pages: DocumentPage[];
  fields: DocumentField[];
  checks: Check[];
  events: ReviewEvent[];
}
export interface FieldEdit {
  key: string;
  value: string | null;
  reviewed: boolean;
}
export interface Workspace {
  documents: DocumentSummary[];
  ocr_enabled: boolean;
  limits: { max_file_mib: number; max_pdf_pages: number };
  scope: string;
}
