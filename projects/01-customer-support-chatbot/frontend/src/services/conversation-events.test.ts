import { expect, it } from "vitest";
import { mergeEvents } from "./conversation-events";
import type { ConversationDetail, Message } from "../types";
function row(id: string, sequence: number): Message {
  return {
    id,
    sequence,
    role: "user",
    turn_id: "turn",
    request_id: id,
    content: id,
    rating: null,
    created_at: "2026-12-12",
    turn_status: "running",
    error_code: null,
    error_message: null,
    sources: [],
    tool_calls: 0,
    model_rounds: 0,
  };
}
function detail(
  messages: Message[],
  cursor: number,
  revision = 1,
): ConversationDetail {
  return {
    id: "a",
    title: "a",
    provider: "demo",
    status: "active",
    revision,
    messages,
    cursor,
    ticket: null,
    created_at: "",
    updated_at: "",
  };
}
it("ghép trang cursor không mất tin hoặc tạo trùng khi polling lặp", () => {
  const first = detail([row("one", 1)], 1);
  const page = detail([row("two", 2)], 2);
  const next = mergeEvents(first, page);
  expect(mergeEvents(next, page).messages.map((m) => m.id)).toEqual([
    "one",
    "two",
  ]);
});
it("response cũ không lùi cursor hoặc chế độ hỗ trợ", () => {
  const current = {
    ...detail([row("new", 3)], 3, 4),
    status: "staff_active" as const,
  };
  expect(mergeEvents(current, detail([row("old", 2)], 2, 3))).toBe(current);
  expect(mergeEvents(current, detail([], 1, 4))).toBe(current);
});
it("cancellation cập nhật trạng thái tin đã có trước cursor", () => {
  const next = mergeEvents(detail([row("one", 1)], 1), {
    ...detail([], 1, 2),
    status: "waiting_staff",
    turn_updates: [
      {
        turn_id: "turn",
        turn_status: "cancelled",
        error_code: "turn_cancelled",
        error_message: "Đã dừng",
      },
    ],
  });
  expect(next.messages[0].turn_status).toBe("cancelled");
});
it("không giữ tin optimistic đã được tải lại bằng ID server", () => {
  const first = detail([row("optimistic", 0)], 0);
  expect(
    mergeEvents(first, detail([row("server", 1)], 1)).messages.map((m) => m.id),
  ).toEqual(["server"]);
});
