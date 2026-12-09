import { afterEach, expect, it, vi } from "vitest";
import { api, ApiError } from "./api";
afterEach(() => vi.unstubAllGlobals());
it("Gửi multipart đúng và xử lý DELETE 204 không parse JSON", async () => {
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ call: { id: "x" }, duplicate: false }), {
        status: 201,
      }),
    )
    .mockResolvedValueOnce(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetcher);
  await api.upload("Bản ghi mẫu", new File(["wav"], "audio.wav"));
  const [, options] = fetcher.mock.calls[0]!;
  expect(options.body).toBeInstanceOf(FormData);
  expect(options.headers).not.toHaveProperty("Content-Type");
  expect(options.body.get("title")).toBe("Bản ghi mẫu");
  await expect(api.remove("x", 1)).resolves.toBeUndefined();
});
it("Giữ mã lỗi và HTTP status để phân biệt retry", async () => {
  vi.stubGlobal(
    "fetch",
    vi
      .fn()
      .mockResolvedValue(
        new Response(
          JSON.stringify({
            error: { code: "revision_conflict", message: "Nguồn đã thay đổi" },
          }),
          { status: 409 },
        ),
      ),
  );
  await expect(api.detail("x")).rejects.toMatchObject({
    code: "revision_conflict",
    status: 409,
  });
  expect(ApiError.prototype).toBeInstanceOf(Error);
});
