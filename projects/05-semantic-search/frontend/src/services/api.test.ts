import { afterEach, describe, expect, it, vi } from "vitest";
import { api, request } from "./api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("API client", () => {
  it("gửi multipart đúng kèm tags nhưng không đặt Content-Type", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(new Response("{}", { status: 201 }));
    vi.stubGlobal("fetch", fetcher);
    await api.upload(
      "Ảnh",
      new File(["data"], "x.jpg", { type: "image/jpeg" }),
      ["thiên nhiên", "hoa"],
    );
    const [url, options] = fetcher.mock.calls[0]!;
    expect(url).toBe("/api/images/upload");
    expect(options.body).toBeInstanceOf(FormData);
    expect((options.body as FormData).get("tags")).toBe("thiên nhiên,hoa");
    expect(options.headers).toEqual({});
    expect(options.credentials).toBe("same-origin");
  });

  it("gửi tìm bằng ảnh trực tiếp tới /api/search/by-image kèm tags", async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ results: [] }), { status: 200 }),
      );
    vi.stubGlobal("fetch", fetcher);
    await api.searchByImage(
      new File(["img"], "query.jpg", { type: "image/jpeg" }),
      5,
      -1,
      ["hoa"],
    );
    const [url, options] = fetcher.mock.calls[0]!;
    expect(url).toBe("/api/search/by-image");
    expect(options.body).toBeInstanceOf(FormData);
    expect((options.body as FormData).get("top_k")).toBe("5");
    expect((options.body as FormData).get("tags")).toBe("hoa");
    expect(options.headers).toEqual({});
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
