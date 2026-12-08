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
vi.mock("../services/content", async (original) => {
  const actual = await original<typeof import("../services/content")>();
  return { ...actual, loadSearch: vi.fn(), loadText: vi.fn() };
});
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
      { path: "/read/:path(.*)", component: { template: "<div></div>" } },
    ],
  });
  await router.push("/");
  await router.isReady();
  return router;
}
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
  it("code đáp án chỉ hiện sau thao tác mở riêng; lời giải chọn đúng mã bài", async () => {
    vi.mocked(loadText).mockImplementation(async (path) =>
      path.endsWith("WORKBOOK_ANSWERS.md")
        ? "# Đáp án\n\n## 01.01 — Tỷ lệ\n\nLời giải đúng bài đầu.\n\n## 01.02 — Biến\n\nLời giải bài khác."
        : path.endsWith("solutions.py")
          ? "def answer():\n    return 42"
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
          MarkdownContent: {
            props: ["source"],
            template: '<div class="answer-preview">{{source}}</div>',
          },
        },
      },
    });
    wrappers.push(wrapper);
    await flushPromises();
    const solutionButton = wrapper
      .findAll(".practice-file-tabs button")
      .find((button) => button.text() === "solutions.py")!;
    await solutionButton.trigger("click");
    await flushPromises();
    expect(wrapper.find(".practice-code").exists()).toBe(false);
    expect(wrapper.get(".answer-gate").text()).toContain("Thử tự làm trước");
    await wrapper.get(".answer-gate button").trigger("click");
    await flushPromises();
    expect(wrapper.get(".practice-code").text()).toContain("return 42");
    expect(wrapper.get(".answer-preview").text()).toContain(
      "Lời giải đúng bài đầu",
    );
    expect(wrapper.get(".answer-preview").text()).not.toContain(
      "Lời giải bài khác",
    );
  });
});
