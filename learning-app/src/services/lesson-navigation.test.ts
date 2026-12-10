// @vitest-environment node
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import type { Catalog } from "../types";
import { lessonNavigation } from "./lesson-navigation";
import { readerPath } from "./content";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
const documentAt = (path: string) =>
  catalog.documents.find((document) => document.path === path)!;

it("toàn bộ 186 bài của sáu chặng chuyển đúng thứ tự, kể cả ranh giới giữa các phần", () => {
  let count = 0;
  for (const course of catalog.courses) {
    for (const [position, path] of course.lessonPaths.entries()) {
      const navigation = lessonNavigation(catalog, documentAt(path), null)!;
      expect(navigation.position, path).toBe(position);
      expect(navigation.related).toBeNull();
      if (position > 0)
        expect(navigation.previous!.to, path).toBe(
          readerPath(course.lessonPaths[position - 1]!),
        );
      if (position < course.lessonPaths.length - 1)
        expect(navigation.next.to, path).toBe(
          readerPath(course.lessonPaths[position + 1]!),
        );
      count++;
    }
  }
  expect(count).toBe(186);
});

it("bài cuối dẫn sang chặng kế; chặng cuối dẫn về ôn tập", () => {
  catalog.courses.forEach((course, index) => {
    const navigation = lessonNavigation(
      catalog,
      documentAt(course.lessonPaths.at(-1)!),
      null,
    )!;
    const nextCourse = catalog.courses[index + 1];
    expect(navigation.next.to).toBe(
      nextCourse ? readerPath(nextCourse.introPath) : "/learn/" + course.id,
    );
    expect(navigation.next.label).toBe(
      nextCourse ? "Chặng tiếp theo" : "Ôn tập cuối chặng",
    );
  });
});

it("tổng quan → chuẩn bị → bài đầu cho cả sáu chặng", () => {
  for (const course of catalog.courses) {
    const intro = lessonNavigation(
      catalog,
      documentAt(course.introPath),
      null,
    )!;
    expect(intro.next.to).toBe(readerPath(course.setupPath!));
    const setup = lessonNavigation(
      catalog,
      documentAt(course.setupPath!),
      null,
    )!;
    expect(setup.next.to).toBe(readerPath(course.lessonPaths[0]!));
    expect(setup.previous!.to).toBe(readerPath(course.introPath));
  }
});

it("file code và hướng dẫn phần luôn có đường trở về bài học đúng phần", () => {
  for (const course of catalog.courses) {
    for (const module of course.modules.filter(
      (module) => module.lessons.length,
    )) {
      for (const path of [...module.practice, module.introPath]) {
        const document = documentAt(path);
        if (!document || document.primary) continue;
        const lesson = module.lessons.at(-1)!;
        const navigation = lessonNavigation(catalog, document, lesson)!;
        expect(navigation.related!.to, path).toBe(readerPath(lesson));
        const fallback = lessonNavigation(
          catalog,
          document,
          "unrelated/lesson.md",
        )!;
        expect(fallback.related!.to, path).toBe(readerPath(module.lessons[0]!));
      }
    }
  }
});

it("tài liệu ngoài chặng không được ghép nhầm vào lộ trình", () => {
  for (const document of catalog.documents.filter(
    (document) => !document.courseId,
  )) {
    expect(
      lessonNavigation(catalog, document, catalog.courses[0]!.lessonPaths[0]!),
    ).toBeNull();
  }
});
