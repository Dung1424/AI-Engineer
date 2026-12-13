import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import { mount } from "@vue/test-utils";
import { supportApi } from "../services/support";
import { ApiError } from "../services/api";
import { useSupport } from "./useSupport";
import type { SupportDetail, Ticket } from "../types";
vi.mock("../services/support", () => ({
  supportApi: {
    list: vi.fn(),
    detail: vi.fn(),
    events: vi.fn(),
    execute: vi.fn(),
  },
}));
function ticket(id = "a", revision = 1): Ticket {
  return {
    id,
    revision,
    conversation_id: id,
    reason: "Hỗ trợ",
    status: "assigned",
    assignee_id: "staff",
    created_at: "",
    updated_at: "",
    assigned_at: null,
    closed_at: null,
  };
}
function detail(id = "a", revision = 1): SupportDetail {
  return {
    id,
    title: id,
    provider: "demo",
    status: "staff_active",
    revision,
    created_at: "",
    updated_at: "",
    messages: [],
    cursor: 0,
    ticket: ticket(id, revision),
    selected_ticket: ticket(id, revision),
  };
}
function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => (resolve = done));
  return { promise, resolve };
}
let wrapper: ReturnType<typeof mount>, support: ReturnType<typeof useSupport>;
beforeEach(() => {
  vi.resetAllMocks();
  vi.useFakeTimers();
  vi.mocked(supportApi.list).mockResolvedValue({
    items: [],
    counts: { waiting: 0, mine: 0, closed: 0 },
    next_cursor: null,
  });
  vi.mocked(supportApi.detail).mockImplementation((id) =>
    Promise.resolve(detail(id)),
  );
  vi.mocked(supportApi.events).mockImplementation((id) =>
    Promise.resolve(detail(id, 2)),
  );
  wrapper = mount(
    defineComponent({
      setup() {
        support = useSupport();
        return () => null;
      },
    }),
  );
});
afterEach(() => {
  wrapper.unmount();
  vi.useRealTimers();
});
it("response chọn ticket cũ không ghi đè ticket mới", async () => {
  const old = deferred<SupportDetail>();
  vi.mocked(supportApi.detail).mockImplementation((id) =>
    id === "old" ? old.promise : Promise.resolve(detail(id)),
  );
  const before = support.select("old");
  await support.select("new");
  old.resolve(detail("old"));
  await before;
  expect(support.detail.value?.id).toBe("new");
});
it("poll đang chờ không ghi đè ticket sau khi đổi lựa chọn", async () => {
  await support.select("a");
  const old = deferred<SupportDetail>();
  vi.mocked(supportApi.events).mockReturnValue(old.promise);
  const polling = support.poll();
  await support.select("b");
  old.resolve(detail("a"));
  await polling;
  expect(support.detail.value?.id).toBe("b");
});
it("mất kết nối khi gửi giữ nguyên payload và request ID để retry", async () => {
  await support.select("a");
  vi.mocked(supportApi.execute)
    .mockRejectedValueOnce(new ApiError("Mất mạng", "network_error"))
    .mockResolvedValueOnce(ticket("a", 2));
  expect(await support.act("messages", "Nội dung giữ lại")).toBe(false);
  const command = support.pending.value;
  expect(command?.payload.content).toBe("Nội dung giữ lại");
  expect(await support.retry()).toBe(true);
  expect(supportApi.execute).toHaveBeenNthCalledWith(2, command);
  expect(support.pending.value).toBeNull();
});
it("revision conflict tải lại mà không tự gửi với revision mới", async () => {
  await support.select("a");
  vi.mocked(supportApi.execute).mockRejectedValue(
    new ApiError("Dữ liệu đổi", "revision_conflict"),
  );
  expect(await support.act("messages", "Giữ bản nháp")).toBe(false);
  expect(support.pending.value).toBeNull();
  expect(supportApi.execute).toHaveBeenCalledTimes(1);
  expect(support.detail.value?.selected_ticket.revision).toBe(2);
});
it("chặn bấm gửi hai lần trong khi thao tác còn chạy", async () => {
  await support.select("a");
  const pending = deferred<Ticket>();
  vi.mocked(supportApi.execute).mockReturnValue(pending.promise);
  const first = support.act("messages", "Một tin");
  expect(await support.act("messages", "Một tin")).toBe(false);
  pending.resolve(ticket("a", 2));
  await first;
  expect(supportApi.execute).toHaveBeenCalledTimes(1);
});
it("poll báo mất kết nối rồi tự phục hồi", async () => {
  vi.mocked(supportApi.list).mockRejectedValueOnce(new Error("Mất mạng"));
  await support.poll();
  expect(support.connection.value).toContain("Mất mạng");
  await support.poll();
  expect(support.connection.value).toBe("");
});

it("đóng hội thoại bỏ response tải ticket đến muộn", async () => {
  const old = deferred<SupportDetail>();
  vi.mocked(supportApi.detail).mockReturnValue(old.promise);
  const selecting = support.select("a");
  support.clearSelection();
  old.resolve(detail("a"));
  await selecting;
  expect(support.selectedId.value).toBeNull();
  expect(support.detail.value).toBeNull();
  expect(support.loading.value).toBe(false);
});

it("đóng hội thoại bỏ response polling đến muộn", async () => {
  await support.select("a");
  const old = deferred<SupportDetail>();
  vi.mocked(supportApi.events).mockReturnValue(old.promise);
  const polling = support.poll();
  support.clearSelection();
  old.resolve(detail("a"));
  await polling;
  expect(support.detail.value).toBeNull();
});

it("replay thao tác cũ không làm lùi ticket đã kết thúc", async () => {
  await support.select("a");
  const pending = deferred<Ticket>();
  vi.mocked(supportApi.execute).mockReturnValue(pending.promise);
  const sending = support.act("messages", "Đã ghi trước khi mất mạng");
  support.detail.value!.selected_ticket = {
    ...ticket("a", 4),
    status: "resolved",
  };
  vi.mocked(supportApi.events).mockRejectedValue(new Error("Mất mạng"));
  pending.resolve(ticket("a", 2));
  expect(await sending).toBe(true);
  expect(support.detail.value?.selected_ticket.status).toBe("resolved");
  expect(support.detail.value?.selected_ticket.revision).toBe(4);
});
