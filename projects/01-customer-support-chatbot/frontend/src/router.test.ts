import { beforeEach, expect, it, vi } from "vitest";
import { createMemoryHistory } from "vue-router";
vi.mock("./services/auth", async () => {
  const { ref } = await import("vue");
  return {
    user: ref(null),
    initializeAuth: vi.fn(async () => {}),
    signIn: vi.fn(),
    refreshSession: vi.fn(),
    logout: vi.fn(),
  };
});
import { user } from "./services/auth";
import { buildRouter } from "./router";
beforeEach(() => {
  user.value = null;
});
it("khách chưa đăng nhập được đưa về login", async () => {
  const router = buildRouter(createMemoryHistory());
  await router.push("/chat");
  expect(router.currentRoute.value.path).toBe("/login");
});
it("khách đã đăng nhập không thấy lại form login hoặc trang nhân viên", async () => {
  user.value = { id: "a", email: "a@example.com", role: "customer" };
  const router = buildRouter(createMemoryHistory());
  await router.push("/login");
  expect(router.currentRoute.value.path).toBe("/shop");
  await router.push("/account");
  expect(router.currentRoute.value.path).toBe("/shop");
});
it("link chat cũ mở khung hỗ trợ trên cửa hàng và giữ mã đơn", async () => {
  user.value = { id: "a", email: "a@example.com", role: "customer" };
  const router = buildRouter(createMemoryHistory());
  await router.push("/chat?order_code=MAY-1001");
  expect(router.currentRoute.value.path).toBe("/shop");
  expect(router.currentRoute.value.query).toEqual({
    support: "open",
    order_code: "MAY-1001",
  });
});
it.each(["staff", "admin"] as const)(
  "vai trò %s đi đúng khu giao diện",
  async (role) => {
    user.value = { id: "a", email: "a@example.com", role };
    const router = buildRouter(createMemoryHistory());
    await router.push("/chat");
    expect(router.currentRoute.value.path).toBe(
      role === "admin" ? "/admin/products" : "/staff",
    );
  },
);

it("khách được xem cửa hàng công khai, thanh toán yêu cầu đăng nhập", async () => {
  const router = buildRouter(createMemoryHistory());
  await router.push("/shop");
  expect(router.currentRoute.value.path).toBe("/shop");
  await router.push("/checkout");
  expect(router.currentRoute.value.path).toBe("/login");
  expect(router.currentRoute.value.query.returnTo).toBe("/checkout");
});
it.each(["customer", "staff"] as const)(
  "%s không vào khu quản trị",
  async (role) => {
    user.value = { id: "a", email: "a@example.com", role };
    const router = buildRouter(createMemoryHistory());
    await router.push("/admin/orders");
    expect(router.currentRoute.value.path).toBe(
      role === "staff" ? "/staff" : "/shop",
    );
  },
);

it.each(["customer", "staff", "admin"] as const)(
  "quyền vào hộp thư của %s",
  async (role) => {
    user.value = { id: "a", email: "a@example.com", role };
    const router = buildRouter(createMemoryHistory());
    await router.push("/staff");
    expect(router.currentRoute.value.path).toBe(
      role === "customer" ? "/shop" : "/staff",
    );
  },
);
