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
      escalateVision: vi.fn(),
      retryJob: vi.fn(),
      remove: vi.fn(),
      snapshot: vi.fn(),
      updatePolicy: vi.fn(),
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
  business_group: "Thiên nhiên & Thực vật",
  summary_vi: "Một bông hoa cúc màu cam nhạt.",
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
    safety: {
      status: "not_configured",
      model: "test-provider",
      nsfw_score: null,
      message: "Chưa đánh giá nội dung",
    },
    vision: {
      status: "ready",
      model: "@cf/meta/llama-4-scout-17b-16e-instruct",
      summary_vi: "Một bông hoa cúc màu cam nhạt.",
      business_category: "Thiên nhiên & Thực vật",
      safety_risk: "low",
      flags: [],
      reasoning_vi: "Không có dấu hiệu vi phạm.",
      message: "Phân tích từ Cloudflare Vision.",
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
      version: "local-v3",
      min_short_side: 224,
      dark_brightness: 40,
      bright_brightness: 225,
      blur_threshold: 45,
      nsfw_review_threshold: 0.6,
      phash_max_distance: 8,
    },
    duration_ms: 1000,
  },
};
const workspace: Workspace = {
  images: [fixture],
  local_checks: { dhash_enabled: true, qr_enabled: true },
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
  it("hiện tóm tắt Vision AI, cảnh báo và không biến tín hiệu thành kết luận an toàn tuyệt đối", () => {
    const wrapper = mount(AnalysisPanel, {
      props: { analysis: fixture.analysis },
    });
    wrappers.push(wrapper);
    expect(wrapper.text()).toContain("Thiên nhiên & Thực vật");
    expect(wrapper.text()).toContain("Một bông hoa cúc màu cam nhạt.");
    expect(wrapper.text()).toContain("Chưa đánh giá nội dung nhạy cảm");
    expect(wrapper.text()).not.toContain("Ảnh an toàn");
  });
  it("không render HTML từ mô tả do provider trả", () => {
    const analysis = structuredClone(fixture.analysis);
    analysis.vision!.summary_vi = "<img src=x onerror=alert(1)>";
    const wrapper = mount(AnalysisPanel, { props: { analysis } });
    wrappers.push(wrapper);
    expect(wrapper.find(".vision-summary img").exists()).toBe(false);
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
  it("tự bật Blur Guard cho ảnh nhạy cảm/blocklist và chỉ hiện sau khi bấm xác nhận", async () => {
    const sensitive = {
      ...structuredClone(fixture),
      sensitive_blur: true,
      priority: "critical" as const,
      risk_score: 90,
    };
    const wrapper = mount(ImageInspector, {
      props: {
        image: sensitive,
        draft: {
          decision: "pending",
          reason: "",
          category: "",
          inspected: false,
        },
        disabled: false,
        dirty: false,
        canSave: false,
        canModerate: true,
        canDelete: true,
      },
    });
    wrappers.push(wrapper);
    expect(wrapper.find(".blur-guard-overlay").exists()).toBe(true);
    expect(wrapper.get(".inspector-image img").classes()).toContain(
      "is-blurred",
    );
    await wrapper.get(".reveal-btn").trigger("click");
    expect(wrapper.find(".blur-guard-overlay").exists()).toBe(false);
    expect(wrapper.get(".inspector-image img").classes()).not.toContain(
      "is-blurred",
    );
  });
  it("chặn quyền duyệt và chỉnh Policy với vai trò uploader, mở lại với admin", async () => {
    const store = await setupStore();
    store.workspace.value!.user = {
      id: "u1",
      email: "up@may.vn",
      name: "Uploader",
      role: "uploader",
      workspace_id: "w1",
    };
    expect(store.canModerate.value).toBe(false);
    expect(store.canEditPolicy.value).toBe(false);
    expect(store.canDelete({ status: "pending" })).toBe(true);
    expect(store.canDelete({ status: "approved" })).toBe(false);

    store.workspace.value!.user.role = "admin";
    expect(store.canModerate.value).toBe(true);
    expect(store.canEditPolicy.value).toBe(true);
    expect(store.canDelete({ status: "approved" })).toBe(true);
  });
  it("xóa ảnh từ danh sách giữ nguyên ảnh đang mở", async () => {
    const store = await setupStore();
    const other = { ...structuredClone(fixture), id: "image-002", name: "b.jpg", revision: 2 };
    store.workspace.value!.images = [structuredClone(fixture), other];
    vi.mocked(api.remove).mockResolvedValue(undefined);
    vi.stubGlobal("confirm", vi.fn(() => true));

    await store.remove(other);
    expect(api.remove).toHaveBeenCalledWith("image-002", 2);
    expect(store.workspace.value!.images.map((i) => i.id)).toEqual([fixture.id]);
    expect(store.current.value!.id).toBe(fixture.id);
  });
  it("hiển thị Pipeline Trace, cảnh báo mã QR an toàn và nút gọi Vision AI thủ công khi bị bỏ qua", async () => {
    const rich = structuredClone(fixture.analysis);
    rich.routing_lane = "yellow";
    rich.qr = {
      found: true,
      payloads: ["https://spam.example/<script>alert(1)</script>"],
      message: "Phát hiện 1 mã QR.",
    };
    rich.vision = {
      status: "skipped",
      model: "@cf/meta/llama-4-scout-17b-16e-instruct",
      flags: [],
      skip_reason: "cost_gated_local_confident",
      message: "Bỏ qua VLM để tiết kiệm quota.",
    };
    rich.pipeline_trace = [
      {
        stage: "stage0_blocklist",
        label: "Tầng 0 · Blocklist dHash",
        status: "passed",
        duration_ms: 2,
        detail: "Không trùng Blocklist.",
      },
      {
        stage: "stage2_vision",
        label: "Tầng 2 · Vision AI Gating",
        status: "skipped",
        duration_ms: 0,
        detail: "Bỏ qua VLM để tiết kiệm quota.",
      },
    ];
    const wrapper = mount(AnalysisPanel, {
      props: {
        analysis: rich,
        canModerate: true,
        visionConfigured: true,
        disabled: false,
      },
    });
    wrappers.push(wrapper);
    expect(wrapper.text()).toContain("PIPELINE TRACE");
    expect(wrapper.text()).toContain("Làn Vàng");
    expect(wrapper.text()).toContain("Phát hiện mã QR trong ảnh");
    expect(wrapper.find(".qr-alert-card script").exists()).toBe(false);
    expect(wrapper.find(".escalate-btn").exists()).toBe(true);
    await wrapper.get(".escalate-btn").trigger("click");
    expect(wrapper.emitted("escalateVision")).toHaveLength(1);
  });
});
