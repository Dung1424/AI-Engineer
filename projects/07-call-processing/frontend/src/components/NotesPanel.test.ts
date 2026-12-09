import { expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { report } from "../testFixtures";
import NotesPanel from "./NotesPanel.vue";
it("Văn bản được escape, citation chọn đúng đoạn và lịch sử không có form đối chiếu", async () => {
  const wrapper = mount(NotesPanel, {
    props: {
      report: report(),
      historical: true,
      disabled: true,
      reviewNote: "",
      reviewStatus: "reviewed",
      canReview: false,
      exportLink: "/api/export",
    },
  });
  expect(wrapper.find("script").exists()).toBe(false);
  expect(wrapper.text()).toContain("<script>alert(1)</script>");
  await wrapper.find(".citations button").trigger("click");
  expect(wrapper.emitted("seek")).toEqual([[0]]);
  expect(wrapper.find("form").exists()).toBe(false);
  wrapper.unmount();
});
