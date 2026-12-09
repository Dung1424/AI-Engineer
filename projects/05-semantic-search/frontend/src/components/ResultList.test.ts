import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import ResultList from "./ResultList.vue";
import type { SearchResponse } from "../types";

const response: SearchResponse = {
  results: [
    {
      asset_id: "a",
      title: "<script>alert(1)</script>",
      kind: "text",
      snippet: "<img src=x onerror=alert(1)>",
      score: 0.75,
    },
  ],
  mode: "text",
  query: "x",
  source_id: null,
  revision: 1,
  fingerprint: "model",
  candidate_assets: 1,
  candidate_vectors: 2,
  dimension: 384,
  duration_ms: 300,
  metric: "cosine",
  aggregation: "max_chunk_score",
};
describe("Kết quả tìm", () => {
  it("hiển thị điểm thô và nội dung được escape", () => {
    const wrapper = mount(ResultList, { props: { response, disabled: false } });
    expect(wrapper.text()).toContain("0.750");
    expect(wrapper.text()).toContain("không phải xác suất đúng");
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.find("img").exists()).toBe(false);
    expect(wrapper.text()).toContain("<img src=x");
  });
  it("mở đúng tài nguyên và có trạng thái không vượt ngưỡng", async () => {
    const wrapper = mount(ResultList, { props: { response, disabled: false } });
    await wrapper.get(".result-card").trigger("click");
    expect(wrapper.emitted("open")?.[0]?.[0]).toEqual(response.results[0]);
    await wrapper.setProps({ response: { ...response, results: [] } });
    expect(wrapper.text()).toContain("Chưa có kết quả vượt ngưỡng");
  });
});
