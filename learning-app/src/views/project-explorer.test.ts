import { readFileSync } from "node:fs";
import { afterEach, expect, it } from "vitest";
import { mount, flushPromises, type VueWrapper } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import type { Catalog } from "../types";
import { catalogKey } from "../context";
import { guideFor } from "../services/project-guides";
import { blueprintFor } from "../services/project-blueprints";
import ProjectDetailView from "./ProjectDetailView.vue";
import ProjectsView from "./ProjectsView.vue";

const catalog = JSON.parse(
  readFileSync("public/content/catalog.json", "utf8"),
) as Catalog;
const wrappers: VueWrapper[] = [];
afterEach(() => wrappers.splice(0).forEach((wrapper) => wrapper.unmount()));
async function setup(path: string, list = false) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/projects", name: "projects", component: ProjectsView },
      {
        path: "/projects/:projectId",
        name: "project",
        component: ProjectDetailView,
      },
      {
        path: "/read/:path(.*)",
        name: "reader",
        component: { template: "<div />" },
      },
    ],
  });
  await router.push(path);
  await router.isReady();
  const wrapper = mount(list ? ProjectsView : ProjectDetailView, {
    global: {
      plugins: [router],
      provide: { [catalogKey as symbol]: catalog },
      stubs: {
        ProjectDiagram: {
          props: ["definition"],
          template: '<div class="diagram-preview">{{ definition.title }}</div>',
        },
      },
    },
  });
  wrappers.push(wrapper);
  await flushPromises();
  return { wrapper, router };
}
function section(wrapper: VueWrapper, name: string) {
  return wrapper
    .get('[aria-label="Các phần khám phá dự án"]')
    .findAll("button")
    .find((button) => button.text() === name)!;
}
it("bấm repo từ danh sách mở trang khám phá, không đưa thẳng vào trình đọc Markdown", async () => {
  const { wrapper, router } = await setup("/projects", true);
  const links = wrapper.findAll(".project-links .primary-button");
  expect(links).toHaveLength(10);
  expect(links[0]!.attributes("href")).toBe(
    "/projects/" + catalog.projects[0]!.id,
  );
  await links[0]!.trigger("click");
  await flushPromises();
  expect(router.currentRoute.value.name).toBe("project");
});
it.each(catalog.projects)(
  "$title có tình huống, luồng tương tác và code đúng repo",
  async (project) => {
    const { wrapper, router } = await setup("/projects/" + project.id);
    const guide = guideFor(project.id)!;
    expect(wrapper.get("h1").text()).toBe(project.title);
    expect(wrapper.find(".prose").exists()).toBe(false);
    expect(wrapper.get(".explorer-purpose").text()).toContain(
      guide.intent.problem,
    );
    expect(wrapper.get(".purpose-change").text()).toContain(
      guide.intent.assisted,
    );
    expect(wrapper.get(".purpose-learning").text()).toContain(
      guide.intent.aiRole,
    );
    expect(wrapper.get(".purpose-learning").text()).toContain(
      guide.intent.learningGoal,
    );
    expect(wrapper.get(".purpose-terms").attributes("open")).toBeUndefined();
    expect(wrapper.get(".explorer-scenario").text()).toContain(
      guide.scenario.verify,
    );
    await section(wrapper, "Luồng hoạt động").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.query.section).toBe("flow");
    if (guide.flows[0]!.steps[0]!.narrative) {
      expect(wrapper.get(".flow-story").text()).toContain(
        guide.flows[0]!.steps[0]!.narrative[0],
      );
      expect(wrapper.find(".explorer-steps").exists()).toBe(false);
      expect(
        wrapper.get(".flow-story-code .explorer-source").attributes("href"),
      ).toBe("/read/" + guide.flows[0]!.steps[0]!.file);
      await wrapper
        .findAll(".explorer-flow-switch button")[1]!
        .trigger("click");
      expect(wrapper.get(".flow-story").text()).toContain(
        guide.flows[1]!.steps[0]!.narrative![0],
      );
      return;
    }
    expect(wrapper.get(".explorer-step-detail").text()).toContain(
      guide.flows[0]!.steps[0]!.input,
    );
    await wrapper.findAll(".explorer-steps button")[1]!.trigger("click");
    expect(wrapper.get(".explorer-step-detail").text()).toContain(
      guide.flows[0]!.steps[1]!.why,
    );
    expect(wrapper.get(".explorer-source").attributes("href")).toBe(
      "/read/" + guide.flows[0]!.steps[1]!.file,
    );
    if (guide.flows.length > 1) {
      await wrapper
        .findAll(".explorer-flow-switch button")[1]!
        .trigger("click");
      expect(wrapper.get(".explorer-step-detail").text()).toContain(
        guide.flows[1]!.steps[0]!.title,
      );
    }
  },
);
it("liên kết phân biệt bài toán mở đúng repo liên quan ở phần mục đích", async () => {
  const { wrapper, router } = await setup("/projects/02-document-rag");
  await wrapper.get(".purpose-comparison a").trigger("click");
  await flushPromises();
  expect(router.currentRoute.value.fullPath).toBe(
    "/projects/05-semantic-search",
  );
  expect(wrapper.get(".explorer-purpose").text()).toContain(
    guideFor("05-semantic-search")!.intent.problem,
  );
});
it("kiến trúc, dữ liệu, tự kiểm và liên kết nguồn mở đúng nơi; đổi repo reset bước", async () => {
  const project = catalog.projects[9]!;
  const guide = guideFor(project.id)!;
  const { wrapper, router } = await setup(
    "/projects/" + project.id + "?section=code",
  );
  await wrapper.findAll(".explorer-layer-map button")[4]!.trigger("click");
  expect(wrapper.get(".explorer-layer-detail").text()).toContain(
    guide.layers[4]!.role,
  );
  expect(wrapper.get(".explorer-code-files a").attributes("href")).toBe(
    "/read/" + guide.layers[4]!.files[0]!.path,
  );
  await section(wrapper, "Dữ liệu & AI").trigger("click");
  await flushPromises();
  expect(wrapper.get(".explorer-model-status").text()).toContain(
    "chưa kiểm inference thật",
  );
  expect(wrapper.get(".explorer-storage").text()).toContain(
    "checkpoints.sqlite3",
  );
  await section(wrapper, "Chạy thử & tự kiểm").trigger("click");
  await flushPromises();
  expect(wrapper.findAll(".explorer-exercises article")).toHaveLength(3);
  const answer = wrapper.get(".explorer-exercises details");
  expect(answer.attributes("open")).toBeUndefined();
  await answer.get("summary").trigger("click");
  expect(answer.text()).toContain(guide.practice[0]!.explanation);
  await router.push("/projects/" + catalog.projects[0]!.id + "?section=flow");
  await flushPromises();
  expect(wrapper.get(".flow-story-section h3").text()).toBe(
    guideFor(catalog.projects[0]!.id)!.flows[0]!.steps[0]!.title,
  );
  expect(wrapper.get("h1").text()).toBe(catalog.projects[0]!.title);
});
it("URL không tồn tại không mở nhầm repo đầu tiên; section lạ về tổng quan", async () => {
  const { wrapper, router } = await setup("/projects/missing");
  expect(wrapper.get("h1").text()).toBe("Chưa tìm thấy dự án này");
  await router.push(
    "/projects/" + catalog.projects[0]!.id + "?section=unexpected",
  );
  await flushPromises();
  expect(wrapper.find(".explorer-scenario").exists()).toBe(true);
});

