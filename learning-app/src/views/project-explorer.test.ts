import { readFileSync } from "node:fs";
import { afterEach, expect, it, vi } from "vitest";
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
afterEach(() => {
  wrappers.splice(0).forEach((wrapper) => wrapper.unmount());
  vi.restoreAllMocks();
});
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
    if (guide.purposeStory) {
      const story = wrapper.get(".purpose-story");
      expect(story.text()).toContain(guide.purposeStory.introduction);
      for (const part of guide.purposeStory.sections) {
        expect(story.text()).toContain(part.title);
        for (const paragraph of part.paragraphs)
          expect(story.text()).toContain(paragraph);
      }
      expect(story.text()).not.toMatch(
        /M[0-7]|local|ActorContext|backend|frontend/,
      );
      expect(wrapper.find(".purpose-change").exists()).toBe(false);
      expect(wrapper.find(".purpose-terms").exists()).toBe(false);
    } else {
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
    }
    await section(wrapper, "Luồng hoạt động").trigger("click");
    await flushPromises();
    expect(router.currentRoute.value.query.section).toBe("flow");
    if (guide.flowStory) {
      const story = wrapper.get(".flow-story");
      for (const chapter of guide.flowStory.chapters)
        expect(story.text()).toContain(
          guide.flows[chapter.flowIndex]!.steps[0]!.narrative![0],
        );
      const firstFlow = guide.flows[guide.flowStory.chapters[0]!.flowIndex]!;
      expect(
        story.get(".flow-story-code .explorer-source").attributes("href"),
      ).toBe("/read/" + firstFlow.steps[0]!.file);
      expect(wrapper.find(".explorer-flow-switch").exists()).toBe(false);
      if (guide.runGuide) {
        await section(wrapper, "Chạy dự án").trigger("click");
        await flushPromises();
        const run = wrapper.get('[aria-label="Chạy dự án"]');
        expect(run.get(".run-command code").text()).toBe(
          guide.runGuide.command,
        );
        expect(
          run
            .findAll(".run-separate .run-command code")
            .map((item) => item.text()),
        ).toEqual(guide.runGuide.terminals.map((item) => item.command));
        expect(run.get(".run-separate").attributes("open")).toBeUndefined();
        if (guide.runGuide.portReset) {
          const commands = run
            .findAll(".run-port-reset code")
            .map((item) => item.text());
          expect(commands).toEqual([
            guide.runGuide.portReset.stopCommand,
            guide.runGuide.portReset.checkCommand,
            guide.runGuide.command,
          ]);
          const writeText = vi
            .spyOn(navigator.clipboard, "writeText")
            .mockResolvedValue(undefined);
          const resetBlocks = run.findAll(".run-port-reset .command-block");
          await resetBlocks[0]!.get("button").trigger("click");
          await flushPromises();
          expect(writeText).toHaveBeenLastCalledWith(
            guide.runGuide.portReset.stopCommand,
          );
          expect(resetBlocks[0]!.get("button").text()).toContain("Đã sao chép");
          writeText.mockRejectedValueOnce(new Error("clipboard denied"));
          await resetBlocks[1]!.get("button").trigger("click");
          await flushPromises();
          expect(resetBlocks[1]!.get('[role="alert"]').text()).toContain(
            "Chưa sao chép được",
          );
          expect(resetBlocks[1]!.get("button").text()).not.toContain(
            "Đã sao chép",
          );
        }
        expect(run.find(".explorer-exercises").exists()).toBe(false);
        expect(run.find(".explorer-troubleshooting").exists()).toBe(false);
        expect(run.get(".run-setup-link").attributes("href")).toBe(
          "/read/" + project.introPath,
        );
      }
      return;
    }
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
    guideFor("05-semantic-search")!.purposeStory!.title,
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
  const firstGuide = guideFor(catalog.projects[0]!.id)!;
  expect(wrapper.get(".flow-story-section h4").text()).toBe(
    firstGuide.flows[firstGuide.flowStory!.chapters[0]!.flowIndex]!.steps[0]!
      .title,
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
  expect(wrapper.find(".explorer-purpose").exists()).toBe(true);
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
  expect(wrapper.get(".plan-phase-detail").attributes("aria-label")).toBe(
    "Chi tiết mốc M6",
  );
  expect(wrapper.get(".plan-phase-detail").text()).toContain(
    "44 tình huống phát triển",
  );
  await wrapper.findAll(".plan-phases button")[0]!.trigger("click");
  expect(
    wrapper.get(".plan-phase-detail .plan-progress-note").text(),
  ).toContain(blueprint.phases[0]!.statusNote);
  expect(
    wrapper.get(".plan-phase-detail .plan-progress-note a").attributes("href"),
  ).toBe("/read/" + blueprint.phases[0]!.reportPath);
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

it("kiến trúc repo 01 đọc liền từ tổng thể, thư mục đến lớp và mở đúng file thật", async () => {
  const { wrapper, router } = await setup(
    "/projects/01-customer-support-chatbot?section=code",
  );
  const blueprint = blueprintFor("01-customer-support-chatbot")!;
  const architecture = blueprint.architecture!;
  expect(wrapper.find(".blueprint-class-list").exists()).toBe(false);
  expect(
    wrapper.findAll(".architecture-section > h3").map((item) => item.text()),
  ).toEqual([
    "1. Kiến trúc tổng thể",
    "2. Cấu trúc code",
    "3. Các lớp và quan hệ phụ thuộc",
  ]);
  expect(wrapper.findAll(".diagram-preview")).toHaveLength(2);
  expect(
    wrapper.get(".architecture-reference").attributes("open"),
  ).toBeUndefined();
  expect(
    wrapper.get("#architecture-overview").element.parentElement!.textContent,
  ).toContain(architecture.introduction);
  for (const group of architecture.folders)
    expect(
      wrapper.get("#architecture-code").element.parentElement!.textContent,
    ).toContain(group.title);
  const rows = wrapper.findAll(".architecture-class-group tbody tr");
  const units = architecture.groups.flatMap((group) => group.units);
  expect(rows).toHaveLength(units.length);
  for (const unit of units) {
    const row = rows.find((item) => item.get("th code").text() === unit.name)!;
    expect(row.text()).toContain(unit.responsibility);
    expect(row.get("a").attributes("href")).toBe("/read/" + unit.file);
  }
  expect(
    wrapper
      .find('.architecture-class-group a[href$="services/reply_validator.py"]')
      .exists(),
  ).toBe(true);
  const source = wrapper.get(
    '.architecture-class-group a[href$="services/bounded_chat.py"]',
  );
  await source.trigger("click");
  await flushPromises();
  expect(router.currentRoute.value.name).toBe("reader");
});

it("repo 01 hiển thị toàn bộ hành trình trong một bài, không phải đổi trang hoặc chọn luồng", async () => {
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
  expect(wrapper.findAll(".flow-story")).toHaveLength(1);
  expect(wrapper.find(".explorer-flow-switch").exists()).toBe(false);
  expect(story().findAll(".flow-chapter")).toHaveLength(3);
  expect(story().findAll(".flow-story-section")).toHaveLength(15);
  expect(story().text()).toContain(
    guideFor("01-customer-support-chatbot")!.flowStory!.background,
  );
  expect(story().text()).not.toContain("Backend tính tiền và lưu đơn");
  expect(
    story()
      .findAll(".flow-chapter > h3")
      .map((item) => item.text()),
  ).toEqual(
    guideFor("01-customer-support-chatbot")!.flowStory!.chapters.map(
      (item) => item.title,
    ),
  );
  expect(story().get(".flow-story-code").attributes("open")).toBeUndefined();
  expect(story().find(".flow-diagram-details").exists()).toBe(false);
  expect(story().findAll(".diagram-preview")).toHaveLength(6);
  expect(
    story()
      .findAll(".flow-chapter")[0]!
      .findAll(".flow-story-section")[1]!
      .find(".diagram-preview")
      .exists(),
  ).toBe(true);
  expect(story().text()).toContain("30 phút");
  expect(story().text()).toContain("gọi AI 0 lần");
  expect(story().text()).toContain("ticket, một phiếu theo dõi");
  expect(story().text()).toContain("Lan");
  expect(
    story()
      .findAll(".flow-chapter")
      .every((item) => item.isVisible()),
  ).toBe(true);
  expect(story().text()).toContain("xác nhận lại");
  await story().get(".flow-story-code .explorer-source").trigger("click");
  await flushPromises();
  expect(wrapper.find(".flow-story").exists()).toBe(false);
});
