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

it("Bản hiện hành luôn mở form phê duyệt & hiệu chỉnh điểm QA", async () => {
  const wrapper = mount(NotesPanel, {
    props: {
      report: report(),
      historical: false,
      disabled: false,
      reviewNote: "Đã nghe lại đoạn 1, chốt điểm QA.",
      reviewStatus: "reviewed",
      reviewScore: 90,
      canReview: true,
      exportLink: "/api/export",
    },
  });
  expect(wrapper.find("form.review-form").exists()).toBe(true);
  await wrapper.find("form.review-form").trigger("submit");
  expect(wrapper.emitted("review")).toHaveLength(1);
  wrapper.unmount();
});

it("Hiển thị tên bộ tiêu chí QA và hộp cảnh báo vi phạm điểm liệt có dẫn chứng", async () => {
  const fatalReport = report();
  fatalReport.qa_score = 0;
  fatalReport.content.agent_scorecard = {
    ...fatalReport.content.agent_scorecard!,
    rubric_name: "Tư vấn & Bán hàng (Sales)",
    total_score: 0,
    grade: "Điểm liệt (Fatal)",
    fatal_violations: [
      {
        key: "false_promise",
        label: "Cam kết sai sự thật để chốt đơn",
        reason: "Nhân viên hứa hoàn tiền trọn đời trái chính sách.",
        citations: [{ segment_id: 0, quote: "Nội dung nguồn v1." }],
      },
    ],
  };

  const wrapper = mount(NotesPanel, {
    props: {
      report: fatalReport,
      historical: true,
      disabled: true,
      reviewNote: "",
      reviewStatus: "reviewed",
      reviewScore: null,
      canReview: false,
      exportLink: "/api/export",
    },
  });

  expect(wrapper.text()).toContain("Tư vấn & Bán hàng (Sales)");
  expect(wrapper.text()).toContain("VI PHẠM ĐIỂM LIỆT");
  expect(wrapper.text()).toContain("Cam kết sai sự thật để chốt đơn");
  await wrapper.find(".fatal-alert-box .citations button").trigger("click");
  expect(wrapper.emitted("seek")).toEqual([[0]]);
  wrapper.unmount();
});
