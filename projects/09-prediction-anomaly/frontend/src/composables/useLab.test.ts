import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { mount, type VueWrapper } from "@vue/test-utils";
import { defineComponent } from "vue";
import { api, ApiError } from "../services/api";
import {
  dataset,
  features,
  prediction,
  rows,
  run,
  workspace,
} from "../testFixtures";
import { useLab } from "./useLab";
vi.mock("../services/api", async (original) => {
  const actual = await original<typeof import("../services/api")>();
  return {
    ...actual,
    api: {
      workspace: vi.fn(),
      dataset: vi.fn(),
      run: vi.fn(),
      rows: vi.fn(),
      train: vi.fn(),
      predict: vi.fn(),
      batchPredict: vi.fn(),
      brief: vi.fn(),
      review: vi.fn(),
    },
  };
});
let wrapper: VueWrapper;
function harness() {
  let state!: ReturnType<typeof useLab>;
  wrapper = mount(
    defineComponent({
      setup() {
        state = useLab();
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
  vi.mocked(api.run).mockResolvedValue(run());
  vi.mocked(api.rows).mockResolvedValue(rows());
});
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
});
it("Nạp đầu vào bằng bản sao, không sửa row nguồn hoặc gửi target", async () => {
  const state = harness();
  await state.load();
  state.useRow(rows().rows[0]!);
  state.predictionForm.value.active_users = 2000;
  expect(state.rows.value?.rows[0]?.features.active_users).toBe(1700);
  expect(state.predictionDirty.value).toBe(true);
  vi.mocked(api.predict).mockResolvedValue({
    prediction: prediction(),
    duplicate: false,
  });
  await state.makePrediction();
  const sent = vi.mocked(api.predict).mock.calls[0]![2];
  expect(sent).not.toHaveProperty("actual");
  expect(sent).not.toHaveProperty("incident");
  expect(state.prediction.value?.result.artifact_hash).toBe("sha");
});
it("Huấn luyện retry giữ request ID khi chưa có ACK", async () => {
  vi.mocked(api.dataset).mockResolvedValue(dataset([]));
  vi.mocked(api.train)
    .mockRejectedValueOnce(new ApiError("Mất mạng", "network_error"))
    .mockResolvedValue({ run_id: "new", duplicate: true });
  vi.mocked(api.run).mockResolvedValue(run("new", "queued"));
  const state = harness();
  await state.load();
  await state.startTraining();
  const key = state.pendingTrain.value?.key;
  expect(key).toHaveLength(32);
  await state.retryTraining();
  expect(vi.mocked(api.train).mock.calls[1]?.[1]).toBe(key);
  expect(state.pendingTrain.value).toBe(null);
});
it("Dự đoán retry giữ đúng key và đầu vào", async () => {
  vi.mocked(api.predict)
    .mockRejectedValueOnce(new ApiError("Mất ACK", "network_error"))
    .mockResolvedValue({ prediction: prediction(), duplicate: true });
  const state = harness();
  await state.load();
  await state.makePrediction();
  const key = state.pendingPrediction.value?.key;
  await state.retryPrediction();
  expect(vi.mocked(api.predict).mock.calls[1]?.[1]).toBe(key);
  expect(vi.mocked(api.predict).mock.calls[1]?.[2]).toEqual(features);
  expect(state.pendingPrediction.value).toBe(null);
});
it("Có ACK rồi GET lỗi thì không giữ POST để gửi trùng", async () => {
  vi.mocked(api.predict).mockResolvedValue({
    prediction: prediction(),
    duplicate: false,
  });
  const state = harness();
  await state.load();
  vi.mocked(api.run).mockRejectedValueOnce(
    new ApiError("Lỗi đọc", "network_error"),
  );
  await state.makePrediction();
  expect(state.pendingPrediction.value).toBe(null);
  expect(state.prediction.value?.id).toBe("prediction-1");
  await state.retryPrediction();
  expect(api.predict).toHaveBeenCalledTimes(1);
});
it("Polling chạy khi active, dừng sau ready", async () => {
  vi.mocked(api.dataset)
    .mockResolvedValueOnce(dataset([run("run-1", "running")]))
    .mockResolvedValue(dataset([run()]));
  vi.mocked(api.run)
    .mockResolvedValueOnce(run("run-1", "running"))
    .mockResolvedValue(run());
  const state = harness();
  await state.load();
  await vi.advanceTimersByTimeAsync(1000);
  expect(state.ready.value).toBe(true);
  expect(state.rows.value?.run_id).toBe("run-1");
  await vi.advanceTimersByTimeAsync(10000);
  expect(api.dataset).toHaveBeenCalledTimes(2);
});
it("Huấn luyện mới hoàn tất không tự đổi model cũ người dùng đã chọn", async () => {
  vi.mocked(api.dataset).mockResolvedValue(
    dataset([run("new", "running"), run("old")]),
  );
  vi.mocked(api.run).mockImplementation(async (id) =>
    run(id, id === "new" ? "running" : "ready"),
  );
  vi.mocked(api.rows).mockImplementation(async (id) => rows(id));
  const state = harness();
  await state.load();
  await state.selectRun("old");
  vi.mocked(api.dataset).mockResolvedValue(dataset([run("new"), run("old")]));
  await vi.advanceTimersByTimeAsync(1000);
  expect(state.run.value?.id).toBe("old");
  expect(state.rows.value?.run_id).toBe("old");
});
it("Rows từ poll cũ không ghi đè model vừa mở", async () => {
  let resolveRows!: (value: ReturnType<typeof rows>) => void;
  vi.mocked(api.dataset)
    .mockResolvedValueOnce(dataset([run("new", "running"), run("old")]))
    .mockResolvedValue(dataset([run("new"), run("old")]));
  vi.mocked(api.run)
    .mockResolvedValueOnce(run("new", "running"))
    .mockResolvedValueOnce(run("new"))
    .mockResolvedValue(run("old"));
  vi.mocked(api.rows)
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveRows = resolve;
        }),
    )
    .mockResolvedValue(rows("old"));
  const state = harness();
  await state.load();
  await vi.advanceTimersByTimeAsync(1000);
  await state.selectRun("old");
  resolveRows(rows("new"));
  await Promise.resolve();
  expect(state.run.value?.id).toBe("old");
  expect(state.rows.value?.run_id).toBe("old");
});
it("Đổi phiên bản khi poll đang đọc vẫn theo dõi job nền đến hết", async () => {
  let resolveRun!: (value: ReturnType<typeof run>) => void;
  vi.mocked(api.dataset).mockResolvedValue(
    dataset([run("new", "running"), run("old")]),
  );
  vi.mocked(api.run)
    .mockResolvedValueOnce(run("new", "running"))
    .mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveRun = resolve;
        }),
    )
    .mockResolvedValue(run("old"));
  vi.mocked(api.rows).mockResolvedValue(rows("old"));
  const state = harness();
  await state.load();
  await vi.advanceTimersByTimeAsync(1000);
  await state.selectRun("old");
  resolveRun(run("new", "running"));
  await Promise.resolve();
  vi.mocked(api.dataset).mockResolvedValue(dataset([run("new"), run("old")]));
  await vi.advanceTimersByTimeAsync(1000);
  expect(api.dataset).toHaveBeenCalledTimes(3);
  expect(state.activeRun.value).toBeUndefined();
  expect(state.run.value?.id).toBe("old");
  expect(state.rows.value?.run_id).toBe("old");
});
it("Review CAS lỗi giữ ghi chú và record gốc", async () => {
  const state = harness();
  await state.load();
  state.beginReview(rows().rows[0]!);
  state.reviewText.value = "Cần đối chiếu log của giờ này.";
  vi.mocked(api.review).mockRejectedValue(
    new ApiError("Đã đổi", "revision_conflict", 409),
  );
  expect(await state.saveReview()).toBe(false);
  expect(state.reviewText.value).toBe("Cần đối chiếu log của giờ này.");
  expect(state.reviewRow.value?.record).toBe(579);
  expect(state.reviewDirty.value).toBe(true);
});
