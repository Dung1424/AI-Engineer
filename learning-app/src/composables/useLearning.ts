import { computed, ref, watch } from "vue";
import type { Catalog, Course, LearningState } from "../types";

const storageKey = "ai-path-learning-v1";
const emptyState = (): LearningState => ({
  version: 1,
  completed: [],
  bookmarks: [],
  notes: {},
  lastLesson: null,
  fontSize: "normal",
});
export function validateState(value: unknown, catalog: Catalog): LearningState {
  if (
    !value ||
    typeof value !== "object" ||
    (value as LearningState).version !== 1
  )
    throw new Error("File tiến độ không đúng định dạng phiên bản 1.");
  const input = value as Partial<LearningState>,
    known = new Set(catalog.documents.map((document) => document.path));
  const lessons = new Set(
    catalog.courses.flatMap((course) => course.lessonPaths),
  );
  const paths = (values: unknown, allowed: Set<string>) =>
    Array.isArray(values)
      ? [
          ...new Set(
            values.filter(
              (path): path is string =>
                typeof path === "string" && allowed.has(path),
            ),
          ),
        ]
      : [];
  const notes: Record<string, string> = {};
  if (input.notes && typeof input.notes === "object")
    for (const [path, note] of Object.entries(input.notes))
      if (known.has(path) && typeof note === "string" && note.trim())
        notes[path] = note.slice(0, 8000);
  return {
    version: 1,
    completed: paths(input.completed, lessons),
    bookmarks: paths(input.bookmarks, known),
    notes,
    lastLesson:
      typeof input.lastLesson === "string" && lessons.has(input.lastLesson)
        ? input.lastLesson
        : null,
    fontSize: input.fontSize === "large" ? "large" : "normal",
  };
}
export function createLearning(
  catalog: Catalog,
  storage?: Pick<Storage, "getItem" | "setItem"> | null,
) {
  const notice = ref("");
  const usesBrowserStorage = storage === undefined;
  let initial = emptyState();
  try {
    if (storage === undefined) storage = window.localStorage;
    const raw = storage?.getItem(storageKey);
    if (raw) initial = validateState(JSON.parse(raw), catalog);
  } catch {
    notice.value =
      "Chưa đọc được tiến độ đã lưu. Nội dung bài học vẫn dùng được; bạn có thể nhập bản sao tiến độ.";
  }
  const state = ref<LearningState>(initial);
  let snapshot = JSON.parse(JSON.stringify(initial)) as LearningState;
  let applyingStoredState = false;
  function readStoredState() {
    try {
      const raw = storage?.getItem(storageKey);
      return raw ? validateState(JSON.parse(raw), catalog) : snapshot;
    } catch {
      return snapshot;
    }
  }
  function applyStoredState(value: LearningState) {
    applyingStoredState = true;
    snapshot = JSON.parse(JSON.stringify(value)) as LearningState;
    state.value = value;
    applyingStoredState = false;
  }
  // Chỉ ghép phần vừa đổi; một tab cũ không được ghi đè ghi chú/tiến độ ở tab khác.
  function mergeChanges(
    value: LearningState,
    latest: LearningState,
  ): LearningState {
    const mergePaths = (field: "completed" | "bookmarks") => {
      const previous = new Set(snapshot[field]);
      const current = new Set(value[field]);
      const merged = new Set(latest[field]);
      for (const path of previous) if (!current.has(path)) merged.delete(path);
      for (const path of current) if (!previous.has(path)) merged.add(path);
      return [...merged];
    };
    const notes = { ...latest.notes };
    for (const path of new Set([
      ...Object.keys(snapshot.notes),
      ...Object.keys(value.notes),
    ])) {
      if (value.notes[path] === snapshot.notes[path]) continue;
      if (value.notes[path]) notes[path] = value.notes[path];
      else delete notes[path];
    }
    return {
      version: 1,
      completed: mergePaths("completed"),
      bookmarks: mergePaths("bookmarks"),
      notes,
      lastLesson:
        value.lastLesson !== snapshot.lastLesson
          ? value.lastLesson
          : latest.lastLesson,
      fontSize:
        value.fontSize !== snapshot.fontSize ? value.fontSize : latest.fontSize,
    };
  }
  const stopWatching = watch(
    state,
    (value) => {
      if (applyingStoredState) return;
      const merged = mergeChanges(value, readStoredState());
      try {
        if (!storage) throw new Error("Không có bộ nhớ trình duyệt.");
        storage.setItem(storageKey, JSON.stringify(merged));
      } catch {
        notice.value =
          "Trình duyệt chưa lưu được thay đổi. Hãy xuất bản sao tiến độ để giữ lại.";
      }
      applyStoredState(merged);
    },
    { deep: true, flush: "sync" },
  );
  function onStorage(event: StorageEvent) {
    if (event.key === storageKey && event.newValue)
      applyStoredState(readStoredState());
  }
  if (usesBrowserStorage && typeof window !== "undefined")
    window.addEventListener("storage", onStorage);
  function dispose() {
    stopWatching();
    if (usesBrowserStorage && typeof window !== "undefined")
      window.removeEventListener("storage", onStorage);
  }
  const lessons = catalog.courses.flatMap((course) => course.lessonPaths);
  const documentMap = new Map(
    catalog.documents.map((document) => [document.path, document]),
  );
  const completed = computed(() => new Set(state.value.completed));
  const bookmarks = computed(() => new Set(state.value.bookmarks));
  const courseProgress = (course: Course) => {
    const count = course.lessonPaths.filter((path) =>
      completed.value.has(path),
    ).length;
    return {
      count,
      total: course.lessonPaths.length,
      percent: Math.round((count / course.lessonPaths.length) * 100),
    };
  };
  const nextLesson = (course?: Course) =>
    (course?.lessonPaths ?? lessons).find(
      (path) => !completed.value.has(path),
    ) ?? (course?.lessonPaths ?? lessons)[0]!;
  const resume = computed(() => state.value.lastLesson ?? nextLesson());
  function visit(path: string) {
    if (lessons.includes(path)) state.value.lastLesson = path;
  }
  function toggleCompleted(path: string) {
    if (!lessons.includes(path)) return;
    state.value.completed = completed.value.has(path)
      ? state.value.completed.filter((value) => value !== path)
      : [...state.value.completed, path];
  }
  function toggleBookmark(path: string) {
    if (!documentMap.has(path)) return;
    state.value.bookmarks = bookmarks.value.has(path)
      ? state.value.bookmarks.filter((value) => value !== path)
      : [...state.value.bookmarks, path];
  }
  function saveNote(path: string, text: string) {
    if (!documentMap.has(path)) return;
    if (text.trim()) state.value.notes[path] = text.slice(0, 8000);
    else delete state.value.notes[path];
  }
  function importState(value: unknown) {
    const incoming = validateState(value, catalog);
    state.value = {
      ...state.value,
      completed: [
        ...new Set([...state.value.completed, ...incoming.completed]),
      ],
      bookmarks: [
        ...new Set([...state.value.bookmarks, ...incoming.bookmarks]),
      ],
      notes: { ...incoming.notes, ...state.value.notes },
      lastLesson: state.value.lastLesson ?? incoming.lastLesson,
    };
  }
  return {
    state,
    notice,
    completed,
    bookmarks,
    courseProgress,
    nextLesson,
    resume,
    visit,
    toggleCompleted,
    toggleBookmark,
    saveNote,
    importState,
    documentMap,
    dispose,
  };
}
export type LearningStore = ReturnType<typeof createLearning>;
