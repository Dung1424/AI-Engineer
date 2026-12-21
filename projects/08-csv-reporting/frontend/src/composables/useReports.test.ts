import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { mount, type VueWrapper } from "@vue/test-utils";
import { defineComponent } from "vue";
import { api, ApiError } from "../services/api";
import { analysis, dataset, detail, note, workspace } from "../testFixtures";
import { useReports } from "./useReports";
vi.mock("../services/api", async (original) => {
  const actual = await original<typeof import("../services/api")>();
  return {
    ...actual,
    api: {
      workspace: vi.fn(),
      dataset: vi.fn(),
      analysis: vi.fn(),
      analyze: vi.fn(),
      ask: vi.fn(),
      note: vi.fn(),
      review: vi.fn(),
      evidence: vi.fn(),
    },
  };
});
let wrapper: VueWrapper;
function harness() {
  let state!: ReturnType<typeof useReports>;
  wrapper = mount(
    defineComponent({
      setup() {
        state = useReports();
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
  vi.mocked(api.dataset).mockResolvedValue(dataset());
  vi.mocked(api.analysis).mockResolvedValue(detail());
});
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
});
it("Cấu hình sửa không ghi đè query snapshot", async () => {
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  state.form.value.filters.push({
    column: "category",
    operator: "eq",
    value: "A",
  });
  expect(state.queryChanged.value).toBe(true);
  expect(state.analysis.value?.query.filters).toEqual([]);
  expect(state.formDirty.value).toBe(true);
});
it("Lỗi ô số giữ cấu hình và snapshot cũ", async () => {
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  state.form.value.invalid_policy = "exclude";
  vi.mocked(api.analyze).mockRejectedValue(
    new ApiError("Ô lỗi", "invalid_values", 422),
  );
  expect(await state.analyze()).toBe(false);
  expect(state.form.value.invalid_policy).toBe("exclude");
  expect(state.analysis.value?.query.invalid_policy).toBe("reject");
});
it("Nhận snapshot mới và reset dấu chưa chạy", async () => {
  vi.mocked(api.analyze).mockResolvedValue({
    analysis: analysis("a2"),
    duplicate: false,
  });
  vi.mocked(api.analysis).mockResolvedValue(detail("a2"));
  const state = harness();
  await state.load();
  await state.analyze();
  expect(state.analysis.value?.id).toBe("a2");
  expect(state.formDirty.value).toBe(false);
  expect(state.tab.value).toBe("report");
});
it("Retry nhận xét giữ cùng key sau mất ACK", async () => {
  vi.mocked(api.note)
    .mockRejectedValueOnce(new ApiError("Mất mạng", "network_error"))
    .mockResolvedValue({ note: note(), duplicate: true });
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  await state.createNote();
  const key = state.pending.value?.key;
  expect(key).toHaveLength(32);
  await state.retryNote();
  expect(vi.mocked(api.note).mock.calls[1]?.[1]).toBe(key);
  expect(state.pending.value).toBe(null);
});
it("Có ACK nhưng GET lỗi thì không gửi lại POST", async () => {
  vi.mocked(api.note).mockResolvedValue({
    note: note("n1", "queued"),
    duplicate: false,
  });
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  vi.mocked(api.analysis).mockRejectedValueOnce(
    new ApiError("Đọc lỗi", "network_error"),
  );
  await state.createNote();
  expect(state.pending.value).toBe(null);
  await state.retryNote();
  expect(api.note).toHaveBeenCalledTimes(1);
});
it("Polling dừng khi nhận xét hoàn tất", async () => {
  vi.mocked(api.analysis)
    .mockResolvedValueOnce(detail("a1", [note("n1", "running")]))
    .mockResolvedValue(detail("a1", [note()]));
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  await vi.advanceTimersByTimeAsync(1000);
  expect(state.latestNote.value?.status).toBe("ready");
  await vi.advanceTimersByTimeAsync(10000);
  expect(api.analysis).toHaveBeenCalledTimes(2);
});
it("Phản hồi poll cũ không ghi đè phân tích vừa mở", async () => {
  let resolveOld!: (value: ReturnType<typeof detail>) => void;
  vi.mocked(api.analysis)
    .mockResolvedValueOnce(detail("a1", [note("n1", "running")]))
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveOld = resolve;
        }),
    )
    .mockResolvedValue(detail("a2"));
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  await vi.advanceTimersByTimeAsync(1000);
  await state.openAnalysis("a2");
  resolveOld(detail("a1", [note()]));
  await Promise.resolve();
  expect(state.analysis.value?.id).toBe("a2");
});
it("Giữ ghi chú khi review CAS lỗi và mở đúng nhận xét lịch sử", async () => {
  vi.mocked(api.analysis).mockResolvedValue(
    detail("a1", [note("new"), note("old")]),
  );
  const state = harness();
  await state.load();
  await state.openAnalysis("a1");
  state.chooseNote("old");
  expect(state.latestNote.value?.id).toBe("old");
  state.reviewText.value = "Đã kiểm nhóm A.";
  vi.mocked(api.review).mockRejectedValue(
    new ApiError("Đã đổi", "revision_conflict", 409),
  );
  expect(await state.saveReview()).toBe(false);
  expect(state.reviewText.value).toBe("Đã kiểm nhóm A.");
  expect(state.latestNote.value?.id).toBe("old");
  expect(state.reviewDirty.value).toBe(true);
});
it("Hỏi dữ liệu tiếng Việt (NL-to-Query) điền cấu hình và mở snapshot mới", async () => {
  vi.mocked(api.ask).mockResolvedValue({
    plan: {
      question: "Tổng doanh thu theo danh mục?",
      explanation: "Tính tổng amount nhóm theo category.",
      query: analysis("a3").query,
      model: "@cf/meta/llama-3.1-8b-instruct-fast",
    },
    analysis: analysis("a3"),
    duplicate: false,
  });
  vi.mocked(api.analysis).mockResolvedValue(detail("a3"));
  const state = harness();
  await state.load();
  expect(state.provider.value).toBe("cloudflare");
  expect(await state.askQuestion("Tổng doanh thu theo danh mục?")).toBe(true);
  expect(state.lastPlan.value?.explanation).toContain("Tính tổng amount");
  expect(state.analysis.value?.id).toBe("a3");
  expect(state.tab.value).toBe("report");
});
