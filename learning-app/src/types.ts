export interface LearningDocument {
  path: string;
  title: string;
  rawTitle: string;
  excerpt: string;
  courseId: string | null;
  moduleId: string | null;
  primary: boolean;
  kind: "markdown" | "code" | "image" | "download";
  extension: string;
  readingMinutes: number;
  lessonNumber: string | null;
  bytes: number;
}
export interface LearningModule {
  id: string;
  title: string;
  introPath: string;
  lessons: string[];
  practice: string[];
}
export interface Course {
  id: string;
  number: number;
  title: string;
  shortTitle: string;
  eyebrow: string;
  description: string;
  icon: string;
  color: string;
  duration: string;
  outcome: string;
  tags: string[];
  introPath: string;
  modules: LearningModule[];
  lessonPaths: string[];
  resources: string[];
  setupPath: string | null;
}
export interface Project {
  id: string;
  title: string;
  description: string;
  icon: string;
  color: string;
  tags: string[];
  introPath: string;
  architecturePath: string;
  demoUrl: string;
}
export interface Catalog {
  version: number;
  courses: Course[];
  documents: LearningDocument[];
  projects: Project[];
  stats: { lessons: number; markdown: number; files: number };
}
export interface SearchEntry {
  path: string;
  title: string;
  courseId: string | null;
  text: string;
}
export interface Flashcard {
  id: string;
  kind: "exercise" | "glossary";
  code: string;
  courseId: string;
  groupLabel: string;
  topic: string;
  question: string;
  answer: string;
  sourcePath: string;
}
export interface LearningState {
  version: 1;
  completed: string[];
  bookmarks: string[];
  notes: Record<string, string>;
  lastLesson: string | null;
  fontSize: "normal" | "large";
}
