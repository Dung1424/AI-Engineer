import { expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import ProposalPanel from "./ProposalPanel.vue";
import { run } from "../testFixtures";
it("Chỉ nút duyệt chủ động mới phát quyết định, và khóa khi đang gửi", async () => {
  const wrapper = mount(ProposalPanel, {
    props: { run: run(), locked: false },
  });
  expect(wrapper.emitted("decide")).toBeUndefined();
  await wrapper.find("button.primary").trigger("click");
  expect(wrapper.emitted("decide")).toEqual([["approve"]]);
  await wrapper.setProps({ locked: true });
  expect(wrapper.find("button.primary").attributes("disabled")).toBeDefined();
  await wrapper.setProps({ run: run("run-1", "completed") });
  expect(wrapper.find("button.primary").exists()).toBe(false);
});
it("Nội dung model được hiển thị như văn bản", () => {
  const value = run();
  value.proposal.draft_note = "<img src=x onerror=alert(1)>";
  const wrapper = mount(ProposalPanel, {
    props: { run: value, locked: false },
  });
  const textareas = wrapper.findAll("textarea");
  expect((textareas[1]!.element as HTMLTextAreaElement).value).toBe(
    "<img src=x onerror=alert(1)>",
  );
  expect(wrapper.find("img").exists()).toBe(false);
});
