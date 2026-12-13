export type Provider = "cloudflare" | "ollama" | "demo";
export interface Policy {
  id: string;
  title: string;
  content: string;
  revision?: number;
  revision_id?: string;
}
export interface Source {
  type: "policy" | "order";
  title: string;
  items?: Policy[];
  found?: boolean;
  fixture?: boolean;
  order_code?: string;
  status?: string;
  description?: string;
  total?: string;
  currency?: string;
  expected_delivery?: string;
  fetched_at?: string;
  revision?: number;
}
export interface Message {
  id: string;
  turn_id: string | null;
  request_id: string;
  role: "user" | "assistant" | "staff" | "system";
  sequence?: number;
  author_id?: string | null;
  content: string;
  rating: -1 | 1 | null;
  created_at: string;
  turn_status: "running" | "completed" | "failed" | "cancelled";
  error_code: string | null;
  error_message: string | null;
  sources: Source[];
  tool_calls: number;
  model_rounds: number;
  action?: { order_code: string } | null;
}
export interface Conversation {
  id: string;
  title: string;
  provider: Provider;
  status: "active" | "waiting_staff" | "staff_active" | "resolved";
  revision?: number;
  created_at: string;
  updated_at: string;
}
export interface ConversationDetail extends Conversation {
  messages: Message[];
  ticket: Ticket | null;
  cursor?: number;
  has_more?: boolean;
  turn_updates?: Pick<
    Message,
    "turn_id" | "turn_status" | "error_code" | "error_message"
  >[];
}
export interface ConversationPage {
  items: Conversation[];
  total: number;
}
export interface SendResult {
  turn_id: string | null;
  request_id: string;
  replayed: boolean;
  message: Message;
}
export interface StoreInfo {
  name: string;
  policies: Policy[];
}

export interface User {
  id: string;
  email: string;
  role: "customer" | "staff" | "admin";
}

export interface Ticket {
  id: string;
  conversation_id: string;
  reason: string;
  status: "waiting" | "assigned" | "resolved" | "cancelled";
  assignee_id: string | null;
  revision: number;
  created_at: string;
  updated_at: string;
  assigned_at: string | null;
  closed_at: string | null;
  title?: string;
  customer_email?: string;
  conversation_status?: Conversation["status"];
}
export interface TicketPage {
  items: Ticket[];
  counts: Record<"waiting" | "mine" | "closed", number>;
  next_cursor: string | null;
}
export interface SupportDetail extends ConversationDetail {
  selected_ticket: Ticket;
}
