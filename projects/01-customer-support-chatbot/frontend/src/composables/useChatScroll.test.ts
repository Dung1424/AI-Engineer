import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { mount } from "@vue/test-utils";
import { defineComponent, h, nextTick, ref } from "vue";
import { useChatScroll } from "./useChatScroll";

let wrapper: ReturnType<typeof mount>;
let element: HTMLElement;
let contentHeight: number;
const thread = ref({ id: "a", messages: ["Tin đầu tiên"] });
const pending = ref(false);
const visible = ref(true);
let scrollTo: ReturnType<typeof vi.fn>;

beforeEach(async () => {
  contentHeight = 1000;
  thread.value = { id: "a", messages: ["Tin đầu tiên"] };
  pending.value = false;
  visible.value = true;
  wrapper = mount(
    defineComponent({
      setup() {
        const container = ref<HTMLElement>();
        const { onScroll } = useChatScroll(
          container,
          () => thread.value.id,
          () => thread.value.messages.length,
          () => pending.value,
          () => visible.value,
        );
        return () =>
          h(
            "section",
            { ref: container, onScroll },
            thread.value.messages.join("\n"),
          );
      },
    }),
  );
  element = wrapper.element as HTMLElement;
  Object.defineProperties(element, {
    scrollHeight: { configurable: true, get: () => contentHeight },
    clientHeight: { configurable: true, get: () => 200 },
  });
  scrollTo = vi.fn((options: ScrollToOptions) => {
    element.scrollTop = Math.max(
      0,
      Math.min(
        contentHeight - element.clientHeight,
        options.top ?? element.scrollTop,
      ),
    );
  });
  Object.defineProperty(element, "scrollTo", {
    configurable: true,
    value: scrollTo,
  });
  await nextTick();
});

afterEach(() => wrapper.unmount());

async function scrollToPosition(top: number) {
  element.scrollTop = top;
  await wrapper.trigger("scroll");
  scrollTo.mockClear();
}

async function receiveMessage() {
  contentHeight += 100;
  thread.value.messages.push("Tin mới");
  await nextTick();
}

it("mở hội thoại lần đầu hiển thị cuối lịch sử", () => {
  expect(element.scrollTop).toBe(800);
});

it("polling cùng số tin không kéo người đang đọc lên đầu xuống cuối", async () => {
  await scrollToPosition(100);
  for (let i = 0; i < 3; i++) {
    thread.value = { ...thread.value, messages: [...thread.value.messages] };
    await nextTick();
  }
  expect(element.scrollTop).toBe(100);
  expect(scrollTo).not.toHaveBeenCalled();
});

it("có tin mới vẫn giữ vị trí đang đọc lịch sử", async () => {
  await scrollToPosition(100);
  await receiveMessage();
  expect(element.scrollTop).toBe(100);
  expect(scrollTo).not.toHaveBeenCalled();
});

it("đang ở cuối tự theo tin mới", async () => {
  await scrollToPosition(800);
  await receiveMessage();
  expect(element.scrollTop).toBe(900);
});

it("cuộn lên dừng theo tin mới, cuộn về cuối thì theo lại", async () => {
  await scrollToPosition(100);
  await receiveMessage();
  expect(element.scrollTop).toBe(100);
  await scrollToPosition(900);
  await receiveMessage();
  expect(element.scrollTop).toBe(1000);
});

it("bot đổi trạng thái xử lý không giành vị trí đang đọc", async () => {
  await scrollToPosition(100);
  pending.value = true;
  await nextTick();
  pending.value = false;
  await nextTick();
  expect(element.scrollTop).toBe(100);
  expect(scrollTo).not.toHaveBeenCalled();
});

it("chuyển hội thoại có cùng số tin vẫn mở ở cuối lịch sử mới", async () => {
  await scrollToPosition(100);
  thread.value = { id: "b", messages: ["Lịch sử hội thoại khác"] };
  await nextTick();
  expect(element.scrollTop).toBe(800);
});

it("thu gọn không cuộn; mở lại theo tin mới nếu trước đó đang ở cuối", async () => {
  await scrollToPosition(800);
  visible.value = false;
  await nextTick();
  await receiveMessage();
  expect(scrollTo).not.toHaveBeenCalled();
  visible.value = true;
  await nextTick();
  expect(element.scrollTop).toBe(900);
});

it("thu gọn và mở lại không kéo người đang đọc lịch sử xuống cuối", async () => {
  await scrollToPosition(100);
  visible.value = false;
  await nextTick();
  // Trình duyệt có thể phát sự kiện scroll khi khung đang bị ẩn.
  contentHeight = 0;
  await wrapper.trigger("scroll");
  contentHeight = 1000;
  await receiveMessage();
  visible.value = true;
  await nextTick();
  expect(element.scrollTop).toBe(100);
  expect(scrollTo).not.toHaveBeenCalled();
});
