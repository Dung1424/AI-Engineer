export type VoiceMode = "cloudflare" | "demo";
export type VoiceId = "vi-VN-HoaiMyNeural" | "vi-VN-NamMinhNeural";
export type SessionState =
  | "idle"
  | "listening"
  | "transcribing"
  | "thinking"
  | "speaking"
  | "transferred"
  | "ended";

export interface ProviderStatus {
  engine: string;
  tools_count: number;
  cloudflare_available: boolean;
  livekit_available?: boolean;
  livekit_url?: string;
  vad_engine?: string;
  asr_model: string;
  llm_model: string;
  tts_engine: string;
  default_voice: string;
  message: string;
}

export interface LiveKitTokenResponse {
  url: string;
  room: string;
  token: string;
  call: VoiceCallDetail;
}

export interface OrderRecord {
  id: string;
  customer_name: string;
  customer_tier: "vip" | "standard";
  item: string;
  amount_vnd: number;
  days_since_purchase: number;
  payment_status: string;
  delivery_status: string;
  resolution_status: string;
  refund_amount_vnd: number;
}

export interface AppointmentRecord {
  id: string;
  call_id: string;
  customer_name: string;
  phone: string;
  slot: string;
  reason: string;
  status: string;
  created_at: string;
}

export interface RefundRequestRecord {
  id: string;
  call_id: string;
  order_id: string;
  amount_vnd: number;
  reason: string;
  status: string;
  created_at: string;
}

export interface ToolCallLog {
  name: string;
  arguments: Record<string, unknown>;
  ok: boolean;
  result: Record<string, unknown>;
}

export interface LatencyMetrics {
  stt_ms?: number;
  llm_ms?: number;
  tts_first_ms?: number;
  total_ms?: number;
}

export interface CallTurn {
  id: number;
  call_id: string;
  role: "user" | "assistant";
  text: string;
  spoken_text: string;
  interrupted: boolean;
  tool_calls: ToolCallLog[];
  security_flags: string[];
  latency: LatencyMetrics;
  created_at: string;
}

export interface DialogState {
  caller_pronoun: string;
  active_intent: string;
  order_id: string | null;
  customer_name: string | null;
  phone: string | null;
  slot: string | null;
  reason: string | null;
  pending_confirmation: "booking" | "refund" | null;
}

export interface CallSummaryRecord {
  id: string;
  caller_name: string;
  mode: VoiceMode;
  voice: VoiceId;
  status: "active" | "ended" | "transferred";
  barge_in_count: number;
  transferred_reason: string;
  summary: string;
  dialog_state?: DialogState;
  created_at: string;
  ended_at: string;
}

export interface VoiceCallDetail extends CallSummaryRecord {
  turns: CallTurn[];
  appointments: AppointmentRecord[];
  refund_requests: RefundRequestRecord[];
}

export interface VoiceProfile {
  id: VoiceId;
  label: string;
  gender: string;
}

export interface QuickScenario {
  id: string;
  label: string;
  text: string;
}

export interface WorkspaceData {
  owner: string;
  orders: OrderRecord[];
  calls: CallSummaryRecord[];
  appointments: AppointmentRecord[];
  refund_requests: RefundRequestRecord[];
  appointment_slots: { slot: string; available: boolean }[];
  policies: { id: string; title: string; text: string }[];
  voices: VoiceProfile[];
  quick_scenarios: QuickScenario[];
}
