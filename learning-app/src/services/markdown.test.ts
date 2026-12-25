// @vitest-environment node
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import type { Catalog } from "../types";
import { renderMarkdown, resolveContentLink } from "./markdown";
const catalog = JSON.parse(
  readFileSync(
    new URL("../../public/content/catalog.json", import.meta.url),
    "utf8",
  ),
) as Catalog;
const current =
  "02-math-for-ai/01-algebra-and-functions/lessons/01-numbers-and-ratios.md";
describe("Hiển thị nội dung gốc an toàn và nhất quán", () => {
  it("bỏ dòng chuyển bài bị lặp trên web, giữ đoạn giải thích, đáp án và code ví dụ", () => {
    const result = renderMarkdown(
      "Bạn có thể đối chiếu [đáp án](../../WORKBOOK_ANSWERS.md) sau khi thử.\n\n[Bài tiếp theo](02-variables-and-expressions.md)\n\n[Mục lục phần](../README.md) · [Bài trước](01-numbers-and-ratios.md) · [Bài tiếp](02-variables-and-expressions.md)\n\nĐọc [Bài tiếp](02-variables-and-expressions.md) để tìm hiểu thêm.\n\n```text\n[Bài tiếp](02-variables-and-expressions.md)\n```",
      current,
      catalog,
    );
    expect(result.html).not.toContain(">Bài tiếp theo</a>");
    expect(result.html).not.toContain(">Mục lục phần</a>");
    expect(result.html).not.toContain(">Bài trước</a>");
    expect(result.html).toContain(">đáp án</a>");
    expect(result.html).toContain("<p>Đọc <a");
    expect(result.html).toContain(
      "[Bài tiếp](02-variables-and-expressions.md)",
    );
  });
  it("chỉ gom điều hướng trong các chặng có thanh chuyển bài, giữ đường dẫn lỗi để đối chiếu", () => {
    const result = renderMarkdown(
      "[Bài tiếp](../02-math-for-ai/01-algebra-and-functions/lessons/01-numbers-and-ratios.md)",
      "docs/AI_MODELS_GUIDE.md",
      catalog,
    );
    expect(result.html).toContain(">Bài tiếp</a>");
    expect(
      renderMarkdown("[Bài tiếp](missing.md)", current, catalog).html,
    ).toContain("unavailable-link");
  });
  it("không còn các dòng Bài trước/Bài tiếp độc lập trong toàn bộ 186 bài", () => {
    const root = new URL("../../../", import.meta.url);
    for (const course of catalog.courses) {
      for (const path of course.lessonPaths) {
        const source = readFileSync(new URL(path, root), "utf8");
        const html = renderMarkdown(source, path, catalog).html;
        expect(html, path).not.toContain(">Bài trước</a>");
        expect(html, path).not.toContain(">Bài tiếp</a>");
        expect(html, path).not.toMatch(/>Bài tiếp theo [^<]+<\/a>/);
      }
    }
  });
  it("mở trình soạn thảo đúng ví dụ và giữ lệnh Terminal ở dạng hướng dẫn", () => {
    const html = renderMarkdown(
      "```python\nprint(42)\n```\n\n```bash\npython example.py\n```\n\n```sql\nSELECT 42;\n```",
      current,
      catalog,
    ).html;
    expect((html.match(/data-run-code=/g) ?? []).length).toBe(2);
    expect(html).toContain('data-run-language="python"');
    expect(html).toContain('data-run-language="sql"');
    expect(html).not.toContain('data-run-language="bash"');
  });
  it("chuyển liên kết tương đối sang trình đọc và giữ liên kết ngoài tách biệt", () => {
    expect(
      resolveContentLink(current, "../../WORKBOOK_ANSWERS.md", catalog),
    ).toMatchObject({
      href: "/read/02-math-for-ai/WORKBOOK_ANSWERS.md",
      internal: true,
    });
    expect(
      resolveContentLink(current, "https://vuejs.org", catalog),
    ).toMatchObject({ external: true });
    expect(
      resolveContentLink(current, "javascript:alert(1)", catalog).href,
    ).toBeNull();
  });
  it("không thực thi raw HTML hay script trong code fence", () => {
    const html = renderMarkdown(
      "# Tên bài\n\n<script>alert(1)</script>\n\n```html\n<img src=x onerror=alert(1)>\n```",
      current,
      catalog,
    ).html;
    expect(html).not.toContain("<script>");
    expect(html).not.toContain("<img src=x");
    expect(html).toContain("&lt;script&gt;");
  });
  it("hiện toán inline và block; không lấy nhầm token đầu tiên", () => {
    const html = renderMarkdown(
      "Trước $x^2$ và sau $y+1$.\n\n$$\n\\sum_{i=1}^{3}i=6\n$$",
      current,
      catalog,
    ).html;
    expect((html.match(/class="katex"/g) ?? []).length).toBe(3);
    expect(html).toContain("math-block");
    expect(html).toContain('encoding="application/x-tex"');
  });
  it("tạo mục lục và ID duy nhất, bỏ H1 lặp với tiêu đề trang", () => {
    const rendered = renderMarkdown(
      "# Tên bài\n\n## Tự làm\n\nĐầu.\n\n## Tự làm\n\nSau.",
      current,
      catalog,
    );
    expect(rendered.headings.map((heading) => heading.id)).toEqual([
      "h-tu-lam",
      "h-tu-lam-1",
    ]);
    expect(rendered.html).not.toContain("<h1");
  });
  it("giữ được ảnh gốc, nội dung sơ đồ và bảng Markdown", () => {
    const source =
      "![Ảnh](../../figures/activation-functions.png)\n\n```mermaid\nflowchart TD\n A-->B\n```\n\n| A | B |\n|---|---|\n| 1 | 2 |";
    const result = renderMarkdown(
      source,
      "04-deep-learning/01-neurons-and-networks/lessons/03-activation-functions.md",
      catalog,
    );
    expect(result.html).toContain(
      "/content/files/04-deep-learning/figures/activation-functions.png",
    );
    expect(result.html).toContain("mermaid-source");
    expect(result.html).toContain("<table>");
  });
  it("tự động thu gọn khối Đáp án ngắn vào details để ôn tập chủ động", () => {
    const source =
      "## Tự kiểm tra\n\n**01.01A.** Câu hỏi mẫu?\n\n**Đáp án ngắn:**\n\n- **01.01A:** Trả lời mẫu.\n\n## Tiếp theo\n\nĐoạn kết.";
    const result = renderMarkdown(source, current, catalog);
    expect(result.html).toContain('<details class="answer-spoiler">');
    expect(result.html).toContain("Hiện đáp án gợi ý");
    expect(result.html).toContain("Trả lời mẫu.");
    expect(result.html).toContain("Đoạn kết.");
    expect(
      result.html.indexOf("</details>"),
    ).toBeLessThan(result.html.indexOf("Đoạn kết."));
  });
});
