// @vitest-environment node
import { readFileSync, existsSync, readdirSync } from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import MarkdownIt from "markdown-it";
import type { Catalog } from "../types";
import { renderMarkdown, resolveContentLink } from "./markdown";
const root = path.resolve("."),
  repository = path.dirname(root);
const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
describe("Không bỏ sót bài hoặc đưa dữ liệu runtime vào web", () => {
  it("đủ bảy chặng và đúng 198 bài theo file thực tế", () => {
    expect(catalog.courses.map((course) => course.lessonPaths.length)).toEqual([
      7, 34, 41, 40, 32, 32, 12,
    ]);
    expect(catalog.stats.lessons).toBe(198);
    for (const course of catalog.courses) {
      const expected =
        course.number === 1
          ? readdirSync(path.join(repository, course.id))
              .filter((name) => /^0[1-9]-/.test(name))
              .map((name) => `${course.id}/${name}/README.md`)
          : course.modules.flatMap((module) => {
              const folder = path.join(
                repository,
                course.id,
                module.id,
                "lessons",
              );
              return existsSync(folder)
                ? readdirSync(folder)
                    .filter((name) => name.endsWith(".md"))
                    .map((name) => `${course.id}/${module.id}/lessons/${name}`)
                : [];
            });
      expect([...course.lessonPaths].sort()).toEqual(expected.sort());
    }
  });
  it("mọi file xuất ra giữ nguyên bytes nguồn và có đường dẫn duy nhất", () => {
    const paths = catalog.documents.map((document) => document.path);
    expect(new Set(paths).size).toBe(paths.length);
    for (const document of catalog.documents)
      expect(
        readFileSync(
          path.join(root, "public/content/files", document.path),
        ).equals(readFileSync(path.join(repository, document.path))),
        document.path,
      ).toBe(true);
  });
  it("không có node_modules, venv, cache, database, .env hoặc model", () => {
    for (const document of catalog.documents)
      expect(document.path).not.toMatch(
        /(?:^|\/)(?:node_modules|\.venv|runtime|outputs|\.npm-cache|\.torch-cache|\.env)(?:\/|$)|\.(?:sqlite3?|db|pt|pth|safetensors)$/,
      );
  });
  it("mọi liên kết file nội bộ và ảnh trong toàn bộ Markdown đều được đưa vào mục lục", () => {
    const parser = new MarkdownIt(),
      missing: string[] = [];
    for (const document of catalog.documents.filter(
      (document) => document.kind === "markdown",
    )) {
      const tokens = parser.parse(
        readFileSync("public/content/files/" + document.path, "utf8"),
        {},
      );
      for (const token of tokens)
        for (const child of token.children ?? []) {
          const href =
            child.type === "link_open"
              ? child.attrGet("href")
              : child.type === "image"
                ? child.attrGet("src")
                : null;
          if (!href || /^(https?:|mailto:|#)/.test(href)) continue;
          if (!resolveContentLink(document.path, href, catalog).href)
            missing.push(`${document.path}: ${href}`);
        }
    }
    expect(missing).toEqual([]);
  });
  it("render được toàn bộ tài liệu, công thức và code hiện có", () => {
    for (const document of catalog.documents.filter(
      (document) => document.kind === "markdown",
    )) {
      const result = renderMarkdown(
        readFileSync("public/content/files/" + document.path, "utf8"),
        document.path,
        catalog,
      );
      expect(result.html, document.path).toBeTypeOf("string");
    }
  });
});
