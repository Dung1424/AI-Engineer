import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";

vi.mock("./services/auth", async () => {
  const { ref } = await import("vue");
  return {
    user: ref(null),
    authEpoch: ref(0),
    forgetSession: vi.fn(),
    refreshSession: vi.fn(),
    logout: vi.fn(),
  };
});
vi.mock("./services/api", () => ({
  api: { conversations: vi.fn(), store: vi.fn() },
}));
import App from "./App.vue";
import { authEpoch, user } from "./services/auth";
import { api } from "./services/api";
let wrapper: ReturnType<typeof mount>;

async function openPage(path = "/shop") {
  const page = { template: "<p>Trang cửa hàng</p>" };
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/shop", component: page, meta: { public: true } },
      { path: "/cart", component: page, meta: { public: true } },
      { path: "/orders/:code", component: page },
      { path: "/login", component: page },
      { path: "/staff", component: page },
    ],
  });
  await router.push(path);
  wrapper = mount(App, { global: { plugins: [router] } });
  await flushPromises();
  return router;
}
beforeEach(() => {
  user.value = { id: "customer-a", email: "a@may.vn", role: "customer" };
  authEpoch.value = 0;
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    value: { getItem: () => null, setItem: vi.fn() },
  });
  vi.mocked(api.conversations).mockResolvedValue({ items: [], total: 0 });
  vi.mocked(api.store).mockResolvedValue({ name: "Mây Store", policies: [] });
});
afterEach(() => wrapper?.unmount());

it("chỉ tải chat khi mở; thu gọn và chuyển trang giữ nguyên bản nháp", async () => {
  const router = await openPage();
  expect(api.conversations).not.toHaveBeenCalled();
  await wrapper.get('[aria-label="Mở chat hỗ trợ"]').trigger("click");
  await flushPromises();
  await wrapper.get("textarea").setValue("Tôi cần hỏi về đơn hàng");
  await wrapper
    .get(".widget-chat-header [aria-label='Thu gọn chat hỗ trợ']")
    .trigger("click");
  expect(wrapper.get("#may-support-widget").attributes("style")).toContain(
    "display: none",
  );
  await router.push("/cart");
  window.dispatchEvent(new Event("support-widget-open"));
  await flushPromises();
  expect(wrapper.get("#may-support-widget").isVisible()).toBe(true);
  expect((wrapper.get("textarea").element as HTMLTextAreaElement).value).toBe(
    "Tôi cần hỏi về đơn hàng",
  );
  expect(api.conversations).toHaveBeenCalledTimes(1);
  await wrapper.get("textarea").trigger("keydown", { key: "Escape" });
  expect(wrapper.get("#may-support-widget").attributes("style")).toContain(
    "display: none",
  );
});

it("link hỗ trợ đơn mở khung ngay trên trang đơn và giữ mã đơn", async () => {
  const router = await openPage(
    "/orders/MAY-1001?support=open&order_code=MAY-1001",
  );
  expect(router.currentRoute.value.path).toBe("/orders/MAY-1001");
  expect(wrapper.get("#may-support-widget").isVisible()).toBe(true);
  expect(wrapper.get(".order-action-notice").text()).toContain("MAY-1001");
});

it("khách chưa đăng nhập thấy lời mời đăng nhập, không gọi API hội thoại", async () => {
  user.value = null;
  await openPage();
  await wrapper.get('[aria-label="Mở chat hỗ trợ"]').trigger("click");
  expect(wrapper.get(".widget-guest a").attributes("href")).toBe(
    "/login?returnTo=/chat",
  );
  expect(wrapper.find("textarea").exists()).toBe(false);
  expect(api.conversations).not.toHaveBeenCalled();
});

it("đổi tài khoản xóa bản nháp cũ; khu nhân viên không có khung khách", async () => {
  const router = await openPage();
  window.dispatchEvent(new Event("support-widget-open"));
  await flushPromises();
  await wrapper.get("textarea").setValue("Bản nháp riêng của A");
  user.value = { id: "customer-b", email: "b@may.vn", role: "customer" };
  authEpoch.value++;
  await flushPromises();
  expect(wrapper.find("textarea").exists()).toBe(false);
  window.dispatchEvent(new Event("support-widget-open"));
  await flushPromises();
  expect((wrapper.get("textarea").element as HTMLTextAreaElement).value).toBe(
    "",
  );
  user.value = { id: "staff", email: "staff@may.vn", role: "staff" };
  await router.push("/staff");
  expect(wrapper.find(".support-widget").exists()).toBe(false);
});
