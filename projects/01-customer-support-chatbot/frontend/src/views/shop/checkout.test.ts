import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
vi.mock("../../services/auth", async () => {
  const { ref } = await import("vue");
  return {
    user: ref({ id: "a", email: "a@example.com", role: "customer" }),
    logout: vi.fn(),
  };
});
import { ApiError } from "../../services/api";
import { commerce, type Product } from "../../services/commerce";
import { useCart } from "../../composables/useCart";
import CheckoutView from "./CheckoutView.vue";
const product: Product = {
  id: "one",
  name: "Túi",
  description: "",
  image_url: "",
  price_vnd: 289000,
  revision: 1,
  active: true,
};
beforeEach(() => {
  useCart().clear();
  useCart().add(product);
});
afterEach(() => vi.restoreAllMocks());
async function setup() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/checkout", component: CheckoutView },
      { path: "/orders/:code", component: { template: "<p>Đơn hàng</p>" } },
    ],
  });
  await router.push("/checkout");
  const wrapper = mount(CheckoutView, { global: { plugins: [router] } });
  const inputs = wrapper.findAll('input:not([type="radio"])');
  await inputs[0]!.setValue("Nguyễn An");
  await inputs[1]!.setValue("0901234567");
  await wrapper.get("textarea").setValue("12 Đường Hoa, Hà Nội");
  return { wrapper, router };
}
it("lỗi mạng giữ cùng mã yêu cầu và khóa sửa đơn cho đến khi nhận kết quả", async () => {
  const checkout = vi
    .spyOn(commerce, "checkout")
    .mockRejectedValueOnce(new ApiError("Mất mạng", "network_error"))
    .mockResolvedValueOnce({ code: "MAY-1003" } as never);
  const { wrapper, router } = await setup();
  try {
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(useCart().pending.value).not.toBeNull();
    expect(wrapper.get("fieldset").attributes("disabled")).toBeDefined();
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(checkout.mock.calls[0]![0]).toEqual(checkout.mock.calls[1]![0]);
    expect(router.currentRoute.value.path).toBe("/orders/MAY-1003");
    expect(useCart().count.value).toBe(0);
  } finally {
    wrapper.unmount();
  }
});
it("giá đổi yêu cầu cập nhật giỏ và xác nhận lại", async () => {
  vi.spyOn(commerce, "checkout").mockRejectedValue(
    new ApiError("Giá đã đổi", "price_changed"),
  );
  const { wrapper } = await setup();
  try {
    await wrapper.get("form").trigger("submit");
    await flushPromises();
    expect(wrapper.text()).toContain("Cập nhật giỏ hàng");
    expect(useCart().pending.value).toBeNull();
    expect(
      wrapper.get("button.primary-button").attributes("disabled"),
    ).toBeDefined();
    expect(wrapper.get("fieldset").attributes("disabled")).toBeUndefined();
  } finally {
    wrapper.unmount();
  }
});
