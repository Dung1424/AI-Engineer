import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it } from "vitest";
import { mount, flushPromises, type VueWrapper } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import type { Catalog } from "../types";
import { catalogKey } from "../context";
import { guideFor } from "../services/project-guides";
import ProjectDetailView from "../views/ProjectDetailView.vue";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;

const wrappers: VueWrapper[] = [];
afterEach(() => {
  wrappers.splice(0).forEach((w) => w.unmount());
});

describe("LiveFlowCanvas tích hợp trong tab Luồng hoạt động của cả 12 Repo", () => {
  it.each(catalog.projects)(
    "hiển thị sơ đồ luồng động phát sáng và tương tác chuyển nhánh/bước cho $id",
    async (project) => {
      const router = createRouter({
        history: createMemoryHistory(),
        routes: [
          { path: "/projects", name: "projects", component: { template: "<div />" } },
          { path: "/projects/:projectId", name: "project", component: ProjectDetailView },
          { path: "/read/:path(.*)", name: "reader", component: { template: "<div />" } },
        ],
      });
      await router.push(`/projects/${project.id}?section=flow`);
      await router.isReady();

      const wrapper = mount(ProjectDetailView, {
        global: {
          plugins: [router],
          provide: { [catalogKey as symbol]: catalog },
          stubs: {
            ProjectDiagram: { template: "<div />" },
          },
        },
      });
      wrappers.push(wrapper);
      await flushPromises();

      expect(wrapper.find(".flow-workbench").exists()).toBe(true);
      expect(wrapper.find(".flow-workbench-left").exists()).toBe(true);
      expect(wrapper.find(".flow-workbench-right").exists()).toBe(true);
      const stage = wrapper.find(".live-flow-stage");
      expect(stage.exists()).toBe(true);
      expect(stage.find("canvas.lfs-canvas").exists()).toBe(true);
      expect(stage.find(".lf-stack-grid").exists()).toBe(true);
      expect(stage.findAll(".lf-mode-tag").length).toBeGreaterThanOrEqual(1);

      const guide = guideFor(project.id)!;
      const expectedBranches = guide.flowStory?.chapters.length ?? guide.flows.length;
      const pills = stage.findAll(".lf-pill");
      expect(pills).toHaveLength(expectedBranches);

      const nodes = stage.findAll(".lf-node");
      expect(nodes.length).toBeGreaterThanOrEqual(1);

      // Bấm đổi sang nhánh thứ 2 nếu repo có nhiều hơn 1 nhánh
      if (pills.length > 1) {
        await pills[1]!.trigger("click");
        await flushPromises();
        expect(pills[1]!.classes()).toContain("active");
      }

      // Bấm nút dẫn tới bước bên dưới → phần tử đích được spotlight
      const jumpBtn = stage.find(".lf-action-primary");
      expect(jumpBtn.exists()).toBe(true);
      await jumpBtn.trigger("click");
      await flushPromises();
    },
  );
});
