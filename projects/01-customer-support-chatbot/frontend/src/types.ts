export type Provider = "ollama" | "demo";
export interface Policy {
  id: string;
  title: string;
  content: string;
}
export interface Source {
  type: "policy" | "order";
  title: string;
  items?: Policy[];
  found?: boolean;
  order_code?: string;
  status?: string;
  description?: string;
  total?: string;
  currency?: string;
  expected_delivery?: string;
}
export interface Message {
  id: string;
  turn_id: string;
  request_id: string;
  role: "user" | "assistant";
  content: string;
  rating: -1 | 1 | null;
  created_at: string;
  turn_status: "running" | "completed" | "failed";
  error_code: string | null;
  error_message: string | null;
  sources: Source[];
  tool_calls: number;
  model_rounds: number;
}
export interface Conversation {
  id: string;
  title: string;
  provider: Provider;
  status: "active" | "handoff";
  created_at: string;
  updated_at: string;
}
export interface ConversationDetail extends Conversation {
  messages: Message[];
  ticket: { id: string; reason: string; status: string } | null;
}
export interface ConversationPage {
  items: Conversation[];
  total: number;
}
export interface SendResult {
  turn_id: string;
  request_id: string;
  replayed: boolean;
  message: Message;
}
export interface SystemInfo {
  app_name: string;
  version: string;
  default_provider: Provider;
  model: string | null;
  ollama: {
    state: "not_configured" | "unavailable" | "model_missing" | "available";
    message: string;
  };
  demo_available: boolean;
  session_scope: string;
  store_data: string;
}
export interface StoreInfo {
  name: string;
  policies: Policy[];
  sample_orders: { code: string; email: string }[];
}
