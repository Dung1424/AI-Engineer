import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "../services/api";
import { useRecommendations } from "./useRecommendations";
import type { RecommendationResponse, Workspace } from "../types";

vi.mock("../services/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../services/api")>();
  return {
    ...actual,
    api: {
      workspace: vi.fn(),
      feedback: vi.fn(),
      recommendations: vi.fn(),
      retrain: vi.fn(),
      updatePolicy: vi.fn(),
    },
  };
});

const workspace: Workspace = {
  user: { id: "u1", email: "admin@may.vn", name: "Admin", role: "admin" },
  catalog: [],
  profile: { revision: 0, preferred_categories: [], states: [], history: [] },
  model: {
    ready: true,
    fingerprint: "model",
    synthetic: true,
    training_users: 72,
    training_events: 348,
    cold_items: 6,
    cutoff: "2026-02-01",
  },
};

const response: RecommendationResponse = {
  results: [],
  requested_mode: "hybrid",
  effective_mode: "popular",
  fallback_reason: "cold_start",
  active_weights: { content: 0, collaborative: 0, popular: 1 },
  diversity_lambda: 0.78,
  intra_list_diversity: 0.94,
  candidate_count: 24,
  positive_seeds: 0,
  profile_weight: 0,
  revision: 0,
  fingerprint: "model",
  duration_ms: 1,
};

beforeEach(() => {
  vi.mocked(api.workspace).mockResolvedValue(structuredClone(workspace));
  vi.mocked(api.recommendations).mockResolvedValue(structuredClone(response));
  vi.mocked(api.feedback).mockResolvedValue({ revision: 1, duplicate: false });
});
afterEach(() => vi.resetAllMocks());

describe("Điều phối hồ sơ và gợi ý", () => {
  it("tải hồ sơ trước rồi lấy gợi ý đúng revision", async () => {
    const state = useRecommendations();
    await state.load();
    expect(api.recommendations).toHaveBeenCalledWith(
      0,
      "hybrid",
      null,
      true,
      6,
      null,
    );
    expect(state.response.value?.fallback_reason).toBe("cold_start");
    expect(state.isAdmin.value).toBe(true);
  });

  it("retry lỗi mạng giữ nguyên mã và nội dung thao tác", async () => {
    const state = useRecommendations();
    await state.load();
    vi.mocked(api.feedback).mockRejectedValueOnce(
      new ApiError("Mất phản hồi", "network_error"),
    );
    await state.feedback({ action: "view", item_id: "python-basics" });
    expect(state.pending.value).not.toBeNull();
    expect(state.locked.value).toBe(true);
    const first = vi.mocked(api.feedback).mock.calls[0]![0];
    await state.feedback({ action: "view", item_id: "math-vectors" });
    expect(api.feedback).toHaveBeenCalledTimes(1);
    await state.retry();
    expect(vi.mocked(api.feedback).mock.calls[1]![0]).toEqual(first);
    expect(state.pending.value).toBeNull();
  });

  it("409 giữ thông báo và bỏ kết quả cũ, không tự ghi đè hồ sơ", async () => {
    const state = useRecommendations();
    await state.load();
    vi.mocked(api.feedback).mockRejectedValueOnce(
      new ApiError("Hồ sơ cũ", "revision_conflict", 409),
    );
    await state.feedback({
      action: "like",
      item_id: "python-basics",
      value: true,
    });
    expect(state.pending.value).toBeNull();
    expect(state.response.value).toBeNull();
    expect(state.error.value).toBe("Hồ sơ cũ");
    expect(api.feedback).toHaveBeenCalledOnce();
  });

  it("ghi thành công nhưng tải lại lỗi thì không retry ghi", async () => {
    const state = useRecommendations();
    await state.load();
    vi.mocked(api.workspace).mockRejectedValueOnce(
      new ApiError("Mất mạng khi đọc", "network_error"),
    );
    await state.feedback({ action: "view", item_id: "python-basics" });
    expect(state.pending.value).toBeNull();
    await state.retry();
    expect(api.feedback).toHaveBeenCalledOnce();
  });

  it("khóa thao tác xung đột khi đang chờ", async () => {
    const state = useRecommendations();
    await state.load();
    let finish: (value: { revision: number; duplicate: boolean }) => void;
    vi.mocked(api.feedback).mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    const pending = state.feedback({
      action: "view",
      item_id: "python-basics",
    });
    await state.feedback({
      action: "like",
      item_id: "math-vectors",
      value: true,
    });
    await state.changeMode("content");
    expect(api.feedback).toHaveBeenCalledOnce();
    expect(state.mode.value).toBe("hybrid");
    finish!({ revision: 1, duplicate: false });
    await pending;
    expect(state.busy.value).toBe("");
  });

  it("thiếu model vẫn mở catalog, không bịa gợi ý", async () => {
    const state = useRecommendations();
    vi.mocked(api.workspace).mockResolvedValue({
      ...workspace,
      model: { ...workspace.model, ready: false },
    });
    await state.load();
    expect(api.recommendations).not.toHaveBeenCalled();
    expect(state.response.value).toBeNull();
  });
});
