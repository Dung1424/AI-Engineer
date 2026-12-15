import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { defineComponent } from "vue";
import { flushPromises, mount, type VueWrapper } from "@vue/test-utils";
import App from "./App.vue";
import { api } from "./services/api";

vi.mock("./services/api", () => ({
  api: { me: vi.fn(), login: vi.fn(), register: vi.fn(), logout: vi.fn() },
}));
const stub = defineComponent({
  props: ["user"],
  emits: ["logout"],
  template: `<main data-test="workspace">{{ user.name }}<button @click="$emit('logout')">Đăng xuất</button></main>`,
});
let wrapper: VueWrapper | undefined;
beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(api.me).mockResolvedValue({ user: null, csrf_token: "csrf" });
});
afterEach(() => wrapper?.unmount());
async function setup() {
  wrapper = mount(App, { global: { stubs: { KnowledgeWorkspace: stub } } });
  await flushPromises();
  return wrapper;
}
const user = { id: "user-1", email: "reader@example.test", name: "Người đọc" };
it("kho riêng chỉ được mount sau khi xác thực; đăng xuất gỡ toàn bộ màn kho", async () => {
  vi.mocked(api.login).mockResolvedValue({ user, csrf_token: "new" });
  vi.mocked(api.logout).mockResolvedValue({ user: null, csrf_token: "guest" });
  const view = await setup();
  expect(view.find('[data-test="workspace"]').exists()).toBe(false);
  await view.get('input[type="email"]').setValue(user.email);
  await view.get('input[type="password"]').setValue("ReaderPass1234");
  await view.get("form").trigger("submit");
  await flushPromises();
  expect(view.get('[data-test="workspace"]').text()).toContain("Người đọc");
  expect(view.find('input[type="password"]').exists()).toBe(false);
  await view.get('[data-test="workspace"] button').trigger("click");
  await flushPromises();
  expect(view.find('[data-test="workspace"]').exists()).toBe(false);
  expect(
    (view.get('input[type="password"]').element as HTMLInputElement).value,
  ).toBe("");
});
it("phiên hết hạn gỡ dữ liệu tài khoản khỏi màn hình", async () => {
  vi.mocked(api.me).mockResolvedValueOnce({ user, csrf_token: "valid" });
  const view = await setup();
  expect(view.find('[data-test="workspace"]').exists()).toBe(true);
  window.dispatchEvent(new Event("rag-session-expired"));
  await flushPromises();
  expect(view.find('[data-test="workspace"]').exists()).toBe(false);
  expect(view.text()).toContain("Chào mừng trở lại");
});
it("đăng nhập sai hiện lỗi và không mở kho", async () => {
  vi.mocked(api.login).mockRejectedValue(
    new Error("Email hoặc mật khẩu chưa đúng."),
  );
  const view = await setup();
  await view.get("form").trigger("submit");
  await flushPromises();
  expect(view.get('[role="alert"]').text()).toContain("chưa đúng");
  expect(view.find('[data-test="workspace"]').exists()).toBe(false);
});
it("mất backend có nút kết nối lại, không gửi yêu cầu đăng nhập thiếu CSRF", async () => {
  vi.mocked(api.me).mockRejectedValueOnce(
    new Error("Chưa kết nối được backend."),
  );
  const view = await setup();
  const retry = view
    .findAll("button")
    .find((button) => button.text() === "Kết nối lại")!;
  await retry.trigger("click");
  await flushPromises();
  expect(api.me).toHaveBeenCalledTimes(2);
  expect(api.login).not.toHaveBeenCalled();
});
