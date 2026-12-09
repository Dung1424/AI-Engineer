import { afterEach, expect, it, vi } from "vitest";
import { api, ApiError } from "./api";
afterEach(() => vi.unstubAllGlobals());
it("Gửi quyết định với cookie và hash, không tự thêm quyền khác", async () => {
  const fetch = vi
    .fn()
    .mockResolvedValue(
      new Response(JSON.stringify({ run_id: "r", duplicate: false }), {
        status: 202,
      }),
    );
  vi.stubGlobal("fetch", fetch);
  const body = {
    request_id: "a".repeat(32),
    proposal_hash: "b".repeat(64),
    decision: "approve" as const,
  };
  await api.decide("r", body);
  expect(fetch.mock.calls[0]![0]).toBe("/api/runs/r/decision");
  expect(fetch.mock.calls[0]![1].credentials).toBe("same-origin");
  expect(JSON.parse(fetch.mock.calls[0]![1].body)).toEqual(body);
});
it("Phân biệt lỗi HTTP để không retry mù lỗi xung đột", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        new Response(
          JSON.stringify({
            error: { code: "proposal_changed", message: "Đề xuất cũ" },
          }),
          { status: 409 },
        ),
      ),
  );
  await expect(api.workspace()).rejects.toMatchObject({
    code: "proposal_changed",
    status: 409,
  });
});
