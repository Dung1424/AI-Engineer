// @vitest-environment node
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import type { Catalog } from "../types";
import { QUIZ_BANK } from "./quiz-bank";
import { INTERVIEW_BANK } from "./interview-bank";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
const docPaths = new Set(catalog.documents.map((doc) => doc.path));

describe("Ngân hàng câu hỏi thi trắc nghiệm, tự luận và phỏng vấn AI Engineer", () => {
  it("đủ cả 3 dạng câu hỏi (chọn 1, chọn nhiều, viết tay) và có đáp án hợp lệ", () => {
    const singles = QUIZ_BANK.filter((q) => q.type === "single");
    const multis = QUIZ_BANK.filter((q) => q.type === "multi");
    const writtens = QUIZ_BANK.filter((q) => q.type === "written");
    expect(QUIZ_BANK.length).toBeGreaterThanOrEqual(105);
    expect(singles.length).toBeGreaterThanOrEqual(65);
    expect(multis.length).toBeGreaterThanOrEqual(20);
    expect(writtens.length).toBeGreaterThanOrEqual(15);

    const ids = new Set<string>();
    for (const q of QUIZ_BANK) {
      expect(ids.has(q.id), q.id).toBe(false);
      ids.add(q.id);
      expect(q.prompt, q.id).not.toContain("**");
      expect(docPaths.has(q.sourcePath), `${q.id}: ${q.sourcePath}`).toBe(true);
      if (q.type === "single") {
        expect(q.options?.length, q.id).toBe(4);
        expect(q.correctKeys?.length, q.id).toBe(1);
      } else if (q.type === "multi") {
        expect(q.options?.length, q.id).toBe(4);
        expect((q.correctKeys?.length ?? 0) >= 2, q.id).toBe(true);
      } else {
        expect(q.sampleAnswer?.length ?? 0, q.id).toBeGreaterThan(30);
        expect(q.rubric?.length ?? 0, q.id).toBeGreaterThanOrEqual(2);
      }
    }
  });

  it("toàn bộ câu hỏi phỏng vấn có cấu trúc đầy đủ và link nội bộ tồn tại trong mục lục", () => {
    expect(INTERVIEW_BANK.length).toBeGreaterThanOrEqual(45);
    const ids = new Set<string>();
    for (const item of INTERVIEW_BANK) {
      expect(ids.has(item.id), item.id).toBe(false);
      ids.add(item.id);
      expect(item.question, item.id).not.toContain("**");
      expect(item.answerStructure.length, item.id).toBeGreaterThanOrEqual(2);
      expect(item.redFlags.length, item.id).toBeGreaterThanOrEqual(1);
      for (const link of item.relatedLinks) {
        expect(docPaths.has(link.path), `${item.id}: ${link.path}`).toBe(true);
      }
    }
  });
});
