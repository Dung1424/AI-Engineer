import { beforeEach, expect, it, vi } from "vitest";
vi.mock("./api", () => ({
  authApi: { me: vi.fn(), login: vi.fn(), logout: vi.fn() },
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
import { ApiError, authApi, clearCsrf } from "./api";
import { authEpoch, forgetSession, refreshSession, signIn, user } from "./auth";
beforeEach(() => {
  vi.clearAllMocks();
  Object.defineProperty(window, "localStorage", {
    configurable: true,
    value: { removeItem: vi.fn() },
  });
  forgetSession();
});
it("đổi tài khoản tăng epoch để hủy view chat và dữ liệu cũ", async () => {
  const previous = authEpoch.value;
  vi.mocked(authApi.me).mockResolvedValue({
    id: "a",
    email: "a@example.com",
    role: "customer",
  });
  await refreshSession();
  expect(user.value?.id).toBe("a");
  expect(authEpoch.value).toBeGreaterThan(previous);
  forgetSession();
  expect(user.value).toBeNull();
  expect(clearCsrf).toHaveBeenCalled();
});

it("phiên đã đăng nhập hết hạn vẫn hủy dữ liệu cũ, kiểm lại khách không hủy lần nữa", async () => {
  user.value = { id: "a", email: "a@example.com", role: "customer" };
  const previous = authEpoch.value;
  vi.mocked(clearCsrf).mockClear();
  vi.mocked(authApi.me).mockRejectedValue(
    new ApiError("Hết phiên", "authentication_required"),
  );
  await refreshSession();
  expect(user.value).toBeNull();
  expect(authEpoch.value).toBe(previous + 1);
  expect(clearCsrf).toHaveBeenCalledTimes(1);
  await refreshSession();
  expect(authEpoch.value).toBe(previous + 1);
  expect(clearCsrf).toHaveBeenCalledTimes(1);
});
it("response kiểm phiên cũ không ghi đè tài khoản mới đăng nhập", async () => {
  let finish!: (value: any) => void;
  vi.mocked(authApi.me).mockReturnValue(
    new Promise((resolve) => (finish = resolve)),
  );
  const old = refreshSession();
  await Promise.resolve();
  vi.mocked(authApi.login).mockResolvedValue({
    id: "b",
    email: "b@example.com",
    role: "customer",
  });
  await signIn("b@example.com", "test-password-123");
  finish({ id: "a", email: "a@example.com", role: "customer" });
  await old;
  expect(user.value?.id).toBe("b");
});

it("hai lần kiểm phiên trả ngược thứ tự vẫn giữ lần kiểm mới nhất", async () => {
  let finish!: (value: any) => void;
  vi.mocked(authApi.me)
    .mockReturnValueOnce(new Promise((resolve) => (finish = resolve)))
    .mockResolvedValueOnce({
      id: "b",
      email: "b@example.com",
      role: "customer",
    });
  const old = refreshSession();
  await Promise.resolve();
  await refreshSession();
  finish({ id: "a", email: "a@example.com", role: "customer" });
  await old;
  expect(user.value?.id).toBe("b");
});
