import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import ChatComposer from "./ChatComposer.vue";
import MessageBubble from "./MessageBubble.vue";
import type { Message } from "../types";
function composer() {
  return mount(ChatComposer, {
    props: {
      modelValue: "Xin chào",
      conversation: null,
      waiting: false,
      loading: false,
      isDemo: true,
    },
  });
}
describe("Ô nhập tin nhắn", () => {
  it("Enter gửi, Shift+Enter giữ xuống dòng", async () => {
    const wrapper = composer();
    await wrapper
      .get("textarea")
      .trigger("keydown", { key: "Enter", shiftKey: true });
    expect(wrapper.emitted("send")).toBeUndefined();
    await wrapper.get("textarea").trigger("keydown", { key: "Enter" });
    expect(wrapper.emitted("send")).toHaveLength(1);
  });
  it("không gửi khi IME đang ghép dấu", async () => {
    const wrapper = composer();
    await wrapper
      .get("textarea")
      .trigger("keydown", { key: "Enter", isComposing: true });
    expect(wrapper.emitted("send")).toBeUndefined();
  });
  it("khóa nút gửi trong lúc chờ", async () => {
    const wrapper = composer();
    await wrapper.setProps({ waiting: true });
    expect(
      wrapper.get('button[aria-label="Gửi tin nhắn"]').attributes("disabled"),
    ).toBeDefined();
  });
});
it("tin nhắn model được escape, không chèn HTML", () => {
  const value: Message = {
    id: "m",
    turn_id: "t",
    request_id: "req",
    role: "assistant",
    content: "<img src=x onerror=alert(1)>",
    rating: null,
    created_at: "2026-12-08T00:00:00Z",
    turn_status: "completed",
    error_code: null,
    error_message: null,
    sources: [],
    tool_calls: 0,
    model_rounds: 1,
  };
  const wrapper = mount(MessageBubble, {
    props: { message: value, disabled: false },
  });
  expect(wrapper.find("img").exists()).toBe(false);
  expect(wrapper.text()).toContain("<img src=x onerror=alert(1)>");
});
