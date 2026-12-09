import { mount } from "@vue/test-utils";
import { defineComponent } from "vue";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { ImageDetail, Workspace } from "../types";
import { api, ApiError } from "../services/api";
import { useImages } from "../composables/useImages";
import AnalysisPanel from "./AnalysisPanel.vue";
import ReviewForm from "./ReviewForm.vue";
import ImageInspector from "./ImageInspector.vue";
import UploadDialog from "./UploadDialog.vue";

vi.mock("../services/api", async (original) => {
  const actual = await original<typeof import("../services/api")>();
  return {
    ...actual,
    api: {
      workspace: vi.fn(),
      image: vi.fn(),
      sample: vi.fn(),
      upload: vi.fn(),
      review: vi.fn(),
      reanalyze: vi.fn(),
      remove: vi.fn(),
      snapshot: vi.fn(),
    },
  };
});
const fixture: ImageDetail = {
  id: "image-001",
  name: "flower.jpg",
  width: 640,
  height: 427,
  status: "pending",
  revision: 1,
  recommendation: "review",
  top_label: "Atisô",
  category: "",
  created_at: "2026-12-08T00:00:00Z",
  updated_at: "2026-12-08T00:00:00Z",
  reason: "",
  history: [
    {
      revision: 1,
      action: "analyzed",
      analysis_id: 1,
      created_at: "2026-12-08T00:00:00Z",
      changes: {},
    },
  ],
  analysis: {
    quality: {
      width: 640,
      height: 427,
      brightness: 66,
      contrast: 52,
      sharpness: 379,
      dark_fraction: 0.03,
      bright_fraction: 0,
    },
    classification: {
      status: "ready",
      model: "test-provider",
      fingerprint: "test-only",
      predictions: [
        {
          class_id: 944,
          label: "artichoke",
          display_label: "Atisô",
          score: 0.45,
        },
        {
          class_id: 599,
          label: "honeycomb",
          display_label: "Tổ ong",
          score: 0.32,
        },
      ],
      message: "Test model",
    },
    safety: {
      status: "not_configured",
      model: "test-provider",
      nsfw_score: null,
      message: "Chưa đánh giá nội dung",
    },
    signals: [
      {
        code: "content_not_assessed",
        level: "attention",
        label: "Chưa đánh giá nội dung nhạy cảm",
        message: "Cần người duyệt kiểm tra.",
      },
    ],
    recommendation: "review",
    policy: {
      version: "local-v1",
      min_short_side: 224,
      dark_brightness: 40,
      bright_brightness: 225,
      blur_threshold: 45,
      uncertain_top1: 0.35,
      nsfw_review_threshold: 0.6,
    },
    duration_ms: 1000,
  },
};
const workspace: Workspace = {
  images: [fixture],
  classifier: { model: "test-provider", weights_present: true },
  safety_enabled: false,
  max_images: 60,
  samples: [],
};
const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.unstubAllGlobals();
  vi.resetAllMocks();
});
async function setupStore() {
  let store: ReturnType<typeof useImages>;
  wrappers.push(
    mount(
      defineComponent({
        setup() {
          store = useImages();
          return () => null;
        },
      }),
    ),
  );
  vi.mocked(api.workspace).mockResolvedValue(structuredClone(workspace));
  vi.mocked(api.image).mockResolvedValue(structuredClone(fixture));
  await store!.refresh();
  await store!.select(fixture.id);
  return store!;
}
describe("Xem model và đưa ra quyết định duyệt ảnh", () => {
  it("hiện điểm gốc, không biến nhãn hoặc thiếu safety model thành kết luận an toàn", () => {
    const wrapper = mount(AnalysisPanel, {
      props: { analysis: fixture.analysis },
    });
    wrappers.push(wrapper);
    expect(wrapper.get(".prediction-score").text()).toContain("45.0");
    expect(wrapper.text()).toContain("Chưa đánh giá nội dung nhạy cảm");
    expect(wrapper.text()).toContain("không phải xác suất");
    expect(wrapper.text()).not.toContain("Ảnh an toàn");
  });
  it("không render HTML từ nhãn do provider trả", () => {
    const analysis = structuredClone(fixture.analysis);
    analysis.classification.predictions[0]!.display_label =
      "<img src=x onerror=alert(1)>";
    const wrapper = mount(AnalysisPanel, { props: { analysis } });
    wrappers.push(wrapper);
    expect(wrapper.find(".prediction-label img").exists()).toBe(false);
    expect(wrapper.text()).toContain("<img src=x onerror=alert(1)>");
  });
  it("form yêu cầu lý do và xác nhận đã xem ảnh; bấm chọn chỉ sửa bản nháp", async () => {
    const draft = {
      decision: "pending" as const,
      reason: "",
      category: "",
      inspected: false,
    };
    const wrapper = mount(ReviewForm, {
      props: {
        draft,
        disabled: false,
        canSave: false,
        dirty: false,
        safetyAssessed: false,
      },
    });
    wrappers.push(wrapper);
    expect(
      wrapper.get("button[type=submit]").attributes("disabled"),
    ).toBeDefined();
    expect(wrapper.text()).toContain("chưa được model đánh giá");
    await wrapper.get("input[value=approved]").setValue();
    expect(wrapper.emitted("edit")![0]).toEqual([{ decision: "approved" }]);
    await wrapper.get("#review-reason").setValue("Đã kiểm tra ảnh mẫu.");
    expect(wrapper.emitted("edit")![1]).toEqual([
      { reason: "Đã kiểm tra ảnh mẫu." },
    ]);
  });
  it("chặn lưu nếu chưa xác nhận đã xem và giữ bản nháp khi xung đột", async () => {
    const store = await setupStore();
    store.draft.value.decision = "approved";
    store.draft.value.reason = "Lý do đang viết";
    expect(store.canSave.value).toBe(false);
    await store.save();
    expect(api.review).not.toHaveBeenCalled();
    store.draft.value.inspected = true;
    vi.mocked(api.review).mockRejectedValue(
      new ApiError("Ảnh đã có bản mới", "revision_conflict"),
    );
    await store.save();
    expect(store.conflict.value).toBe(true);
    expect(store.draft.value.reason).toBe("Lý do đang viết");
    expect(store.current.value!.status).toBe("pending");
  });
  it("lưu thành công cập nhật trạng thái, danh sách và bỏ bản nháp", async () => {
    const store = await setupStore();
    Object.assign(store.draft.value, {
      decision: "approved",
      reason: "Đã tự kiểm tra nội dung.",
      category: "Hoa",
      inspected: true,
    });
    const saved = {
      ...structuredClone(fixture),
      status: "approved" as const,
      revision: 2,
      reason: "Đã tự kiểm tra nội dung.",
      category: "Hoa",
    };
    vi.mocked(api.review).mockResolvedValue(saved);
    await store.save();
    expect(store.current.value!.revision).toBe(2);
    expect(store.workspace.value!.images[0]!.status).toBe("approved");
    expect(store.dirty.value).toBe(false);
    expect(store.draft.value.inspected).toBe(false);
  });
  it("từ chối bỏ bản nháp thì không chuyển ảnh", async () => {
    const store = await setupStore();
    store.draft.value.reason = "Đang viết lý do";
    vi.stubGlobal(
      "confirm",
      vi.fn(() => false),
    );
    await store.select("another-id");
    expect(api.image).toHaveBeenCalledTimes(1);
    expect(store.current.value!.id).toBe(fixture.id);
  });
  it("phân tích lại quay về chờ duyệt, không giữ quyết định cũ trên UI", async () => {
    const store = await setupStore();
    vi.stubGlobal(
      "confirm",
      vi.fn(() => true),
    );
    const next = {
      ...structuredClone(fixture),
      revision: 2,
      status: "pending" as const,
    };
    vi.mocked(api.reanalyze).mockResolvedValue(next);
    await store.reanalyze();
    expect(store.current.value!.revision).toBe(2);
    expect(store.draft.value.decision).toBe("pending");
    expect(store.canSave.value).toBe(false);
  });
  it("tab Quyết định mở form đúng ảnh và lỗi tải file nằm trong dialog", async () => {
    const wrapper = mount(ImageInspector, {
      props: {
        image: fixture,
        draft: {
          decision: "pending",
          reason: "",
          category: "",
          inspected: false,
        },
        disabled: false,
        dirty: false,
        canSave: false,
      },
    });
    wrappers.push(wrapper);
    await wrapper.get("[role=tablist]").findAll("button")[1]!.trigger("click");
    expect(wrapper.find("#review-reason").exists()).toBe(true);
    const dialog = mount(UploadDialog, {
      props: { open: false, busy: false, serverError: "Ảnh vượt giới hạn" },
    });
    wrappers.push(dialog);
    expect(dialog.get("[role=alert]").text()).toContain("Ảnh vượt giới hạn");
  });
});