it("repo 01 thay tab dữ liệu bằng kế hoạch, giữ liên kết cũ và đọc đúng từng mốc", async () => {
  const { wrapper, router } = await setup(
    "/projects/01-customer-support-chatbot?section=data&from=history",
  );
  const blueprint = blueprintFor("01-customer-support-chatbot")!;
  expect(router.currentRoute.value.query).toEqual({
    section: "plan",
    from: "history",
  });
  expect(
    wrapper.get('[aria-label="Các phần khám phá dự án"]').text(),
  ).toContain("Kế hoạch triển khai");
  expect(
    wrapper.get('[aria-label="Các phần khám phá dự án"]').text(),
  ).not.toContain("Dữ liệu & AI");
  expect(wrapper.findAll(".plan-phases button")).toHaveLength(8);
  expect(wrapper.get(".plan-progress-note").text()).toContain(
    blueprint.phases[0]!.statusNote,
  );
  expect(wrapper.get(".plan-progress-note a").attributes("href")).toBe(
    "/read/" + blueprint.phases[0]!.reportPath,
  );
  expect(wrapper.get(".plan-phase-detail").text()).toContain(
    blueprint.phases[0]!.acceptance,
  );
  await wrapper.findAll(".plan-phases button")[4]!.trigger("click");
  expect(wrapper.get(".plan-phase-detail").text()).toContain(
    "ReplyPlan.blocks",
  );
  expect(wrapper.get(".plan-acceptance").text()).toContain(
    blueprint.phases[4]!.acceptance,
  );
  await wrapper.findAll(".plan-phases button")[6]!.trigger("click");
  expect(wrapper.get(".plan-tasks").text()).toContain("120 lượt logic");
  expect(wrapper.get(".blueprint-document").attributes("href")).toBe(
    "/read/" + blueprint.sourcePath,
  );
});

