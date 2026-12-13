import { beforeEach, expect, it, vi } from "vitest";
import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";

vi.mock("./services/api", () => ({
  authApi: { me: vi.fn(), login: vi.fn(), register: vi.fn(), logout: vi.fn() },
  bootstrapCsrf: vi.fn(),
  clearCsrf: vi.fn(),
  ApiError: class extends Error {
    constructor(
      message: string,
      public code: string,
    ) {
      super(message);
    }
  },
}));
import App from "./App.vue";
import AuthView from "./views/auth/AuthView.vue";
import { ApiError, authApi } from "./services/api";
import { authEpoch, forgetSession } from "./services/auth";

beforeEach(() => {
  vi.clearAllMocks();
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    value: { removeItem: vi.fn() },
  });
  forgetSession();
  vi.mocked(authApi.me).mockRejectedValue(
    new ApiError("Chưa đăng nhập", "authentication_required"),
  );
});

it.each(["/login", "/register"])(
  "giữ nguyên form %s khi chuyển cửa sổ để copy từng ô",
  async (path) => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: "/login", component: AuthView },
        { path: "/register", component: AuthView, props: { register: true } },
      ],
    });
    await router.push(path);
    const wrapper = mount(App, { global: { plugins: [router] } });
    try {
      const epoch = authEpoch.value;
      await wrapper.get('input[type="email"]').setValue("admin@example.com");
      window.dispatchEvent(new Event("blur"));
      window.dispatchEvent(new Event("focus"));
      await flushPromises();
      expect(
        (wrapper.get('input[type="email"]').element as HTMLInputElement).value,
      ).toBe("admin@example.com");
      expect(router.currentRoute.value.path).toBe(path);
      await wrapper
        .get('input[type="password"]')
        .setValue("test-form-password-123");
      window.dispatchEvent(new Event("focus"));
      await flushPromises();
      expect(
        (wrapper.get('input[type="email"]').element as HTMLInputElement).value,
      ).toBe("admin@example.com");
      expect(
        (wrapper.get('input[type="password"]').element as HTMLInputElement)
          .value,
      ).toBe("test-form-password-123");
      expect(authEpoch.value).toBe(epoch);
    } finally {
      wrapper.unmount();
    }
  },
);
