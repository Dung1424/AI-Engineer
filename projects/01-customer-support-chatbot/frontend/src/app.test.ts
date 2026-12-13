vi.mock("vue-router", async () => {
  const actual =
    await vi.importActual<typeof import("vue-router")>("vue-router");
  return { ...actual, useRoute: () => ({ query: {} }) };
});
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import App from "./views/chat/ChatView.vue";
import { api } from "./services/api";
import type { ConversationDetail, SendResult } from "./types";

vi.mock("./services/auth", () => ({
  user: { value: { id: "test", email: "test@example.com" } },
  logout: vi.fn(),
}));

vi.mock("./services/api", () => ({
  api: {
    conversations: vi.fn(),
    conversation: vi.fn(),
    create: vi.fn(),
    send: vi.fn(),
    store: vi.fn(),
  },
}));

const conversation: ConversationDetail = {
  id: "chat-1",
  title: "Cuộc trò chuyện mới",
  provider: "cloudflare",
  status: "active",
  created_at: "2026-12-11T08:00:00Z",
  updated_at: "2026-12-11T08:00:00Z",
  messages: [],
  ticket: null,
};
let wrapper: ReturnType<typeof mount>;

beforeEach(() => {
  vi.resetAllMocks();
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    value: { getItem: () => null, setItem: vi.fn() },
  });
  vi.mocked(api.conversations).mockResolvedValue({ items: [], total: 0 });
  vi.mocked(api.store).mockResolvedValue({ name: "Mây Store", policies: [] });
  vi.mocked(api.create).mockResolvedValue(conversation);
  vi.mocked(api.conversation).mockImplementation(async () => ({
    ...conversation,
    messages: [],
  }));
  vi.mocked(api.send).mockResolvedValue({} as SendResult);
  wrapper = mount(App, {
    global: { stubs: { RouterLink: { template: "<a><slot /></a>" } } },
  });
});
afterEach(() => wrapper.unmount());

it("gửi câu đầu trực tiếp, backend chọn cấu hình và không tạo hội thoại trùng", async () => {
  await flushPromises();
  let finish!: (value: ConversationDetail) => void;
  vi.mocked(api.create).mockReturnValue(
    new Promise((resolve) => (finish = resolve)),
  );
  await wrapper.get("textarea").setValue("Chính sách đổi trả thế nào?");
  await wrapper.get("form.composer").trigger("submit");
  await wrapper.get("form.composer").trigger("submit");
  expect(api.create).toHaveBeenCalledExactlyOnceWith();
  expect(wrapper.get("button.new-chat").attributes("disabled")).toBeDefined();
  expect(wrapper.find('input[type="radio"]').exists()).toBe(false);
  finish(conversation);
  await flushPromises();
  expect(api.send).toHaveBeenCalledExactlyOnceWith(
    conversation.id,
    "Chính sách đổi trả thế nào?",
    expect.any(String),
  );
});

it("tạo hội thoại lỗi vẫn giữ bản nháp và không gọi gửi tin", async () => {
  await flushPromises();
  vi.mocked(api.create).mockRejectedValue(
    new Error("Chưa kết nối được backend."),
  );
  await wrapper.get("textarea").setValue("Tôi cần hỗ trợ");
  await wrapper.get("form.composer").trigger("submit");
  await flushPromises();
  expect((wrapper.get("textarea").element as HTMLTextAreaElement).value).toBe(
    "Tôi cần hỗ trợ",
  );
  expect(wrapper.get('[role="alert"]').text()).toContain("Chưa kết nối");
  expect(api.send).not.toHaveBeenCalled();
});

it("nút bắt đầu mở chat trực tiếp, lịch sử demo cũ được ghi nhãn rõ", async () => {
  await flushPromises();
  vi.mocked(api.conversation).mockResolvedValue({
    ...conversation,
    provider: "demo",
  });
  await wrapper.get(".welcome-start button").trigger("click");
  await flushPromises();
  expect(api.create).toHaveBeenCalledExactlyOnceWith();
  expect(wrapper.get(".conversation-notice").text()).toContain("không gọi AI");
  expect(wrapper.find(".sample-card").exists()).toBe(false);
  expect(wrapper.find(".connection-card").exists()).toBe(false);
});

it.each(["waiting_staff", "staff_active", "active"] as const)(
  "gửi tin trong trạng thái %s chỉ hiện hiệu ứng bot khi đang chat với bot",
  async (status) => {
    await flushPromises();
    vi.mocked(api.create).mockResolvedValue({ ...conversation, status });
    vi.mocked(api.conversation).mockImplementation(async () => ({
      ...conversation,
      status,
      messages: [],
    }));
    await wrapper.get(".welcome-start button").trigger("click");
    await flushPromises();
    let finish!: (value: SendResult) => void;
    vi.mocked(api.send).mockReturnValue(
      new Promise((resolve) => (finish = resolve)),
    );
    await wrapper.get("textarea").setValue("Tôi gửi thêm thông tin");
    await wrapper.get("form.composer").trigger("submit");
    try {
      expect(wrapper.find(".typing-indicator").exists()).toBe(
        status === "active",
      );
      expect(wrapper.find(".send-button .spinner").exists()).toBe(true);
      if (status !== "active")
        expect(wrapper.text()).not.toContain("Mây đang xử lý yêu cầu");
    } finally {
      finish({} as SendResult);
      await flushPromises();
    }
  },
);
