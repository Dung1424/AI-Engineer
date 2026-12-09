import { afterEach, describe, expect, it, vi } from "vitest";
import { api, request } from "./api";
afterEach(() => vi.unstubAllGlobals());
describe("API client", () => {
  it("gửi multipart đúng và không tự đặt Content-Type mất boundary", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(new Response("{}", { status: 201 }));
    vi.stubGlobal("fetch", fetcher);
    await api.upload(
      "Ảnh",
      new File(["data"], "x.jpg", { type: "image/jpeg" }),
    );
    const [, options] = fetcher.mock.calls[0]!;
    expect(options.body).toBeInstanceOf(FormData);
    expect(options.headers).toEqual({});
    expect(options.credentials).toBe("same-origin");
  });
  it("đọc thông báo nghiệp vụ và xử lý DELETE không có body trả về", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response(
            JSON.stringify({
              error: { message: "Chỉ mục cũ", code: "index_stale" },
            }),
            { status: 409 },
          ),
        ),
    );
    await expect(request("/search", "POST", {})).rejects.toMatchObject({
      message: "Chỉ mục cũ",
      code: "index_stale",
    });
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response(null, { status: 204 })),
    );
    await expect(api.remove("a", 1)).resolves.toBeUndefined();
  });
});
