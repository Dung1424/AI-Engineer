import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { mount, type VueWrapper } from "@vue/test-utils";
import { defineComponent } from "vue";
import { api, ApiError } from "../services/api";
import { run, workspace } from "../testFixtures";
import { useWorkspace } from "./useWorkspace";
vi.mock("../services/api", async (original) => ({
  ...(await original<typeof import("../services/api")>()),
  api: {
    workspace: vi.fn(),
    reset: vi.fn(),
    createTicket: vi.fn(),
    provider: vi.fn(),
    run: vi.fn(),
    start: vi.fn(),
    decide: vi.fn(),
    retry: vi.fn(),
  },
}));
let wrapper: VueWrapper;
function harness() {
  let state!: ReturnType<typeof useWorkspace>;
  wrapper = mount(
    defineComponent({
      setup() {
        state = useWorkspace();
        return () => null;
      },
    }),
  );
  return state;
}
beforeEach(() => {
  vi.resetAllMocks();
  vi.useFakeTimers();
  vi.mocked(api.workspace).mockResolvedValue(workspace());
  vi.mocked(api.provider).mockResolvedValue({
    provider: "demo",
    model: "",
    available: false,
    engine: "ticket-graph-v2",
    tools_count: 7,
    message: "Chưa có model",
  });
  vi.mocked(api.run).mockResolvedValue(run());
});
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
});
it("Mất ACK start thì giữ đúng mã và mục tiêu để xác nhận lại", async () => {
  const state = harness();
  await state.load();
  state.goal.value = "Mục tiêu cần giữ nguyên khi mất kết nối.";
  vi.mocked(api.start)
    .mockRejectedValueOnce(new ApiError("Mất ACK"))
    .mockResolvedValue({ run_id: "run-1", duplicate: true });
  await state.start();
  const body = vi.mocked(api.start).mock.calls[0]![0];
  expect(state.pending.value?.kind).toBe("start");
  await state.confirmPending();
  expect(vi.mocked(api.start).mock.calls[1]![0]).toEqual(body);
  expect(state.pending.value).toBeNull();
  expect(state.run.value?.id).toBe("run-1");
});
it("Duyệt gắn đúng run/hash, mất ACK không tạo quyết định mới", async () => {
  const state = harness();
  await state.load();
  await state.selectRun("run-1");
  vi.mocked(api.decide)
    .mockRejectedValueOnce(new ApiError("Mất ACK"))
    .mockResolvedValue({ run_id: "run-1", duplicate: true });
  await state.decide("approve");
  const [id, body] = vi.mocked(api.decide).mock.calls[0]!;
  expect(body.proposal_hash).toBe("a".repeat(64));
  expect(id).toBe("run-1");
  await state.confirmPending();
  expect(vi.mocked(api.decide).mock.calls[1]).toEqual([id, body]);
});
it("Đã nhận ACK rồi GET lỗi thì không gửi lại POST", async () => {
  const state = harness();
  await state.load();
  vi.mocked(api.start).mockResolvedValue({ run_id: "new", duplicate: false });
  vi.mocked(api.run).mockRejectedValueOnce(new ApiError("GET lỗi"));
  await state.start();
  expect(state.pending.value).toBeNull();
  await state.confirmPending();
  expect(api.start).toHaveBeenCalledTimes(1);
});
it("Xung đột duyệt giữ kết quả đang xem và hiển thị lỗi", async () => {
  const state = harness();
  await state.load();
  await state.selectRun("run-1");
  vi.mocked(api.decide).mockRejectedValue(
    new ApiError("Đề xuất đã cũ", "proposal_changed", 409),
  );
  await state.decide("approve");
  expect(state.pending.value).toBeNull();
  expect(state.error.value).toBe("Đề xuất đã cũ");
  expect(state.run.value?.proposal_hash).toBe("a".repeat(64));
});
it("Poll dừng ở bước chờ duyệt và không tự thực hiện quyết định", async () => {
  const state = harness();
  await state.load();
  vi.mocked(api.run)
    .mockResolvedValueOnce(run("run-1", "running"))
    .mockResolvedValue(run());
  await state.selectRun("run-1");
  await vi.advanceTimersByTimeAsync(1000);
  expect(state.tab.value).toBe("proposal");
  expect(state.run.value?.status).toBe("awaiting_review");
  await vi.advanceTimersByTimeAsync(10000);
  expect(api.run).toHaveBeenCalledTimes(2);
  expect(api.decide).not.toHaveBeenCalled();
});
it("Phản hồi poll cũ không ghi đè lần chạy vừa chọn", async () => {
  let resolve!: (value: ReturnType<typeof run>) => void;
  const state = harness();
  await state.load();
  vi.mocked(api.run)
    .mockResolvedValueOnce(run("old", "running"))
    .mockImplementationOnce(
      () =>
        new Promise((r) => {
          resolve = r;
        }),
    )
    .mockResolvedValue(run("new"));
  await state.selectRun("old");
  await vi.advanceTimersByTimeAsync(1000);
  await state.selectRun("new");
  resolve(run("old", "completed"));
  await Promise.resolve();
  expect(state.run.value?.id).toBe("new");
});
it("Không chuyển ticket khi yêu cầu chưa rõ kết quả", async () => {
  const state = harness();
  await state.load();
  vi.mocked(api.start).mockRejectedValue(new ApiError("Chưa có phản hồi"));
  await state.start();
  expect(await state.selectTicket("TK-1002")).toBe(false);
  expect(state.ticketId.value).toBe("TK-1001");
});
