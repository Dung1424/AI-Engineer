import { mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import AssetDialog from "./AssetDialog.vue";

beforeEach(() => {
  vi.spyOn(HTMLDialogElement.prototype, "showModal").mockImplementation(
    function (this: HTMLDialogElement) {
      this.open = true;
    },
  );
  vi.spyOn(HTMLDialogElement.prototype, "close").mockImplementation(function (
    this: HTMLDialogElement,
  ) {
    this.open = false;
  });
  vi.stubGlobal(
    "confirm",
    vi.fn(() => false),
  );
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
const props = () => ({
  open: false,
  kind: "text" as const,
  asset: null,
  busy: false,
  add: vi.fn().mockResolvedValue(false),
  remove: vi.fn(),
  error: "",
});
describe("Nhập tài nguyên", () => {
  it("giữ nội dung nếu lưu thất bại và hiện lỗi ngay trong dialog", async () => {
    const options = props();
    const wrapper = mount(AssetDialog, { props: options });
    await wrapper.setProps({ open: true });
    await wrapper.get('input[maxlength="120"]').setValue("Tài liệu mới");
    await wrapper.get("textarea").setValue("Nội dung chưa lưu");
    await wrapper.get("form").trigger("submit");
    expect(options.add).toHaveBeenCalledOnce();
    expect(wrapper.emitted("close")).toBeUndefined();
    expect((wrapper.get("textarea").element as HTMLTextAreaElement).value).toBe(
      "Nội dung chưa lưu",
    );
    await wrapper.setProps({ error: "Thư viện đã đầy" });
    expect(wrapper.get('[role="alert"]').text()).toBe("Thư viện đã đầy");
  });
  it("không bỏ bản nháp hoặc đóng lúc đang lưu", async () => {
    const wrapper = mount(AssetDialog, { props: props() });
    await wrapper.setProps({ open: true });
    await wrapper.get('input[maxlength="120"]').setValue("Nháp");
    await wrapper.get('button[aria-label="Đóng"]').trigger("click");
    expect(confirm).toHaveBeenCalled();
    expect(wrapper.emitted("close")).toBeUndefined();
    await wrapper.setProps({ busy: true });
    await wrapper.get("dialog").trigger("cancel");
    expect(wrapper.emitted("close")).toBeUndefined();
  });
});
