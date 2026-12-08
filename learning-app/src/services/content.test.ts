// @vitest-environment node
import { describe, expect, it } from "vitest";
import { normalize, readerPath, searchEntries } from "./content";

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
