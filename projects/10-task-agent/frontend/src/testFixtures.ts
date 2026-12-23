import type { RunDetail, Status, Workspace } from "./types";
export const ticket = {
  id: "TK-1001",
  title: "Thanh toán báo lỗi",
  category: "technical",
  severity: "urgent",
  description: "Không thanh toán được.",
  revision: 1,
  team_id: "",
  priority: "normal",
  note: "",
};
export function run(
  id = "run-1",
  status: Status = "awaiting_review",
): RunDetail {
  return {
    id,
    ticket_id: ticket.id,
    goal: "Đọc ticket và đề xuất phân công phù hợp.",
    mode: "demo",
    provider: { label: "Workflow mẫu · không dùng LLM", model: "" },
    engine: "ticket-graph-v1",
    status,
    proposal: {
      ticket_id: ticket.id,
      ticket_revision: 1,
      team_id: "engineering",
      priority: "high",
      action_type: "approve_refund",
      action_label: "Hoàn tiền đơn hàng",
      order_id: "ORD-901",
      refund_amount_vnd: 1200000,
      rationale: "Theo quy định nguồn đã đọc.",
      customer_reply: "Chào quý khách, chúng tôi đã đề xuất hoàn tiền.",
      draft_note: "Ghi chú nội bộ chưa gửi ra ngoài.",
      sources: [],
      ticket_snapshot: { ...ticket },
    },
    proposal_hash: "a".repeat(64),
    decision: {},
    result: {},
    error: "",
    created_at: "2026-12-09T10:00:00Z",
    updated_at: "2026-12-09T10:00:00Z",
    events: [],
    receipt: null,
  };
}
export function workspace(): Workspace {
  return {
    tickets: [{ ...ticket }],
    teams: [],
    handbook: [],
    runs: [],
    engine: "ticket-graph-v1",
  };
}
