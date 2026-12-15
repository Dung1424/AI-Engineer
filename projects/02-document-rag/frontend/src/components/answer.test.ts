import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import AnswerPanel from "./AnswerPanel.vue";
import IndexPanel from "./IndexPanel.vue";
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

it("từng ý từ model mở đúng bằng chứng, kể cả khi thứ tự nguồn khác thứ tự ý", async () => {
  const second = {
    ...source,
    chunk_id: "chunk-2",
    document_id: "doc-2",
    document_title: "Giao hàng",
    quote: "Giao hàng trong 2 ngày.",
  };
  const answer = {
    ...result(),
    mode: "cloudflare" as const,
    retrieval_backend: "cloudflare" as const,
    citations: [source, second],
    claims: [
      {
        text: "Giao hàng mất 2 ngày.",
        evidence: [{ chunk_id: "chunk-2", quote: "trong 2 ngày" }],
      },
      {
        text: "Đổi trả trong 7 ngày.",
        evidence: [{ chunk_id: "chunk-1", quote: "trong 7 ngày" }],
      },
    ],
  };
  const wrapper = mount(AnswerPanel, {
    props: { result: answer, outdated: false },
  });
  await wrapper.findAll(".claim-source")[0]!.trigger("click");
  expect(wrapper.emitted("source")?.[0]).toEqual([second]);
  await wrapper.findAll(".claim-source")[1]!.trigger("click");
  expect(wrapper.emitted("source")?.[1]).toEqual([source]);
});

it("văn bản và quote trong claim được hiển thị dạng text an toàn", () => {
  const answer = {
    ...result(),
    mode: "cloudflare" as const,
    claims: [
      {
        text: "<script>alert(1)</script>",
        evidence: [
          { chunk_id: source.chunk_id, quote: "<img src=x onerror=alert(1)>" },
        ],
      },
    ],
  };
  const wrapper = mount(AnswerPanel, {
    props: { result: answer, outdated: false },
  });
  expect(wrapper.find("script").exists()).toBe(false);
  expect(wrapper.find("img").exists()).toBe(false);
  expect(wrapper.get(".answer-claim").text()).toContain(
    "<script>alert(1)</script>",
  );
});

it("bảng thời gian phân biệt embedding, xếp hạng và HTTP, không nhận là thời gian suy luận riêng", () => {
  const answer = result();
  answer.diagnostics = {
    retrieval: { query_embedding_ms: 1, query_cache_hit: true, ranking_ms: 2 },
    generation: { http_total_ms: 1000, headers_ms: 990, body_read_ms: 10 },
  };
  const wrapper = mount(IndexPanel, {
    props: {
      workspace: null,
      system: null,
      busy: false,
      indexing: false,
      result: answer,
      open: true,
    },
  });
  expect(wrapper.text()).toContain("dùng cache");
  expect(wrapper.text()).toContain("Đến khi có headers");
  expect(wrapper.text()).toContain("1000 ms");
  expect(wrapper.text()).toContain("Chưa tách được thời gian xếp hàng");
});
