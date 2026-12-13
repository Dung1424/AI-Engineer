import { afterEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { commerce, type ManagedPolicy } from "../../services/commerce";
import ProductsView from "./ProductsView.vue";
import PoliciesView from "./PoliciesView.vue";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});
it("admin lưu sản phẩm với dữ liệu nhập và cập nhật danh sách", async () => {
  vi.spyOn(commerce, "products").mockResolvedValue({ items: [], total: 0 });
  const save = vi.spyOn(commerce, "saveProduct").mockResolvedValue({} as never);
  const wrapper = mount(ProductsView);
  try {
    await flushPromises();
    await wrapper.get("button.primary-button").trigger("click");
    const inputs = wrapper.findAll("input");
    await inputs[0]!.setValue("Sổ tay nhỏ");
    await wrapper.get("textarea").setValue("Giấy kem, bìa vải");
    await inputs[1]!.setValue(129000);
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(save).toHaveBeenCalledWith(
      {
        name: "Sổ tay nhỏ",
        description: "Giấy kem, bìa vải",
        image_url: "",
        price_vnd: 129000,
        active: true,
      },
      undefined,
    );
    expect(wrapper.text()).toContain("Đã lưu sản phẩm");
  } finally {
    wrapper.unmount();
  }
});
it("công bố chính sách cần xác nhận, dùng đúng phiên bản đang hiển thị", async () => {
  const policy: ManagedPolicy = {
    code: "returns",
    revision: 3,
    published_revision: 1,
    history: [
      {
        id: "new",
        number: 2,
        title: "Đổi trả",
        sections: [{ id: "overview", title: "Thời hạn", content: "14 ngày" }],
        created_at: "2026-12-11T00:00:00Z",
      },
    ],
  };
  vi.spyOn(commerce, "policies").mockResolvedValue({ items: [policy] });
  const publish = vi.spyOn(commerce, "publish").mockResolvedValue(policy);
  const confirm = vi.fn(() => false);
  vi.stubGlobal("confirm", confirm);
  const wrapper = mount(PoliciesView);
  try {
    await flushPromises();
    await wrapper.get("button.outline-button").trigger("click");
    expect(publish).not.toHaveBeenCalled();
    confirm.mockReturnValue(true);
    await wrapper.get("button.outline-button").trigger("click");
    await flushPromises();
    expect(publish).toHaveBeenCalledWith(policy, 2);
    expect(wrapper.text()).toContain("Đã công bố");
  } finally {
    wrapper.unmount();
  }
});
