import { beforeEach, expect, it, vi } from "vitest";
import { nextTick } from "vue";
vi.mock("../services/auth", async () => {
  const { ref } = await import("vue");
  return { user: ref(null) };
});
vi.mock("../services/commerce", () => ({ commerce: { product: vi.fn() } }));
import { user } from "../services/auth";
import { commerce, type Product } from "../services/commerce";
import { useCart } from "./useCart";
const product: Product = {
  id: "one",
  name: "Túi",
  description: "",
  image_url: "",
  price_vnd: 289000,
  revision: 1,
  active: true,
};
beforeEach(async () => {
  user.value = null;
  await nextTick();
  useCart().clear();
  vi.clearAllMocks();
});
it("giữ giỏ khách vãng lai khi đăng nhập để thanh toán, xóa khi đăng xuất", async () => {
  const cart = useCart();
  cart.add(product);
  user.value = { id: "a", email: "a@example.com", role: "customer" };
  await nextTick();
  expect(cart.count.value).toBe(1);
  expect(cart.total.value).toBe(319000);
  user.value = null;
  await nextTick();
  expect(cart.count.value).toBe(0);
});
it("đổi số lượng tính lại tiền và ngưỡng miễn phí giao hàng", () => {
  const cart = useCart();
  cart.add(product);
  cart.quantity(product.id, 2);
  expect(cart.total.value).toBe(578000);
  expect(cart.shipping.value).toBe(0);
  cart.quantity(product.id, -1);
  expect(cart.count.value).toBe(1);
  cart.quantity(product.id, 500);
  expect(cart.count.value).toBe(99);
});
it("refresh giá trả muộn không khôi phục giỏ tài khoản cũ", async () => {
  user.value = { id: "a", email: "a@example.com", role: "customer" };
  await nextTick();
  const cart = useCart();
  cart.add(product);
  let finish!: (value: Product) => void;
  vi.mocked(commerce.product).mockReturnValue(
    new Promise((resolve) => {
      finish = resolve;
    }),
  );
  const pending = cart.refresh();
  user.value = { id: "b", email: "b@example.com", role: "customer" };
  await nextTick();
  finish(product);
  await pending;
  expect(cart.count.value).toBe(0);
});
