import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api, authApi, bootstrapCsrf, clearCsrf } from "./api";
const fetchMock = vi.fn();
beforeEach(() => {
  clearCsrf();
  vi.stubGlobal("fetch", fetchMock);
  fetchMock.mockReset();
});
afterEach(() => vi.unstubAllGlobals());
function response(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}
it("hai request ghi cùng bootstrap một lần và gửi CSRF bằng header", async () => {
  fetchMock.mockImplementation(async (url: string) =>
    url.endsWith("/auth/csrf")
      ? response({ csrf_token: "preauth-csrf" })
      : response({ id: "chat" }),
  );
  await Promise.all([api.create(), api.create()]);
  expect(
    fetchMock.mock.calls.filter(([path]) => path.endsWith("/auth/csrf")),
  ).toHaveLength(1);
  for (const [, options] of fetchMock.mock.calls.filter(([path]) =>
    path.endsWith("/conversations"),
  )) {
    expect(options.headers["X-CSRF-Token"]).toBe("preauth-csrf");
    expect(options.credentials).toBe("same-origin");
    expect(JSON.parse(options.body)).toEqual({});
  }
});
it("login thay CSRF, logout dùng token mới và không lưu token vào storage", async () => {
  fetchMock.mockImplementation(async (url: string) =>
    url.endsWith("/auth/csrf")
      ? response({ csrf_token: "old" })
      : url.endsWith("/auth/login")
        ? response({ user: { id: "a" }, csrf_token: "new" })
        : new Response(null, { status: 204 }),
  );
  await authApi.login("a@example.com", "a-long-password-123");
  await authApi.logout();
  const logout = fetchMock.mock.calls.find(([path]) =>
    path.endsWith("/auth/logout"),
  )!;
  expect(logout[1].headers["X-CSRF-Token"]).toBe("new");
  expect(
    fetchMock.mock.calls
      .map(([path]) => path)
      .some((path) => path.includes("password")),
  ).toBe(false);
});
it("401 xóa phiên UI và không tự phát lại request ghi", async () => {
  fetchMock.mockImplementation(async (url: string) =>
    url.endsWith("/auth/csrf")
      ? response({ csrf_token: "old" })
      : response(
          { error: { code: "authentication_required", message: "Hết phiên" } },
          401,
        ),
  );
  const listener = vi.fn();
  window.addEventListener("support-session-expired", listener);
  try {
    await expect(api.create()).rejects.toThrow("Hết phiên");
    expect(listener).toHaveBeenCalledTimes(1);
    expect(
      fetchMock.mock.calls.filter(([path]) => path.endsWith("/conversations")),
    ).toHaveLength(1);
  } finally {
    window.removeEventListener("support-session-expired", listener);
  }
});
it("bootstrap trả muộn sau khi xóa phiên không ghi lại CSRF cũ", async () => {
  let finish!: (value: Response) => void;
  fetchMock.mockReturnValueOnce(new Promise((resolve) => (finish = resolve)));
  const old = bootstrapCsrf();
  clearCsrf();
  finish(response({ csrf_token: "stale" }));
  await old;
  fetchMock.mockImplementation(async (url: string) =>
    url.endsWith("/auth/csrf")
      ? response({ csrf_token: "current" })
      : response({ id: "chat" }),
  );
  await api.create();
  expect(fetchMock.mock.calls.at(-1)![1].headers["X-CSRF-Token"]).toBe(
    "current",
  );
});

it("401 của request tài khoản cũ không đăng xuất tài khoản mới", async () => {
  let finish!: (value: Response) => void;
  fetchMock.mockImplementation(async (url: string) => {
    if (url.endsWith("/auth/csrf")) return response({ csrf_token: "old" });
    if (url.endsWith("/auth/login"))
      return response({ user: { id: "new-user" }, csrf_token: "new" });
    return new Promise((resolve) => (finish = resolve));
  });
  await bootstrapCsrf();
  const old = api.conversations();
  await authApi.login("b@example.com", "test-password-123");
  const listener = vi.fn();
  window.addEventListener("support-session-expired", listener);
  try {
    finish(
      response(
        { error: { code: "authentication_required", message: "Hết phiên cũ" } },
        401,
      ),
    );
    await expect(old).rejects.toThrow("Hết phiên cũ");
    expect(listener).not.toHaveBeenCalled();
  } finally {
    window.removeEventListener("support-session-expired", listener);
  }
});
