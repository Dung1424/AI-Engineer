import { expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
vi.mock("./services/auth", async () => {
  const { ref } = await import("vue");
  return {
    user: ref(null),
    authEpoch: ref(0),
    forgetSession: vi.fn(),
    refreshSession: vi.fn(),
  };
});
import App from "./App.vue";
import { refreshSession, user } from "./services/auth";

it("trở lại tab sau khi đăng nhập ở tab khác chuyển từ login sang cửa hàng", async () => {
  user.value = null;
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/login", component: { template: "<p>Đăng nhập</p>" } },
      {
        path: "/shop",
        component: { template: "<p>Cửa hàng</p>" },
        meta: { public: true },
      },
    ],
  });
  await router.push("/login");
  const wrapper = mount(App, { global: { plugins: [router] } });
  try {
    vi.mocked(refreshSession).mockImplementation(async () => {
      user.value = { id: "a", email: "a@example.com", role: "customer" };
    });
    window.dispatchEvent(new Event("focus"));
    await flushPromises();
    expect(router.currentRoute.value.path).toBe("/shop");
    expect(wrapper.text()).toContain("Cửa hàng");
  } finally {
    wrapper.unmount();
  }
});

it("focus không kéo admin đang sửa sản phẩm về trang tài khoản", async () => {
  user.value = { id: "admin", email: "admin@example.com", role: "admin" };
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      {
        path: "/admin/products",
        component: { template: '<input value="Bản nháp sản phẩm" />' },
        meta: { role: "admin" },
      },
      { path: "/account", component: { template: "<p>Tài khoản</p>" } },
    ],
  });
  await router.push("/admin/products");
  vi.mocked(refreshSession).mockResolvedValue();
  const wrapper = mount(App, { global: { plugins: [router] } });
  try {
    window.dispatchEvent(new Event("focus"));
    await flushPromises();
    expect(router.currentRoute.value.path).toBe("/admin/products");
    expect((wrapper.get("input").element as HTMLInputElement).value).toBe(
      "Bản nháp sản phẩm",
    );
  } finally {
    wrapper.unmount();
  }
});
