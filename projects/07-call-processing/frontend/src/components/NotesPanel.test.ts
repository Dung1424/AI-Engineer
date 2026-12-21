import { expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { report } from "../testFixtures";
import NotesPanel from "./NotesPanel.vue";

it("Hiển thị QA Scorecard, cảm xúc 3 chặng, citation nhảy đoạn và escape HTML an toàn", async () => {
  const wrapper = mount(NotesPanel, {
    props: {
      report: report(),
      historical: true,
      disabled: true,
      reviewNote: "",
      reviewStatus: "reviewed",
      reviewScore: null,
      canReview: false,
      isReviewerRole: true,
      exportLink: "/api/export",
      markdownExportLink: "/api/export?format=markdown",
      maskPii: false,
    },
  });

  // Tab mặc định: QA Scorecard + Cảm xúc khách hàng
  expect(wrapper.text()).toContain("88");
  expect(wrapper.text()).toContain("Chào hỏi & Lễ phép");
  expect(wrapper.text()).toContain("Tích cực · 82/100");
  await wrapper.find(".citations button").trigger("click");
  expect(wrapper.emitted("seek")).toEqual([[0]]);
  // Bản lịch sử không hiển thị form phê duyệt
  expect(wrapper.find("form").exists()).toBe(false);

  // Chuyển sang tab Tóm tắt & Việc cần làm: văn bản phải được escape an toàn
  const tabs = wrapper.findAll(".subtab-bar button");
  await tabs[1]!.trigger("click");
  expect(wrapper.find("script").exists()).toBe(false);
  expect(wrapper.text()).toContain("<script>alert(1)</script>");
  wrapper.unmount();
});

it("Vai trò nhân viên không thấy form chỉnh điểm QA", () => {
  const wrapper = mount(NotesPanel, {
    props: {
      report: report(),
      historical: false,
      disabled: false,
      reviewNote: "",
      reviewStatus: "reviewed",
      reviewScore: 88,
      canReview: false,
      isReviewerRole: false,
      exportLink: "/api/export",
    },
  });
  expect(wrapper.find("form").exists()).toBe(false);
  expect(wrapper.text()).toContain("Nhân viên");
  wrapper.unmount();
});
