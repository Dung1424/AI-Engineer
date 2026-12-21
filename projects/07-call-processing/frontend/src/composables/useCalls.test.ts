import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import { mount, type VueWrapper } from "@vue/test-utils";
import { api, ApiError } from "../services/api";
import { detail, job, report, workspace } from "../testFixtures";
import { useCalls } from "./useCalls";
vi.mock("../services/api", async (original) => {
  const actual = await original<typeof import("../services/api")>();
  return {
    ...actual,
    api: {
      workspace: vi.fn(),
      detail: vi.fn(),
      job: vi.fn(),
      edit: vi.fn(),
      review: vi.fn(),
      snapshot: vi.fn(),
      report: vi.fn(),
      upload: vi.fn(),
    },
  };
});
let wrapper: VueWrapper;
function harness() {
  let state!: ReturnType<typeof useCalls>;
  wrapper = mount(
    defineComponent({
      setup() {
        state = useCalls();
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
  vi.mocked(api.detail).mockResolvedValue(detail());
});
afterEach(() => {
  wrapper?.unmount();
  vi.useRealTimers();
});
describe("Trạng thái bản chép và báo cáo", () => {
  it("Sửa bản reactive bằng bản sao, giữ câu chữ khi server báo revision conflict", async () => {
    const state = harness();
    await state.load();
    state.startEdit();
    state.draftSegments.value[0]!.text = "Nội dung đã sửa.";
    expect(state.current.value?.transcript?.segments[0]?.text).toBe(
      "Nội dung nguồn v1.",
    );
    vi.mocked(api.edit).mockRejectedValue(
      new ApiError("Bản ghi đã đổi", "revision_conflict", 409),
    );
    expect(await state.saveEdit()).toBe(false);
    expect(state.editing.value).toBe(true);
    expect(state.draftSegments.value[0]?.text).toBe("Nội dung đã sửa.");
    expect(state.dirty.value).toBe(true);
  });
  it("Lưu nguồn mới bỏ ghi chú hiện hành và kết thúc sửa", async () => {
    const first = detail();
    first.report = report();
    vi.mocked(api.detail).mockResolvedValue(first);
    vi.mocked(api.edit).mockResolvedValue(detail("first", 2));
    const state = harness();
    await state.load();
    state.startEdit();
    state.draftSegments.value[0]!.text = "Nội dung nguồn v2.";
    expect(await state.saveEdit()).toBe(true);
    expect(state.editing.value).toBe(false);
    expect(state.report.value).toBe(null);
    expect(state.transcript.value?.version).toBe(2);
  });
  it("Lịch sử dùng đúng nguồn, không lấy report hiện tại khi snapshot thiếu report", async () => {
    const latest = detail("first", 2);
    latest.report = report(2);
    vi.mocked(api.detail).mockResolvedValue(latest);
    vi.mocked(api.snapshot).mockResolvedValue({
      call: latest,
      transcript: detail().transcript!,
      report: null,
    });
    const state = harness();
    await state.load();
    await state.openSnapshot(1);
    expect(state.transcript.value?.version).toBe(1);
    expect(state.report.value).toBe(null);
    expect(state.locked.value).toBe(true);
    state.returnCurrent();
    expect(state.report.value?.transcript_version).toBe(2);
  });
  it("Mở báo cáo lịch sử bằng endpoint gắn đúng nguồn và khóa sửa", async () => {
    vi.mocked(api.report).mockResolvedValue({
      call: detail(),
      transcript: detail().transcript!,
      report: report(),
    });
    const state = harness();
    await state.load();
    await state.openSnapshot(undefined, "report-1");
    expect(api.report).toHaveBeenCalledWith("first", "report-1");
    expect(state.tab.value).toBe("notes");
    expect(state.locked.value).toBe(true);
  });
  it("Giữ ghi chú đối chiếu khi CAS thất bại", async () => {
    const first = detail();
    first.report = report();
    vi.mocked(api.detail).mockResolvedValue(first);
    const state = harness();
    await state.load();
    state.reviewNote.value = "Đã nghe lại, cần sửa từ.";
    vi.mocked(api.review).mockRejectedValue(
      new ApiError("Nguồn đã đổi", "revision_conflict", 409),
    );
    expect(await state.saveReview()).toBe(false);
    expect(state.reviewNote.value).toBe("Đã nghe lại, cần sửa từ.");
    expect(state.reviewDirty.value).toBe(true);
  });
});
describe("Tác vụ và polling", () => {
  it("Chỉ poll khi có job active, dừng sau hoàn tất", async () => {
    const running = detail();
    running.jobs = [{ ...job }];
    const done = detail();
    done.jobs = [{ ...job, status: "succeeded" }];
    done.report = report();
    vi.mocked(api.detail)
      .mockResolvedValueOnce(running)
      .mockResolvedValue(done);
    const state = harness();
    await state.load();
    await vi.advanceTimersByTimeAsync(1000);
    expect(state.report.value?.id).toBe("report-1");
    await vi.advanceTimersByTimeAsync(10000);
    expect(api.detail).toHaveBeenCalledTimes(2);
  });
  it("Phản hồi poll cũ không ghi đè bản ghi vừa chọn", async () => {
    const running = detail();
    running.jobs = [{ ...job }];
    let resolveOld!: (value: ReturnType<typeof detail>) => void;
    vi.mocked(api.detail)
      .mockResolvedValueOnce(running)
      .mockImplementationOnce(
        () =>
          new Promise((resolve) => {
            resolveOld = resolve;
          }),
      )
      .mockResolvedValue(detail("second"));
    const state = harness();
    await state.load();
    await vi.advanceTimersByTimeAsync(1000);
    await state.select("second");
    resolveOld(detail());
    await Promise.resolve();
    expect(state.current.value?.id).toBe("second");
  });
  it("Retry sau mất mạng dùng lại đúng request_id", async () => {
    vi.mocked(api.job)
      .mockRejectedValueOnce(new ApiError("Mất kết nối", "network_error"))
      .mockResolvedValue({ job_id: "job-1", duplicate: true });
    const state = harness();
    await state.load();
    await state.startJob("summarize");
    const saved = state.pendingJob.value?.input.request_id;
    expect(saved).toHaveLength(32);
    expect(state.processBlocked.value).toBe(true);
    await state.retryJob();
    expect(vi.mocked(api.job).mock.calls[1]?.[1].request_id).toBe(saved);
    expect(state.pendingJob.value).toBe(null);
  });
  it("Đã nhận ACK rồi GET lỗi thì không giữ lệnh để gửi trùng", async () => {
    vi.mocked(api.job).mockResolvedValue({ job_id: "job-1", duplicate: false });
    const state = harness();
    await state.load();
    vi.mocked(api.detail).mockRejectedValueOnce(
      new ApiError("Lỗi đọc trạng thái", "network_error"),
    );
    await state.startJob("summarize");
    expect(state.pendingJob.value).toBe(null);
    await state.retryJob();
    expect(api.job).toHaveBeenCalledTimes(1);
  });
});

describe("Tự xử lý sau khi tải lên", () => {
  it("Tiếp tục poll khi chưa có job active cho tới khi báo cáo xuất hiện", async () => {
    vi.mocked(api.upload).mockResolvedValue({
      call: detail().id ? ({ id: "first" } as never) : ({} as never),
      duplicate: false,
      auto_started: true,
    });
    const done = detail();
    done.report = report();
    vi.mocked(api.detail)
      .mockResolvedValueOnce(detail())
      .mockResolvedValueOnce(detail())
      .mockResolvedValue(done);
    const state = harness();
    await state.upload("Cuộc gọi mới", new File(["x"], "a.wav"));
    expect(state.report.value).toBe(null);
    await vi.advanceTimersByTimeAsync(1000);
    await vi.advanceTimersByTimeAsync(1000);
    expect(state.report.value?.id).toBe("report-1");
    await vi.advanceTimersByTimeAsync(5000);
    expect(api.detail).toHaveBeenCalledTimes(3);
  });
});

describe("Tự động phân tích lại sau khi hiệu chỉnh bản chép", () => {
  it("Bắt đầu poll ngay khi API edit trả về job đang chạy và cập nhật báo cáo mới", async () => {
    const editedWithJob = detail("first", 2);
    editedWithJob.jobs = [{ ...job, status: "running" }];
    const analyzed = detail("first", 2);
    analyzed.jobs = [{ ...job, status: "succeeded" }];
    analyzed.report = report(2);

    vi.mocked(api.edit).mockResolvedValue(editedWithJob);
    vi.mocked(api.detail)
      .mockResolvedValueOnce(detail("first", 1))
      .mockResolvedValue(analyzed);

    const state = harness();
    await state.load();
    state.startEdit();
    state.draftSegments.value[0]!.text = "Nội dung vừa hiệu chỉnh.";
    expect(await state.saveEdit()).toBe(true);
    expect(state.activeJob.value?.status).toBe("running");

    await vi.advanceTimersByTimeAsync(1000);
    expect(state.report.value?.transcript_version).toBe(2);
    expect(state.activeJob.value).toBeUndefined();
  });
});
