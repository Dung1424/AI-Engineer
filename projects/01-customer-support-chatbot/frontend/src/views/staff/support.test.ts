import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import { api } from "../../services/api";
import { user } from "../../services/auth";
import { supportApi } from "../../services/support";
import type { SupportDetail, Ticket } from "../../types";
import SupportView from "./SupportView.vue";

vi.mock("../../services/api", async (importOriginal) => ({
  ...(await importOriginal<typeof import("../../services/api")>()),
  api: { store: vi.fn() },
}));
vi.mock("../../services/support", () => ({
  supportApi: {
    list: vi.fn(),
    detail: vi.fn(),
    events: vi.fn(),
    execute: vi.fn(),
  },
}));

const createdAt = "2026-12-12T00:00:00+00:00";
let row: Ticket;
let thread: SupportDetail;
let wrapper: ReturnType<typeof mount>;
const copy = <T>(value: T): T => JSON.parse(JSON.stringify(value));

beforeEach(async () => {
  vi.resetAllMocks();
  vi.useFakeTimers();
  user.value = { id: "staff", email: "staff@example.com", role: "staff" };
  row = {
    id: "ticket",
    conversation_id: "conversation",
    reason: "Tôi cần đổi sản phẩm",
    status: "waiting",
    revision: 1,
    assignee_id: null,
    created_at: createdAt,
    updated_at: createdAt,
    assigned_at: null,
    closed_at: null,
    title: "Yêu cầu đổi hàng",
    customer_email: "customer@example.com",
  };
  thread = {
    id: "conversation",
    title: row.title!,
    provider: "cloudflare",
    status: "waiting_staff",
    revision: 1,
    created_at: createdAt,
    updated_at: createdAt,
    cursor: 1,
    ticket: row,
    selected_ticket: row,
    messages: [
      {
        id: "answer",
        role: "assistant",
        turn_id: "turn",
        request_id: "old-request",
        content: "Chính sách đang công bố",
        created_at: createdAt,
        rating: null,
        turn_status: "completed",
        error_code: null,
        error_message: null,
        tool_calls: 1,
        model_rounds: 1,
        sequence: 1,
        sources: [{ type: "policy", title: "Nguồn chính sách", items: [] }],
      },
    ],
  };
  vi.mocked(api.store).mockResolvedValue({
    name: "Mây",
    policies: [],
  } as never);
  vi.mocked(supportApi.list).mockImplementation(async (view) => ({
    items:
      (view === "waiting" && row.status === "waiting") ||
      (view === "mine" && row.status === "assigned")
        ? [copy(row)]
        : [],
    counts: {
      waiting: row.status === "waiting" ? 1 : 0,
      mine: row.status === "assigned" ? 1 : 0,
      closed: row.status === "resolved" ? 1 : 0,
    },
    next_cursor: null,
  }));
  vi.mocked(supportApi.detail).mockImplementation(async () => copy(thread));
  vi.mocked(supportApi.events).mockImplementation(async () => copy(thread));
  vi.mocked(supportApi.execute).mockImplementation(async (command) => {
    row.revision++;
    if (command.action === "claim") {
      row.status = "assigned";
      row.assignee_id = "staff";
      thread.status = "staff_active";
    } else if (command.action === "messages") {
      thread.messages.push({
        ...thread.messages[0],
        id: "staff-message",
        role: "staff",
        turn_id: null,
        request_id: command.payload.request_id,
        content: command.payload.content!,
        sources: [],
        model_rounds: 0,
        tool_calls: 0,
        sequence: 2,
      });
      thread.cursor = 2;
    } else {
      row.status = "resolved";
      thread.status = command.payload.mode === "bot" ? "active" : "resolved";
    }
    thread.revision = row.revision;
    return copy(row);
  });
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: "/staff", component: SupportView }],
  });
  await router.push("/staff");
  wrapper = mount(SupportView, { global: { plugins: [router] } });
  await flushPromises();
});
afterEach(() => {
  wrapper.unmount();
  user.value = null;
  vi.useRealTimers();
});
const button = (text: string) =>
  wrapper.findAll("button").find((item) => item.text().includes(text))!;

it("nhân viên tiếp nhận, trả lời và chuyển chatbot qua các nút giao diện", async () => {
  await wrapper.get(".support-ticket").trigger("click");
  await flushPromises();
  expect(wrapper.find("textarea").exists()).toBe(false);
  await button("Tiếp nhận yêu cầu").trigger("click");
  await flushPromises();
  await wrapper.get("textarea").setValue("Mình đã nhận thông tin của bạn.");
  await wrapper.get("form").trigger("submit");
  await flushPromises();
  expect(wrapper.get("textarea").element.value).toBe("");
  expect(wrapper.get(".message-row.staff").text()).toContain(
    "Mình đã nhận thông tin của bạn.",
  );
  await button("Chuyển về chatbot").trigger("click");
  await flushPromises();
  expect(wrapper.find("textarea").exists()).toBe(false);
  expect(thread.status).toBe("active");
  expect(
    vi.mocked(supportApi.execute).mock.calls.map(([command]) => command.action),
  ).toEqual(["claim", "messages", "resolve"]);
});

it("bảng nguồn chỉ xuất hiện khi mở và đóng được trên khu nhân viên", async () => {
  expect(wrapper.find(".context-panel").exists()).toBe(false);
  await wrapper.get(".support-ticket").trigger("click");
  await flushPromises();
  await button("Nguồn chính sách").trigger("click");
  await flushPromises();
  expect(wrapper.get(".context-panel").text()).toContain("Nguồn chính sách");
  await wrapper.get('button[aria-label="Đóng thông tin"]').trigger("click");
  expect(wrapper.find(".context-panel").exists()).toBe(false);
});
