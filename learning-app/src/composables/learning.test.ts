// @vitest-environment node
import { readFileSync } from "node:fs";
import { describe, expect, it, vi } from "vitest";
import type { Catalog } from "../types";
import { createLearning, validateState } from "./useLearning";

const catalog = JSON.parse(
  readFileSync(
    new URL("../../public/content/catalog.json", import.meta.url),
    "utf8",
  ),
) as Catalog;
const first = catalog.courses[0]!.lessonPaths[0]!,
  resource = catalog.courses[0]!.introPath;
function memoryStorage() {
  const data = new Map<string, string>();
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => data.set(key, value),
  };
}
describe("Tiến độ thuộc về người học", () => {
  it("tab có trạng thái cũ không ghi đè ghi chú mới của tab khác", () => {
    const storage = memoryStorage(),
      firstTab = createLearning(catalog, storage),
      secondTab = createLearning(catalog, storage);
    firstTab.saveNote(first, "Ghi chú mới ở tab đầu");
    secondTab.visit(catalog.courses[1]!.lessonPaths[0]!);
    expect(createLearning(catalog, storage).state.value.notes[first]).toBe(
      "Ghi chú mới ở tab đầu",
    );
    firstTab.dispose();
    secondTab.dispose();
  });
  it("ghép thay đổi hoàn thành độc lập và vẫn bỏ hoàn thành được đúng bài", () => {
    const storage = memoryStorage(),
      firstTab = createLearning(catalog, storage),
      secondTab = createLearning(catalog, storage),
      second = catalog.courses[0]!.lessonPaths[1]!;
    firstTab.toggleCompleted(first);
    secondTab.toggleCompleted(second);
    expect(
      new Set(createLearning(catalog, storage).state.value.completed),
    ).toEqual(new Set([first, second]));
    firstTab.toggleCompleted(first);
    expect(createLearning(catalog, storage).state.value.completed).toEqual([
      second,
    ]);
    firstTab.dispose();
    secondTab.dispose();
  });
  it("mở bài chỉ ghi vị trí gần nhất, không tự đánh dấu hoàn thành", () => {
    const store = createLearning(catalog, memoryStorage());
    store.visit(first);
    expect(store.state.value.lastLesson).toBe(first);
    expect(store.completed.value.size).toBe(0);
  });
  it("giữ ghi chú, bookmark và tiến độ sau khi nạp lại trạng thái", () => {
    const storage = memoryStorage(),
      store = createLearning(catalog, storage);
    store.toggleCompleted(first);
    store.toggleBookmark(first);
    store.saveNote(first, "Mình đã tự tính lại ví dụ.");
    const restored = createLearning(catalog, storage);
    expect(restored.completed.value.has(first)).toBe(true);
    expect(restored.bookmarks.value.has(first)).toBe(true);
    expect(restored.state.value.notes[first]).toBe(
      "Mình đã tự tính lại ví dụ.",
    );
  });
  it("tài liệu đồng hành không bị cộng vào số bài hoàn thành", () => {
    const store = createLearning(catalog, memoryStorage());
    store.toggleCompleted(resource);
    expect(store.courseProgress(catalog.courses[0]!).count).toBe(0);
    store.toggleCompleted(first);
    expect(store.courseProgress(catalog.courses[0]!).count).toBe(1);
    store.toggleCompleted(first);
    expect(store.completed.value.size).toBe(0);
  });
  it("lọc ID lạ/trùng, giới hạn ghi chú và từ chối phiên bản không tương thích", () => {
    const state = validateState(
      {
        version: 1,
        completed: [first, first, resource, "unknown"],
        bookmarks: [first, "unknown"],
        notes: { [first]: "a".repeat(9000), unknown: "x" },
        lastLesson: "unknown",
      },
      catalog,
    );
    expect(state.completed).toEqual([first]);
    expect(state.notes[first]).toHaveLength(8000);
    expect(state.lastLesson).toBeNull();
    expect(() => validateState({ version: 2 }, catalog)).toThrow();
  });
  it("ghép bản sao nhưng giữ ghi chú hiện có khi trùng bài", () => {
    const store = createLearning(catalog, memoryStorage());
    store.saveNote(first, "Ghi chú đang học");
    store.importState({
      version: 1,
      completed: [first],
      bookmarks: [resource],
      notes: { [first]: "Bản sao cũ", [resource]: "Ghi chú mới" },
    });
    expect(store.completed.value.has(first)).toBe(true);
    expect(store.state.value.notes[first]).toBe("Ghi chú đang học");
    expect(store.state.value.notes[resource]).toBe("Ghi chú mới");
  });
  it("bộ nhớ hỏng hoặc bị chặn không làm mất khả năng đọc bài", () => {
    const store = createLearning(catalog, {
      getItem: () => "{bad",
      setItem: () => {
        throw new Error("Quota");
      },
    });
    expect(store.notice.value).not.toBe("");
    store.saveNote(first, "Vẫn có thể xuất bản sao.");
    expect(store.state.value.notes[first]).toBe("Vẫn có thể xuất bản sao.");
    expect(store.notice.value).toContain("chưa lưu được");
  });
});
