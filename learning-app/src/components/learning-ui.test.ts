import { readFileSync } from "node:fs";
import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Catalog } from "../types";
import { catalogKey, learningKey } from "../context";
import { createLearning } from "../composables/useLearning";
import { loadSearch, loadText } from "../services/content";
import SearchDialog from "./SearchDialog.vue";
import PracticePanel from "./PracticePanel.vue";
import KnowledgeView from "../views/KnowledgeView.vue";
import ReaderView from "../views/ReaderView.vue";
vi.mock("../services/content", async (original) => {
  const actual = await original<typeof import("../services/content")>();
  return { ...actual, loadSearch: vi.fn(), loadText: vi.fn() };
});
vi.mock("./code-lab/CodeLab.vue", () => ({
  __esModule: true,
  default: {
    props: ["source"],
    template: '<div class="code-lab">{{ source }}</div>',
  },
}));
const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
const wrappers: ReturnType<typeof mount>[] = [];
afterEach(() => {
  for (const wrapper of wrappers) wrapper.unmount();
  wrappers.length = 0;
  document.body.innerHTML = "";
});
async function routerForTest() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", component: { template: "<div></div>" } },
      { path: "/learn/:courseId", component: { template: "<div></div>" } },
      { path: "/read/:path(.*)", component: { template: "<div></div>" } },
    ],
  });
  await router.push("/");
  await router.isReady();
  return router;
}
describe("Chuyển bài ở mọi chặng", () => {
  it.each(catalog.courses)(
    "$title: chỉ một thanh chuyển bài, dùng chung cho mọi tab",
    async (course) => {
      vi.mocked(loadText)
        .mockReset()
        .mockResolvedValue("# Bài học\n\nNội dung.");
      const router = await routerForTest();
      const path = course.lessonPaths[0]!;
      await router.push("/read/" + path);
      const learning = createLearning(catalog, null);
      const wrapper = mount(ReaderView, {
        global: {
          plugins: [router],
          provide: {
            [catalogKey as symbol]: catalog,
            [learningKey as symbol]: learning,
          },
          stubs: { MarkdownContent: true, PracticePanel: true },
        },
      });
      wrappers.push(wrapper);
      await flushPromises();
      const navigation = wrapper.get('[aria-label="Chuyển bài nhanh"]');
      const next = "/read/" + course.lessonPaths[1]!;
      expect(navigation.get(".lesson-step-next").attributes("href")).toBe(next);
      expect(wrapper.findAll(".lesson-navigation")).toHaveLength(1);
      for (const name of ["Thực hành & đáp án", "Ghi chú của tôi"]) {
        await wrapper
          .findAll('[role="tab"]')
          .find((tab) => tab.text().includes(name))!
          .trigger("click");
        expect(navigation.isVisible()).toBe(true);
        expect(wrapper.findAll(".lesson-navigation")).toHaveLength(1);
      }
      await navigation.get(".lesson-step-next").trigger("click");
      await flushPromises();
      expect(router.currentRoute.value.path).toBe(next);
      expect(wrapper.get("h1").text()).toBe(
        catalog.documents.find(
          (document) => document.path === course.lessonPaths[1],
        )!.title,
      );
      expect(learning.state.value.completed).toEqual([]);
    },
  );
  it("mở riêng file Python trong phần học vẫn có chuyển bài và nút về bài học", async () => {
    vi.mocked(loadText).mockReset().mockResolvedValue("print(42)");
    const router = await routerForTest();
    const course = catalog.courses[0]!;
    await router.push("/read/01-python-and-data/06-csv-pipeline/run.py");
    const wrapper = mount(ReaderView, {
      global: {
        plugins: [router],
        provide: {
          [catalogKey as symbol]: catalog,
          [learningKey as symbol]: createLearning(catalog, null),
        },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    const navigation = wrapper.get('[aria-label="Chuyển bài nhanh"]');
    expect(navigation.get(".lesson-return").attributes("href")).toBe(
      "/read/" + course.lessonPaths[5],
    );
    expect(navigation.get(".lesson-step-next").attributes("href")).toBe(
      "/read/" + course.lessonPaths[6],
    );
  });
});
describe("Thao tác tìm và đối chiếu bài học", () => {
  it("mục kiến thức riêng hiển thị đủ tài liệu docs, mở Markdown trong web và tải Word đúng file", async () => {
    const router = await routerForTest();
    const wrapper = mount(KnowledgeView, {
      global: {
        plugins: [router],
        provide: { [catalogKey as symbol]: catalog },
      },
    });
    wrappers.push(wrapper);
    const references = catalog.documents.filter(
      (document) =>
        document.path.startsWith("docs/") &&
        ["markdown", "download"].includes(document.kind),
    );
    expect(wrapper.findAll(".knowledge-card")).toHaveLength(references.length);
    const links = wrapper.findAll(".knowledge-read-link");
    for (const document of references) {
      const target =
        "/" +
        (document.kind === "markdown" ? "read/" : "content/files/") +
        document.path.split("/").map(encodeURIComponent).join("/");
      const link = links.find((link) => link.attributes("href") === target);
      expect(link, document.path).toBeDefined();
      expect(link!.attributes("download") !== undefined).toBe(
        document.kind === "download",
      );
    }
    expect(references.every((document) => !document.primary)).toBe(true);
  });
  it("Enter khi không có kết quả không mở nhầm một bài khác", async () => {
    vi.mocked(loadSearch).mockResolvedValue([]);
    const router = await routerForTest(),
      push = vi.spyOn(router, "push");
    const wrapper = mount(SearchDialog, {
      props: { open: true },
      attachTo: document.body,
      global: {
        plugins: [router],
        provide: { [catalogKey as symbol]: catalog },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    await wrapper.get("input").setValue("xyz-no-match");
    await wrapper.get("input").trigger("keydown.enter");
    expect(wrapper.text()).toContain("Chưa tìm thấy nội dung phù hợp");
    expect(push).not.toHaveBeenCalled();
  });
  it("chọn kết quả tìm kiếm chuyển tới đúng đường dẫn và đóng hộp tìm", async () => {
    const path = catalog.courses[1]!.lessonPaths[0]!;
    vi.mocked(loadSearch).mockResolvedValue([
      {
        path,
        title: "Tỷ lệ",
        text: "Cách tính tỷ lệ",
        courseId: catalog.courses[1]!.id,
      },
    ]);
    const router = await routerForTest();
    const wrapper = mount(SearchDialog, {
      props: { open: true },
      attachTo: document.body,
      global: {
        plugins: [router],
        provide: { [catalogKey as symbol]: catalog },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    await wrapper.get("input").setValue("ty le");
    await wrapper.get(".search-result").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.path).toContain(path);
    expect(wrapper.emitted("close")).toHaveLength(1);
  });
  it("đáp án thử thách chỉ hiện sau thao tác mở riêng; lời giải tính tay chọn đúng mã bài", async () => {
    vi.mocked(loadText).mockImplementation(async (path) =>
      path.endsWith("WORKBOOK_ANSWERS.md")
        ? "# Đáp án\n\n## 01.01 — Tỷ lệ\n\nLời giải đúng bài đầu.\n\n## 01.02 — Biến\n\nLời giải bài khác."
        : 'print("ví dụ")',
    );
    const router = await routerForTest(),
      document = catalog.documents.find(
        (document) => document.path === catalog.courses[1]!.lessonPaths[0],
      )!;
    const wrapper = mount(PracticePanel, {
      props: { document },
      global: {
        plugins: [router],
        provide: {
          [catalogKey as symbol]: catalog,
          [learningKey as symbol]: createLearning(catalog, null),
        },
        stubs: {
          CodeEditor: {
            props: ["modelValue"],
            template: '<textarea :value="modelValue" />',
          },
          MarkdownContent: {
            props: ["source"],
            template: '<div class="answer-preview">{{source}}</div>',
          },
        },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    expect(wrapper.find(".ls-solution-box").exists()).toBe(false);
    const solutionButton = wrapper
      .findAll(".ls-actions button")
      .find((button) => button.text().includes("Xem đáp án"))!;
    await solutionButton.trigger("click");
    await flushPromises();
    expect(wrapper.get(".answer-gate").text()).toContain("Thử tự viết trước");
    await wrapper.get(".answer-gate button").trigger("click");
    await flushPromises();
    expect(wrapper.get(".ls-solution-box").text()).toContain("pct_change");
    await wrapper.get(".lesson-answer button").trigger("click");
    await flushPromises();
    expect(wrapper.get(".answer-preview").text()).toContain(
      "Lời giải đúng bài đầu",
    );
    expect(wrapper.get(".answer-preview").text()).not.toContain(
      "Lời giải bài khác",
    );
  });
});

describe("Phục hồi nội dung sau mất kết nối", () => {
  it("thử lại ngay trong bài mà không mất ghi chú đã lưu", async () => {
    vi.mocked(loadText)
      .mockReset()
      .mockRejectedValueOnce(new Error("Không kết nối được với AI Path."))
      .mockResolvedValueOnce("# Nội dung đã tải lại");
    const router = await routerForTest();
    const path = catalog.courses[1]!.lessonPaths[0]!;
    await router.push("/read/" + path);
    const learning = createLearning(catalog, null);
    learning.saveNote(path, "Ghi chú đang học cần giữ lại.");
    const wrapper = mount(ReaderView, {
      global: {
        plugins: [router],
        provide: {
          [catalogKey as symbol]: catalog,
          [learningKey as symbol]: learning,
        },
        stubs: {
          MarkdownContent: {
            props: ["source"],
            template: '<div class="loaded-source">{{source}}</div>',
          },
        },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    expect(wrapper.get('[role="alert"]').text()).toContain(
      "Không kết nối được",
    );
    await wrapper.get('[role="alert"] button').trigger("click");
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(wrapper.get(".loaded-source").text()).toContain(
      "Nội dung đã tải lại",
    );
    expect(learning.state.value.notes[path]).toBe(
      "Ghi chú đang học cần giữ lại.",
    );
    expect(loadText).toHaveBeenCalledTimes(2);
  });
  it("tải lại chỉ mục tìm kiếm sau lỗi mà không đóng hộp tìm", async () => {
    vi.mocked(loadSearch)
      .mockReset()
      .mockRejectedValueOnce(new Error("Không kết nối được với AI Path."))
      .mockResolvedValueOnce([]);
    const router = await routerForTest();
    const wrapper = mount(SearchDialog, {
      props: { open: true },
      attachTo: document.body,
      global: {
        plugins: [router],
        provide: { [catalogKey as symbol]: catalog },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    await wrapper.get('[role="alert"] button').trigger("click");
    await flushPromises();
    expect(wrapper.find('[role="alert"]').exists()).toBe(false);
    expect(loadSearch).toHaveBeenCalledTimes(2);
    expect(wrapper.emitted("close")).toBeUndefined();
  });
});
