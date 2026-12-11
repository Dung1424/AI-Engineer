import { computed, ref, watch } from "vue";
import type { Router } from "vue-router";
import type { Catalog } from "../types";
import { readerPath, projectPath } from "../services/content";
import { isReferenceDocument, referenceDetails } from "../services/references";

export interface PageTab {
  path: string;
  title: string;
  icon: string;
}
type TabStorage = Pick<Storage, "getItem" | "setItem">;
const storageKey = "ai-path-page-tabs-v1";
const maxTabs = 40;

export function createPageTabs(
  catalog: Catalog,
  router: Router,
  storage: TabStorage | null,
) {
  const documents = new Map(catalog.documents.map((item) => [item.path, item]));
  const pages: Record<string, PageTab> = {
    home: { path: "/", title: "Tổng quan", icon: "LayoutDashboard" },
    projects: {
      path: "/projects",
      title: "Dự án thực hành",
      icon: "FolderOpen",
    },
    knowledge: {
      path: "/knowledge",
      title: "Kiến thức mở rộng",
      icon: "Compass",
    },
    library: { path: "/library", title: "Thư viện tài liệu", icon: "BookOpen" },
    notebook: {
      path: "/notebook",
      title: "Sổ tay của tôi",
      icon: "NotebookPen",
    },
  };
  // Chỉ khôi phục đường dẫn có thật; tiêu đề luôn lấy từ mục lục hiện tại.
  function describePage(path: unknown): PageTab | undefined {
    if (
      typeof path !== "string" ||
      !path.startsWith("/") ||
      path.startsWith("//")
    )
      return;
    const route = router.resolve(path);
    if (route.name === "project") {
      const project = catalog.projects.find(
        (item) => item.id === route.params.projectId,
      );
      if (project)
        return {
          path: projectPath(project.id),
          title: `Repo ${project.id.slice(0, 2)} · ${project.title}`,
          icon: project.icon,
        };
      return;
    }
    if (route.name === "reader") {
      const document = documents.get(String(route.params.path ?? ""));
      if (!document) return;
      return {
        path: readerPath(document.path),
        title: isReferenceDocument(document.path)
          ? referenceDetails(document).title
          : document.title,
        icon: document.kind === "code" ? "FileCode2" : "BookOpen",
      };
    }
    if (route.name === "course") {
      const course = catalog.courses.find(
        (item) => item.id === route.params.courseId,
      );
      if (course)
        return {
          path: "/learn/" + course.id,
          title: `Chặng ${course.number} · ${course.shortTitle}`,
          icon: course.icon,
        };
      return;
    }
    return pages[String(route.name)];
  }
  function restore(): PageTab[] {
    try {
      const saved = JSON.parse(storage?.getItem(storageKey) ?? "null");
      if (saved?.version !== 1 || !Array.isArray(saved.paths)) return [];
      const restored = new Map<string, PageTab>();
      for (const path of saved.paths.slice(-maxTabs)) {
        const tab = describePage(path);
        if (tab) restored.set(tab.path, tab);
      }
      return [...restored.values()];
    } catch {
      return [];
    }
  }
  const tabs = ref<PageTab[]>(restore());
  const activePath = computed(
    () => describePage(router.currentRoute.value.path)?.path,
  );
  function save() {
    try {
      storage?.setItem(
        storageKey,
        JSON.stringify({
          version: 1,
          paths: tabs.value.map((tab) => tab.path),
        }),
      );
    } catch {
      // Trình duyệt chặn lưu phiên vẫn có thể chuyển tab bình thường.
    }
  }
  const stop = watch(
    () => router.currentRoute.value.path,
    (path) => {
      const tab = describePage(path);
      if (!tab || tabs.value.some((item) => item.path === tab.path)) return;
      tabs.value = [...tabs.value, tab].slice(-maxTabs);
      save();
    },
    { immediate: true },
  );
  async function close(path: string) {
    const index = tabs.value.findIndex((tab) => tab.path === path);
    if (index < 0 || (tabs.value.length === 1 && path === "/")) return;
    if (path === activePath.value) {
      // Chuyển trang thành công rồi mới bỏ tab để tránh mất tab khi điều hướng bị hủy.
      const neighbor = tabs.value[index - 1] ?? tabs.value[index + 1];
      const failure = await router.replace(neighbor?.path ?? "/");
      if (failure) return;
    }
    tabs.value = tabs.value.filter((tab) => tab.path !== path);
    save();
  }
  function closeOthers() {
    tabs.value = tabs.value.filter((tab) => tab.path === activePath.value);
    save();
  }
  return { tabs, activePath, close, closeOthers, dispose: stop };
}

export function sessionTabStorage(): TabStorage | null {
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}
