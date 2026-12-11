import { mount, flushPromises, type VueWrapper } from "@vue/test-utils";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import ProjectDiagram from "./ProjectDiagram.vue";
import { renderDiagram } from "../services/diagrams";
vi.mock("../services/diagrams", () => ({ renderDiagram: vi.fn() }));
const definition = {
  title: "Sơ đồ cuộc gọi",
  description: "JobManager ghi kết quả qua repository.",
  source: 'flowchart TD\nA["Vue"] --> B["API"]',
};
const svg =
  '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 400"><text>Vue → API</text></svg>';
let wrapper: VueWrapper;
beforeEach(() => {
  vi.mocked(renderDiagram).mockReset().mockResolvedValue(svg);
  HTMLDialogElement.prototype.showModal = function () {
    this.setAttribute("open", "");
  };
  HTMLDialogElement.prototype.close = function () {
    this.removeAttribute("open");
  };
});
afterEach(() => {
  wrapper?.unmount();
  document.body.innerHTML = "";
});
function button(name: string) {
  return wrapper.get(`[aria-label="${name}"]`);
}
it("hiện SVG có nhãn, zoom đổi kích thước; mở/đóng khung lớn không nhân đôi SVG", async () => {
  wrapper = mount(ProjectDiagram, {
    props: { definition },
    attachTo: document.body,
  });
  await flushPromises();
  expect(wrapper.find('[role="alert"]').exists()).toBe(false);
  expect(wrapper.get('svg[role="img"]').attributes("aria-label")).toBe(
    definition.title,
  );
  const initial = wrapper.get(".project-diagram-stage").attributes("style");
  await button("Phóng lớn sơ đồ").trigger("click");
  expect(wrapper.get(".project-diagram-stage").attributes("style")).not.toBe(
    initial,
  );
  await button("Mở sơ đồ phóng to").trigger("click");
  await flushPromises();
  expect(wrapper.get("dialog").attributes("open")).toBe("");
  expect(wrapper.find('dialog svg[role="img"]').exists()).toBe(true);
  expect(wrapper.findAll('svg[role="img"]')).toHaveLength(1);
  await wrapper.get("dialog").trigger("cancel");
  await flushPromises();
  expect(wrapper.get("dialog").attributes("open")).toBeUndefined();
  expect(wrapper.findAll('svg[role="img"]')).toHaveLength(1);
});
it("render lỗi có retry và chuyển luồng không giữ sơ đồ cũ", async () => {
  vi.mocked(renderDiagram).mockRejectedValueOnce(new Error("parse failed"));
  wrapper = mount(ProjectDiagram, { props: { definition } });
  await flushPromises();
  expect(wrapper.get('[role="alert"]').text()).toContain("Chưa hiển thị được");
  await wrapper.get('[role="alert"] button').trigger("click");
  await flushPromises();
  expect(wrapper.get('svg[role="img"]').text()).toContain("Vue");
  let finish!: (value: string) => void;
  vi.mocked(renderDiagram).mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  await wrapper.setProps({
    definition: {
      ...definition,
      title: "Luồng mới",
      source: "flowchart TD\nX-->Y",
    },
  });
  expect(wrapper.find('svg[role="img"]').exists()).toBe(false);
  expect(wrapper.get('[role="status"]').text()).toContain("Đang vẽ");
  finish(svg.replace("Vue → API", "X → Y"));
  await flushPromises();
  expect(wrapper.get('svg[role="img"]').attributes("aria-label")).toBe(
    "Luồng mới",
  );
});
