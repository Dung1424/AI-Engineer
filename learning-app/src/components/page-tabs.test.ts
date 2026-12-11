import { readFileSync } from "node:fs";
import { mount, flushPromises } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import { afterEach, describe, expect, it } from "vitest";
import { catalogKey } from "../context";
import type { Catalog } from "../types";
import { readerPath } from "../services/content";
import { createPageTabs } from "../composables/usePageTabs";
import PageTabs from "./PageTabs.vue";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
const lesson = readerPath(catalog.courses[0]!.lessonPaths[0]!);
const reference = readerPath("docs/AI_MODELS_GUIDE.md");
const cleanups: (() => void)[] = [];
afterEach(() => {
  cleanups.splice(0).forEach((cleanup) => cleanup());
  window.sessionStorage.clear();
});
function memoryStorage(initial?: string) {
  let value = initial ?? null;
  return {
    getItem: () => value,
    setItem: (_key: string, next: string) => {
      value = next;
    },
  };
}
async function setup(initial = "/", storage = memoryStorage()) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", name: "home", component: {} },
      { path: "/read/:path(.*)", name: "reader", component: {} },
      { path: "/learn/:courseId", name: "course", component: {} },
      { path: "/knowledge", name: "knowledge", component: {} },
      { path: "/projects/:projectId", name: "project", component: {} },
    ],
  });
  await router.push(initial);
  await router.isReady();
  const store = createPageTabs(catalog, router, storage);
  cleanups.push(store.dispose);
  return { router, store, storage };
}
describe("Tab chuyển nhanh giữa các trang học", () => {
  it("trang dự án có tab đúng tên, không nhân đôi khi đổi mục và được khôi phục", async () => {
    const path = "/projects/" + catalog.projects[0]!.id;
    const { store, router, storage } = await setup(path);
    await router.replace(path + "?section=flow");
    expect(store.tabs.value).toHaveLength(1);
    expect(store.tabs.value[0]!.title).toContain("Repo 01");
    expect(store.tabs.value[0]!.title).toContain(catalog.projects[0]!.title);
    const restored = await setup(path, storage);
    expect(restored.store.tabs.value).toHaveLength(1);
    await router.push("/projects/missing");
    expect(store.tabs.value).toHaveLength(1);
  });
  it("giữ thứ tự mở, không nhân đôi khi mở lại hoặc nhảy đến mục trong bài", async () => {
    const { router, store } = await setup();
    await router.push(lesson);
    await router.push(reference);
    await router.push(lesson + "#vi-du");
    expect(store.tabs.value.map((tab) => tab.path)).toEqual([
      "/",
      lesson,
      reference,
    ]);
    expect(store.activePath.value).toBe(lesson);
    expect(store.tabs.value[2]!.title).toBe("Bản đồ các mô hình AI");
  });
  it("đóng tab nền giữ nguyên trang; đóng tab đang đọc chọn tab bên trái", async () => {
    const { router, store } = await setup();
    await router.push(lesson);
    await router.push(reference);
    await store.close("/");
    expect(store.activePath.value).toBe(reference);
    await store.close(reference);
    expect(router.currentRoute.value.path).toBe(lesson);
    expect(store.tabs.value.map((tab) => tab.path)).toEqual([lesson]);
    await store.close(lesson);
    expect(router.currentRoute.value.path).toBe("/");
    expect(store.tabs.value.map((tab) => tab.path)).toEqual(["/"]);
  });
  it("khôi phục đúng tab sau khi tải lại và lọc dữ liệu lạ hoặc trùng", async () => {
    const storage = memoryStorage(
      JSON.stringify({
        version: 1,
        paths: [
          lesson,
          lesson + "#abc",
          "/read/not-found.md",
          "https://example.com",
          reference,
          123,
        ],
      }),
    );
    const { store, router } = await setup(reference, storage);
    expect(store.tabs.value.map((tab) => tab.path)).toEqual([
      lesson,
      reference,
    ]);
    store.closeOthers();
    store.dispose();
    const restored = createPageTabs(catalog, router, storage);
    cleanups.push(restored.dispose);
    expect(restored.tabs.value.map((tab) => tab.path)).toEqual([reference]);
  });
  it("vẫn chuyển tab khi dữ liệu phiên bị hỏng hoặc trình duyệt chặn lưu", async () => {
    const { router } = await setup();
    const broken = createPageTabs(
      catalog,
      router,
      memoryStorage("invalid-json"),
    );
    const blocked = createPageTabs(catalog, router, {
      getItem: () => {
        throw new Error("blocked");
      },
      setItem: () => {
        throw new Error("blocked");
      },
    });
    cleanups.push(broken.dispose, blocked.dispose);
    await router.push(lesson);
    expect(broken.activePath.value).toBe(lesson);
    expect(blocked.tabs.value).toHaveLength(2);
  });
  it("giữ lại tab hiện tại nếu điều hướng đóng tab bị hủy", async () => {
    const { router, store } = await setup();
    await router.push(lesson);
    const removeGuard = router.beforeEach(() => false);
    await store.close(lesson);
    expect(store.activePath.value).toBe(lesson);
    expect(store.tabs.value).toHaveLength(2);
    removeGuard();
  });
  it("bấm tab chuyển đúng bài, nút đóng và giữ tab hiện tại hoạt động trên giao diện", async () => {
    const { router } = await setup();
    const wrapper = mount(PageTabs, {
      global: {
        plugins: [router],
        provide: { [catalogKey as symbol]: catalog },
      },
    });
    cleanups.push(() => wrapper.unmount());
    await router.push(lesson);
    await router.push(reference);
    await flushPromises();
    expect(wrapper.findAll(".open-page-tab")).toHaveLength(3);
    const lessonLink = wrapper
      .findAll(".page-tab-link")
      .find((link) => link.attributes("href") === lesson)!;
    await lessonLink.trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.path).toBe(lesson);
    expect(
      wrapper.get(".is-active .page-tab-link").attributes("aria-current"),
    ).toBe("page");
    await wrapper.get(".is-active .page-tab-close").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.path).toBe("/");
    await wrapper.get(".close-other-tabs").trigger("click");
    expect(wrapper.findAll(".open-page-tab")).toHaveLength(1);
    expect(wrapper.find(".page-tab-close").exists()).toBe(false);
  });
});
