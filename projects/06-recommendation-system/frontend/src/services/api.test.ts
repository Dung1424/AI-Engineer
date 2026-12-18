import { afterEach, describe, expect, it, vi } from "vitest";
import { request, setCsrfToken } from "./api";

afterEach(() => {
  setCsrfToken("");
  vi.unstubAllGlobals();
});

describe("API client", () => {
  it("gửi cookie theo cùng origin, kèm X-CSRF-Token và giữ mã yêu cầu trong JSON", async () => {
    setCsrfToken("csrf-reco-123");
    const fetcher = vi.fn().mockResolvedValue(new Response("{}"));
    vi.stubGlobal("fetch", fetcher);
    await request("/feedback", { request_id: "same-key", action: "view" });
    const options = fetcher.mock.calls[0]![1];
    expect(options.credentials).toBe("same-origin");
    expect(options.headers["X-CSRF-Token"]).toBe("csrf-reco-123");
    expect(JSON.parse(options.body).request_id).toBe("same-key");
  });

  it("giữ status và mã lỗi để phân biệt retry không rõ kết quả với lỗi 409", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            error: { code: "revision_conflict", message: "Hồ sơ cũ" },
          }),
          { status: 409 },
        ),
      ),
    );
    await expect(request("/feedback", {})).rejects.toMatchObject({
      code: "revision_conflict",
      status: 409,
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new Error("offline")),
    );
    await expect(request("/feedback", {})).rejects.toMatchObject({
      code: "network_error",
      status: 0,
    });
  });
});
