import type { Catalog, LearningDocument } from "../types";
import { readerPath } from "./content";

export interface LessonLink {
  to: string;
  label: string;
  title: string;
}

/** File thực hành đi theo bài đang học trong cùng phần, không coi file code là bài mới. */
export function lessonNavigation(
  catalog: Catalog,
  document: LearningDocument,
  lastLesson: string | null,
) {
  const courseIndex = catalog.courses.findIndex(
    (course) => course.id === document.courseId,
  );
  const course = catalog.courses[courseIndex];
  if (!course || !course.lessonPaths.length) return null;
  const titles = new Map(
    catalog.documents.map((item) => [item.path, item.title]),
  );
  const link = (path: string, label: string): LessonLink => ({
    to: readerPath(path),
    label,
    title: titles.get(path) ?? course.title,
  });
  const module = course.modules.find((item) => item.id === document.moduleId);
  const lesson = document.primary
    ? document.path
    : lastLesson && module?.lessons.includes(lastLesson)
      ? lastLesson
      : module?.lessons[0];
  const position = lesson ? course.lessonPaths.indexOf(lesson) : -1;
  const related =
    lesson && !document.primary ? link(lesson, "Về bài học") : null;
  const contents: LessonLink = {
    to: "/learn/" + course.id,
    label: "Mục lục chặng",
    title: course.title,
  };
  const previous =
    position > 0
      ? link(course.lessonPaths[position - 1]!, "Bài trước")
      : position === 0
        ? link(course.setupPath ?? course.introPath, "Chuẩn bị")
        : document.path !== course.introPath
          ? link(course.introPath, "Tổng quan chặng")
          : null;
  let next: LessonLink;
  if (position < 0) {
    const setup =
      course.setupPath &&
      !document.moduleId &&
      document.path === course.introPath;
    next = link(
      setup ? course.setupPath! : course.lessonPaths[0]!,
      setup ? "Chuẩn bị học" : "Bắt đầu bài đầu",
    );
  } else if (position < course.lessonPaths.length - 1) {
    next = link(course.lessonPaths[position + 1]!, "Bài tiếp theo");
  } else {
    const nextCourse = catalog.courses[courseIndex + 1];
    next = nextCourse
      ? {
          to: readerPath(nextCourse.introPath),
          label: "Chặng tiếp theo",
          title: nextCourse.title,
        }
      : { ...contents, label: "Ôn tập cuối chặng" };
  }
  return {
    previous,
    next,
    related,
    contents,
    position,
    total: course.lessonPaths.length,
  };
}
