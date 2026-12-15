export type DocumentKind = "invoice" | "contract";
export type UploadKind = "auto" | DocumentKind;
export type DocumentStatus = "needs_review" | "approved" | "rejected";
export type UserRole = "clerk" | "reviewer" | "admin";
export type FieldSource = "rules" | "llm" | "hybrid_agreed" | "manual" | "none";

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

export interface Evidence {
  page: number;
  start: number;
  end: number;
  quote: string;
  ocr_score: number | null;
  box?: number[] | null;
}

export interface DocumentField {
  key: string;
  label: string;
  required: boolean;
  suggested_value: string | null;
  value: string | null;
  normalized: string | null;
  reviewed: boolean;
  source?: FieldSource;
  evidence: Evidence[];
}

export interface LineItem {
  description: string;
  quantity: string | null;
  unit_price: string | null;
  amount: string | null;
  tax_rate: string | null;
  normalized_amount?: string | null;
  evidence: Evidence[];
}

export interface LineItemEdit {
  description: string;
  quantity: string | null;
  unit_price: string | null;
  amount: string | null;
  tax_rate: string | null;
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
  status: DocumentStatus;
  revision: number;
  created_at: string;
  updated_at: string;
  field_count: number;
  reviewed_count: number;
  error_count: number;
  line_item_count?: number;
  engine: string;
  classified_kind?: DocumentKind | null;
  classification_confidence?: string | null;
  approved_by?: string | null;
  approved_at?: string | null;
  rejection_reason?: string | null;
}

export interface DocumentPage {
  number: number;
  text: string;
  method: string;
  width?: number | null;
  height?: number | null;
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
  actor_email?: string | null;
  actor_role?: string | null;
  note?: string | null;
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
  line_items?: LineItem[];
  checks: Check[];
  events: ReviewEvent[];
  extraction_meta?: Record<string, unknown>;
}

export interface FieldEdit {
  key: string;
  value: string | null;
  reviewed: boolean;
}

export interface Workspace {
  user?: UserAccount;
  documents: DocumentSummary[];
  ocr_enabled: boolean;
  extraction_mode?: string;
  ai?: { state: string; model?: string; message?: string };
  limits: { max_file_mib: number; max_pdf_pages: number };
  scope: string;
}
