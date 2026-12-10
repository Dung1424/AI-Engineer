// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  loadCatalog,
  loadText,
  normalize,
  readerPath,
  searchEntries,
} from "./content";

describe("Tìm nội dung bằng tiếng Việt", () => {
  it("chuẩn hóa dấu và chữ đ", () =>
    expect(normalize("Đạo HÀM")).toBe("dao ham"));
  it("ưu tiên tiêu đề, đồng thời yêu cầu đủ các từ khóa", () => {
    const result = searchEntries(
      [
        {
          path: "body",
          title: "Một bài khác",
          courseId: null,
          text: "Giải thích gradient descent.",
        },
        {
          path: "title",
          title: "Gradient descent",
          courseId: null,
          text: "Một phép cập nhật.",
        },
        {
          path: "wrong",
          title: "Gradient",
          courseId: null,
          text: "Không có từ cần còn lại.",
        },
      ],
      "gradient descent",
    );
    expect(result.map((item) => item.path)).toEqual(["title", "body"]);
  });
  it("tìm được từ không dấu trong nội dung có dấu và không trả kết quả cho query trắng", () => {
    const entries = [
      {
        path: "math",
        title: "Đạo hàm",
        courseId: null,
        text: "Độ thay đổi tức thời.",
      },
    ];
    expect(searchEntries(entries, "do thay doi")[0]?.path).toBe("math");
    expect(searchEntries(entries, "  ")).toEqual([]);
  });
  it("mã hóa tên file nhưng giữ cấu trúc đường dẫn", () =>
    expect(readerPath("docs/AI Engineer Roadmap.md")).toBe(
      "/read/docs/AI%20Engineer%20Roadmap.md",
    ));
});

describe("Tải nội dung khi kết nối gặp lỗi", () => {
  it("giải thích lỗi mạng và cho tải lại cùng bài sau khi server hoạt động", async () => {
    const fetchMock = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("Failed to fetch"))
      .mockResolvedValueOnce(
        new Response("# Bài học", {
          headers: { "Content-Type": "text/plain" },
        }),
      );
    vi.stubGlobal("fetch", fetchMock);
    try {
      await expect(loadText("docs/retry-content.md")).rejects.toThrow(
        "Không kết nối được với AI Path",
      );
      await expect(loadText("docs/retry-content.md")).resolves.toBe(
        "# Bài học",
      );
      expect(fetchMock).toHaveBeenCalledTimes(2);
    } finally {
      vi.unstubAllGlobals();
    }
  });
  it("phân biệt file không tìm thấy và HTML fallback với lỗi mạng", async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("", { status: 404 }))
      .mockResolvedValueOnce(
        new Response("<!doctype html><div id='app'></div>", {
          headers: { "Content-Type": "text/html" },
        }),
      );
    vi.stubGlobal("fetch", fetchMock);
    try {
      await expect(loadText("docs/missing-content.md")).rejects.toThrow(
        "Chưa tìm thấy nội dung",
      );
      await expect(loadCatalog()).rejects.toThrow("Nội dung chưa có");
    } finally {
      vi.unstubAllGlobals();
    }
  });
  it("vẫn đọc được file HTML mã nguồn hợp lệ", async () => {
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValue(
          new Response("<h1>Mẫu HTML</h1>", {
            headers: { "Content-Type": "text/html" },
          }),
        ),
    );
    try {
      await expect(loadText("examples/index.html")).resolves.toBe(
        "<h1>Mẫu HTML</h1>",
      );
    } finally {
      vi.unstubAllGlobals();
    }
  });
});
