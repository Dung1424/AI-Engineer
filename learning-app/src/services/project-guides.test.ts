// @vitest-environment node
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import type { Catalog } from "../types";
import { projectGuides } from "./project-guides";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
it("cả 12 repo đều có trang khám phá riêng, không trùng hoặc thiếu", () => {
  expect(projectGuides.map((item) => item.id).sort()).toEqual(
    catalog.projects.map((item) => item.id).sort(),
  );
  expect(new Set(projectGuides.map((item) => item.id)).size).toBe(12);
  for (const project of catalog.projects) {
    const guide = projectGuides.find((item) => item.id === project.id)!;
    expect(project.description).toBe(guide.purpose);
    expect(guide.intent.comparison.projectId).not.toBe(guide.id);
    expect(
      catalog.projects.some(
        (item) => item.id === guide.intent.comparison.projectId,
      ),
    ).toBe(true);
  }
});
it("mọi bước và lớp đều dẫn đến file thật, mở được trong app và thuộc đúng repo", () => {
  const documents = new Map(catalog.documents.map((item) => [item.path, item]));
  for (const guide of projectGuides) {
    if (guide.flowStory) {
      const indices = guide.flowStory.chapters.map(
        (chapter) => chapter.flowIndex,
      );
      expect(new Set(indices).size).toBe(indices.length);
      for (const index of indices) {
        expect(index).toBeGreaterThanOrEqual(0);
        expect(index).toBeLessThan(guide.flows.length);
      }
      for (const index of indices)
        expect(
          guide.flows[index]!.steps.every((step) => step.narrative?.length),
        ).toBe(true);
    }
    const files = [
      ...guide.flows.flatMap((flow) => flow.steps.map((step) => step.file)),
      ...guide.layers.flatMap((layer) => layer.files.map((file) => file.path)),
    ];
    for (const path of files) {
      expect(path, guide.id).toMatch(new RegExp(`^projects/${guide.id}/`));
      expect(documents.get(path)?.kind, path).toBe("code");
      expect(readFileSync("../" + path, "utf8").length, path).toBeGreaterThan(
        0,
      );
    }
  }
});
it("các dự án có luồng chuẩn bị và luồng sử dụng riêng, giữ đúng ranh giới model", () => {
  const byId = (prefix: string) =>
    projectGuides.find((item) => item.id.startsWith(prefix))!;
  expect(byId("02-").flows).toHaveLength(4);
  expect(byId("02-").flowStory?.chapters).toHaveLength(4);
  expect(byId("09-").flows).toHaveLength(2);
  expect(
    byId("10-").flows[1]!.steps.some((step) =>
      step.branch.includes("biên nhận"),
    ),
  ).toBe(true);
  expect(byId("03-").ai.training).toContain("Không có huấn luyện");
  expect(byId("10-").ai.inference).toContain("Cloudflare Workers AI");
});
