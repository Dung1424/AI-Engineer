import { mount, flushPromises } from "@vue/test-utils";
import { defineComponent } from "vue";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { DocumentDetail, Evidence, Workspace } from "../types";
import { api, ApiError } from "../services/api";
import { sourceParts } from "../services/evidence";
import { useDocuments } from "../composables/useDocuments";
import SourcePanel from "./SourcePanel.vue";
import FieldEditor from "./FieldEditor.vue";
import UploadDialog from "./UploadDialog.vue";

vi.mock("../services/api", async (original) => {
  const actual = await original<typeof import("../services/api")>();
  return {
    ...actual,
    api: {
      workspace: vi.fn(),
      document: vi.fn(),
      sample: vi.fn(),
      upload: vi.fn(),
      review: vi.fn(),
      approve: vi.fn(),
      reject: vi.fn(),
      remove: vi.fn(),
    },
  };
});
const evidence: Evidence = {
  page: 1,
  start: 3,
  end: 6,
  quote: "ABC",
  ocr_score: null,
};
const fixture: DocumentDetail = {
  id: "example-id",
  name: "invoice.txt",
  kind: "invoice",
  status: "needs_review",
  revision: 1,
  created_at: "2026-12-08T00:00:00Z",
  updated_at: "2026-12-08T00:00:00Z",
  field_count: 1,
  reviewed_count: 0,
  error_count: 0,
  engine: "text / labels-v1",
  fields: [
    {
      key: "invoice_number",
      label: "Số hóa đơn",
      required: true,
      value: "ABC",
      suggested_value: "ABC",
      normalized: "ABC",
      reviewed: false,
      evidence: [evidence],
    },
  ],
  pages: [{ number: 1, text: "📄: ABC", method: "text", lines: [] }],
  checks: [],
  events: [],
};
const workspace: Workspace = {
  documents: [fixture],
  ocr_enabled: false,
  limits: { max_file_mib: 4, max_pdf_pages: 10 },
  scope: "anonymous_local_session",
};
const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.resetAllMocks();
});
function setupStore() {
  let store: ReturnType<typeof useDocuments>;
  wrappers.push(
    mount(
      defineComponent({
        setup() {
          store = useDocuments();
          return () => null;
        },
      }),
    ),
  );
  vi.mocked(api.workspace).mockResolvedValue(structuredClone(workspace));
  vi.mocked(api.document).mockResolvedValue(structuredClone(fixture));
  return store!;
}
describe("Đối chiếu dữ liệu với nguồn", () => {
  it("tô sáng đúng ký tự khi văn bản có emoji, không render HTML từ nguồn", () => {
    expect(sourceParts("📄: ABC", evidence)).toEqual({
      before: "📄: ",
      highlight: "ABC",
      after: "",
    });
    expect(sourceParts("📄: XYZ", evidence).highlight).toBe("");
    const document = structuredClone(fixture);
    document.pages[0]!.text = "<script>alert(1)</script>\nABC";
    const wrapper = mount(SourcePanel, { props: { document } });
    wrappers.push(wrapper);
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.text()).toContain("<script>alert(1)</script>");
  });
  it("bấm nguồn đổi đúng trang và tô sáng đoạn đã chọn", async () => {
    const document = structuredClone(fixture);
    document.pages.push({
      number: 2,
      text: "Giá trị: 500",
      method: "text",
      lines: [],
    });
    const wrapper = mount(SourcePanel, { props: { document } });
    wrappers.push(wrapper);
    await wrapper.setProps({
      evidence: { page: 2, start: 9, end: 12, quote: "500", ocr_score: null },
    });
    expect(wrapper.get("mark").text()).toBe("500");
    expect(wrapper.text()).toContain("TRANG 2 / 2");
  });
  it("sửa giá trị bỏ dấu đã đối chiếu và nút nguồn phát đúng bằng chứng", async () => {
    const wrapper = mount(FieldEditor, {
      props: {
        document: fixture,
        draft: [{ key: "invoice_number", value: "ABC", reviewed: true }],
        disabled: false,
      },
    });
    wrappers.push(wrapper);
    await wrapper.get("#field-invoice_number").setValue("XYZ");
    expect(wrapper.emitted("edit")![0]).toEqual([
      0,
      { value: "XYZ", reviewed: false },
    ]);
    await wrapper.get(".source-link").trigger("click");
    expect(wrapper.emitted("source")![0]).toEqual([evidence]);
  });
  it("xung đột revision giữ nguyên bản nháp, không tự ghi đè bằng bản server", async () => {
    const store = setupStore();
    await store.refresh();
    store.draft.value[0]!.value = "Bản đang viết";
    vi.mocked(api.review).mockRejectedValue(
      new ApiError("Tài liệu đã có bản mới", "revision_conflict"),
    );
    await store.save();
    expect(store.conflict.value).toBe(true);
    expect(store.draft.value[0]!.value).toBe("Bản đang viết");
    expect(store.current.value!.revision).toBe(1);
  });
  it("chặn xác nhận khi chưa lưu và mở lại quyền xác nhận sau lưu thành công", async () => {
    const store = setupStore();
    await store.refresh();
    store.draft.value[0]!.reviewed = true;
    expect(store.dirty.value).toBe(true);
    expect(store.canApprove.value).toBe(false);
    await store.approve();
    expect(api.approve).not.toHaveBeenCalled();
    const saved = structuredClone(fixture);
    saved.fields[0]!.reviewed = true;
    saved.revision = 2;
    vi.mocked(api.review).mockResolvedValue(saved);
    await store.save();
    expect(store.dirty.value).toBe(false);
    expect(store.canApprove.value).toBe(true);
  });
  it("không cho chuyển tài liệu khi bỏ xác nhận rời bản nháp", async () => {
    const store = setupStore();
    await store.refresh();
    store.draft.value[0]!.value = "Chưa lưu";
    vi.stubGlobal(
      "confirm",
      vi.fn(() => false),
    );
    await store.select("another-id");
    expect(api.document).toHaveBeenCalledTimes(1);
    expect(store.current.value!.id).toBe(fixture.id);
  });
  it("hiện lỗi backend bên trong cửa sổ tải file", async () => {
    const wrapper = mount(UploadDialog, {
      props: {
        open: false,
        busy: false,
        ocrEnabled: false,
        serverError: "Trang này cần OCR",
      },
    });
    wrappers.push(wrapper);
    expect(wrapper.get('[role="alert"]').text()).toContain("cần OCR");
  });
  it("hiển thị khung bounding box OCR trên ảnh gốc khi bật chế độ Ảnh & khung", async () => {
    const imageDoc = structuredClone(fixture);
    imageDoc.name = "scan.png";
    imageDoc.pages[0] = {
      number: 1,
      text: "Số hóa đơn: ABC",
      method: "paddleocr",
      width: 800,
      height: 1000,
      lines: [
        { text: "Số hóa đơn: ABC", start: 0, end: 15, score: 0.95, box: [10, 20, 200, 60] },
      ],
    };
    const wrapper = mount(SourcePanel, {
      props: {
        document: imageDoc,
        evidence: { page: 1, start: 12, end: 15, quote: "ABC", ocr_score: 0.95, box: [10, 20, 200, 60] },
      },
    });
    wrappers.push(wrapper);
    const visualBtn = wrapper.findAll(".mode-chip")[1]!;
    await visualBtn.trigger("click");
    expect(wrapper.find(".bbox-svg").attributes("viewBox")).toBe("0 0 800 1000");
    expect(wrapper.find(".bbox-active").exists()).toBe(true);
  });
  it("chặn quyền phê duyệt với vai trò clerk và cho phép từ chối với reviewer", async () => {
    const store = setupStore();
    const clerkWorkspace: Workspace = {
      ...structuredClone(workspace),
      user: {
        id: "u1",
        email: "clerk@may.vn",
        name: "Clerk",
        role: "clerk",
        workspace_id: "w1",
      },
    };
    const readyDoc = structuredClone(fixture);
    readyDoc.fields[0]!.reviewed = true;
    vi.mocked(api.workspace).mockResolvedValue(clerkWorkspace);
    vi.mocked(api.document).mockResolvedValue(readyDoc);
    await store.refresh();
    expect(store.canReviewDecision.value).toBe(false);
    expect(store.canApprove.value).toBe(false);

    store.workspace.value!.user!.role = "reviewer";
    expect(store.canReviewDecision.value).toBe(true);
    expect(store.canApprove.value).toBe(true);
    const rejected = { ...readyDoc, status: "rejected" as const, revision: 2, rejection_reason: "Mờ ảnh" };
    vi.mocked(api.reject).mockResolvedValue(rejected);
    await store.reject("Mờ ảnh");
    expect(store.current.value!.status).toBe("rejected");
  });
  it("cửa sổ tải file hỗ trợ chọn tự nhận diện và định dạng DOCX", () => {
    const wrapper = mount(UploadDialog, {
      props: { open: false, busy: false, ocrEnabled: false },
    });
    wrappers.push(wrapper);
    expect(wrapper.get('input[type="file"]').attributes("accept")).toContain(".docx");
    expect(wrapper.get("#document-kind").text()).toContain("Tự nhận diện");
  });
  it("xóa tài liệu từ danh sách bên trái giữ nguyên tài liệu đang mở", async () => {
    const store = setupStore();
    const docA = structuredClone(fixture);
    const docB = {
      ...structuredClone(fixture),
      id: "doc-b",
      name: "other.png",
      revision: 3,
      status: "needs_review" as const,
    };
    vi.mocked(api.workspace).mockResolvedValue({
      ...structuredClone(workspace),
      documents: [docA, docB],
    });
    vi.mocked(api.document).mockResolvedValue(docA);
    vi.mocked(api.remove).mockResolvedValue(undefined);
    vi.stubGlobal("confirm", vi.fn(() => true));

    await store.refresh();
    expect(store.current.value?.id).toBe(docA.id);

    await store.remove(docB);
    expect(api.remove).toHaveBeenCalledWith("doc-b", 3);
    expect(store.workspace.value?.documents.map((d) => d.id)).toEqual([docA.id]);
    expect(store.current.value?.id).toBe(docA.id);
  });
});
