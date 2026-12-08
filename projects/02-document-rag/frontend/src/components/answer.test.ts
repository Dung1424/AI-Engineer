import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import AnswerPanel from "./AnswerPanel.vue";
import type { AnswerResult, Evidence } from "../types";
const source: Evidence = {
  chunk_id: "chunk-1",
  document_id: "doc",
  document_title: "Đổi trả",
  document_sha256: "hash",
  page: 1,
  start: 0,
  end: 20,
  quote: "Được đổi trả trong 7 ngày.",
  score: 0.8,
};
function result(): AnswerResult {
  return {
    id: "qa",
    question: "Đổi trả bao lâu?",
    mode: "extractive",
    retrieval_backend: "tfidf",
    index_id: "index",
    corpus_revision: 1,
    answer: "<img src=x onerror=alert(1)>",
    abstained: false,
    citations: [source],
    retrieved: [source],
    context_ids: ["chunk-1"],
    parameters: {
      question: "Đổi trả?",
      mode: "extractive",
      top_k: 3,
      min_score: 0.18,
      document_ids: [],
      request_id: "request-id-001",
    },
    trace: [],
    duration_ms: 10,
    created_at: "today",
    completed_at: "today",
    replayed: false,
  };
}
describe("Trả lời và nguồn", () => {
  it("không render HTML do model sinh", () => {
    const wrapper = mount(AnswerPanel, {
      props: { result: result(), outdated: false },
    });
    expect(wrapper.find("img").exists()).toBe(false);
    expect(wrapper.text()).toContain("<img src=x onerror=alert(1)>");
  });
  it("mở nguồn trả đúng chunk đã chọn", async () => {
    const wrapper = mount(AnswerPanel, {
      props: { result: result(), outdated: false },
    });
    await wrapper.get(".citation-card").trigger("click");
    expect(wrapper.emitted("source")?.[0]).toEqual([source]);
  });
  it("phân biệt đoạn tìm thấy với đoạn vào context", async () => {
    const answer = result();
    answer.context_ids = [];
    const wrapper = mount(AnswerPanel, {
      props: { result: answer, outdated: true },
    });
    await wrapper.findAll(".result-tabs>button")[1]!.trigger("click");
    expect(wrapper.text()).toContain("Không vào context");
    expect(wrapper.text()).toContain("Kho hiện tại đã thay đổi");
  });
});
