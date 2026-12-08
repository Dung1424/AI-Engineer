import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import { mount } from "@vue/test-utils";
import { api } from "../services/api";
import { useChat } from "./useChat";
import type { ConversationDetail, Message, SendResult } from "../types";
vi.mock("../services/api", () => ({
  api: {
    conversation: vi.fn(),
    conversations: vi.fn(),
    create: vi.fn(),
    send: vi.fn(),
    remove: vi.fn(),
    rename: vi.fn(),
    feedback: vi.fn(),
    system: vi.fn(),
    store: vi.fn(),
  },
}));
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => (resolve = done));
  return { promise, resolve };
}
function detail(id: string): ConversationDetail {
  return {
    id,
    title: id,
    provider: "demo",
    status: "active",
    created_at: "2026-12-08T00:00:00Z",
    updated_at: "2026-12-08T00:00:00Z",
    messages: [],
    ticket: null,
  };
}
function message(): Message {
  return {
    id: "m1",
    turn_id: "t1",
    request_id: "stable-request-001",
    role: "user",
    content: "Xin chào",
    rating: null,
    created_at: "2026-12-08T00:00:00Z",
    turn_status: "failed",
    error_code: "timeout",
    error_message: "Lỗi tạm thời",
    sources: [],
    tool_calls: 0,
    model_rounds: 0,
  };
}
let wrapper: ReturnType<typeof mount>;
let chat: ReturnType<typeof useChat>;
beforeEach(() => {
  // Node 26 có Web Storage riêng; test chỉ cần Storage của môi trường DOM.
  const values = new Map<string, string>();
  Object.defineProperty(window, 'localStorage', {configurable: true, value: {
    getItem: (key: string) => values.get(key) ?? null,
    setItem: (key: string, value: string) => values.set(key, value),
    removeItem: (key: string) => values.delete(key),
    clear: () => values.clear(),
  }});
  vi.resetAllMocks();
  wrapper = mount(
    defineComponent({
      setup() {
        chat = useChat();
        return () => null;
      },
    }),
  );
  vi.mocked(api.conversations).mockResolvedValue({ items: [], total: 0 });
});
afterEach(() => wrapper.unmount());
describe("Trạng thái hội thoại", () => {
  it("response cũ không ghi đè hội thoại mới chọn", async () => {
    const old = deferred<ConversationDetail>();
    vi.mocked(api.conversation).mockImplementation((id) =>
      id === "old" ? old.promise : Promise.resolve(detail("new")),
    );
    const oldSelection = chat.select("old");
    await chat.select("new");
    old.resolve(detail("old"));
    await oldSelection;
    expect(chat.active.value?.id).toBe("new");
  });
  it("hoàn tất gửi ở A không thay nội dung B đang mở", async () => {
    vi.mocked(api.conversation).mockImplementation((id) =>
      Promise.resolve(detail(id)),
    );
    await chat.select("A");
    const sending = deferred<SendResult>();
    vi.mocked(api.send).mockReturnValue(sending.promise);
    const task = chat.send("Nội dung ở A", "demo");
    await chat.select("B");
    sending.resolve({} as SendResult);
    await task;
    expect(chat.active.value?.id).toBe("B");
    expect(chat.active.value?.messages).toHaveLength(0);
  });
  it("chặn hai lần bấm gửi đồng thời trong một hội thoại", async () => {
    vi.mocked(api.conversation).mockResolvedValue(detail("A"));
    await chat.select("A");
    const pending = deferred<SendResult>();
    vi.mocked(api.send).mockReturnValue(pending.promise);
    const first = chat.send("Một yêu cầu", "demo");
    expect(await chat.send("Một yêu cầu", "demo")).toBe(false);
    expect(api.send).toHaveBeenCalledTimes(1);
    pending.resolve({} as SendResult);
    await first;
  });
  it("retry giữ lại request_id cũ", async () => {
    vi.mocked(api.conversation).mockResolvedValue(detail("A"));
    await chat.select("A");
    vi.mocked(api.send).mockResolvedValue({} as SendResult);
    const failed = message();
    await chat.send(failed.content, "demo", failed);
    expect(api.send).toHaveBeenCalledWith(
      "A",
      "Xin chào",
      "stable-request-001",
    );
  });
  it("không nhận nội dung trống hoặc vượt giới hạn", async () => {
    expect(await chat.send(" ", "demo")).toBe(false);
    expect(await chat.send("x".repeat(2001), "demo")).toBe(false);
    expect(api.send).not.toHaveBeenCalled();
  });
  it("đánh giá lỗi không đổi trạng thái thành thành công", async () => {
    vi.mocked(api.conversation).mockResolvedValue(detail("A"));
    await chat.select("A");
    vi.mocked(api.feedback).mockRejectedValue(
      new Error("Không lưu được đánh giá"),
    );
    const value = message();
    await chat.rate(value, 1);
    expect(value.rating).toBeNull();
    expect(chat.error.value).toContain("Không lưu được");
  });
});