it("kiến trúc repo 01 dùng lớp thật trong kế hoạch, chỉ file hiện có mới có liên kết", async () => {
  const { wrapper, router } = await setup(
    "/projects/01-customer-support-chatbot?section=code",
  );
  const blueprint = blueprintFor("01-customer-support-chatbot")!;
  expect(wrapper.find(".explorer-layer-map").exists()).toBe(false);
  expect(wrapper.get(".blueprint-design-note").text()).toContain(
    "kiến trúc đích",
  );
  expect(wrapper.findAll(".blueprint-class-list button")).toHaveLength(
    blueprint.layers.length,
  );
  const index = blueprint.layers.findIndex(
    (layer) => layer.id === "orchestrator",
  );
  await wrapper
    .findAll(".blueprint-class-list button")
    [index]!.trigger("click");
  expect(wrapper.get(".blueprint-class-detail h3").text()).toBe(
    "BoundedChatProvider",
  );
  expect(wrapper.get(".blueprint-boundary").text()).toContain(
    blueprint.layers[index]!.boundary,
  );
  expect(wrapper.find(".blueprint-files-planned").exists()).toBe(false);
  const replyIndex = blueprint.layers.findIndex(
    (layer) => layer.id === "reply",
  );
  await wrapper
    .findAll(".blueprint-class-list button")
    [replyIndex]!.trigger("click");
  expect(wrapper.find(".blueprint-files-planned").exists()).toBe(false);
  expect(wrapper.find('a[href$="services/reply_validator.py"]').exists()).toBe(
    true,
  );
  await wrapper
    .findAll(".blueprint-class-list button")
    [index]!.trigger("click");
  const source = wrapper.get(
    '.blueprint-files a[href$="services/bounded_chat.py"]',
  );
  expect(source.attributes("href")).toBe(
    "/read/projects/01-customer-support-chatbot/backend/src/support_chat/services/bounded_chat.py",
  );
  await source.trigger("click");
  await flushPromises();
  expect(router.currentRoute.value.name).toBe("reader");
});

it("repo 01 kể luồng liền mạch, giải nghĩa trong đoạn văn và đổi bài theo luồng", async () => {
  const { wrapper } = await setup(
    "/projects/01-customer-support-chatbot?section=flow",
  );
  const story = () =>
    wrapper.get('[aria-label="Bài giải thích luồng hoạt động"]');
  expect(story().text()).toContain("request_id, tức mã nhận diện lần gửi");
  expect(story().text()).toContain("Intent nghĩa là ý định");
  expect(wrapper.find(".flow-step-terms").exists()).toBe(false);
  expect(wrapper.find(".explorer-input-output").exists()).toBe(false);
  expect(wrapper.find(".explorer-step-controls").exists()).toBe(false);
  expect(story().findAll(".flow-story-section")).toHaveLength(6);
  expect(story().get(".flow-story-code").attributes("open")).toBeUndefined();
  expect(
    story().get(".flow-diagram-details").attributes("open"),
  ).toBeUndefined();
  await wrapper.findAll(".explorer-flow-switch button")[2]!.trigger("click");
  expect(story().text()).toContain("ticket, một phiếu theo dõi");
  expect(story().text()).toContain("Lan");
  expect(story().findAll(".flow-story-section")).toHaveLength(5);
  expect(story().text()).not.toContain("Giả sử bạn đã đăng nhập và hỏi");
  await story().get(".flow-story-code .explorer-source").trigger("click");
  await flushPromises();
  expect(wrapper.find(".flow-story").exists()).toBe(false);
});
