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
      snippet: "<img src=x onerror=alert(1)> Chính sách đổi trả",
      tags: ["chính sách"],
      score: 0.75,
      matched_terms: ["đổi trả"],
    },
  ],
  mode: "text",
  strategy: "hybrid",
  query: "đổi trả",
  source_id: null,
  revision: 1,
  fingerprint: "model",
  candidate_assets: 1,
  candidate_vectors: 2,
  dimension: 384,
  duration_ms: 18,
  metric: "hybrid_rrf",
  aggregation: "max_chunk_score",
  translation: {
    original: "bông hoa màu hồng",
    translated: "pink flower",
    used: true,
    provider: "cloudflare",
    latency_ms: 90,
  },
};

describe("Kết quả tìm", () => {
  it("hiển thị điểm phần trăm, highlight an toàn không bị XSS và hiện thông báo dịch CLIP", () => {
    const wrapper = mount(ResultList, { props: { response, disabled: false } });
    expect(wrapper.text()).toContain("75%");
    expect(wrapper.text()).toContain("pink flower");
    expect(wrapper.text()).toContain("không phải xác suất đúng tuyệt đối");
    expect(wrapper.find("script").exists()).toBe(false);
    expect(wrapper.find("img").exists()).toBe(false);
    expect(wrapper.text()).toContain("<img src=x");
    expect(wrapper.find("mark").text().toLowerCase()).toBe("đổi trả");
  });

  it("mở đúng tài nguyên, hiển thị trạng thái lọc tự động và nút xem tất cả", async () => {
    const wrapper = mount(ResultList, { props: { response, disabled: false } });
    await wrapper.get(".result-card").trigger("click");
    expect(wrapper.emitted("open")?.[0]?.[0]).toEqual(response.results[0]);
    await wrapper.setProps({
      response: {
        ...response,
        results: [],
        auto_filtered: true,
        applied_min_score: 0.32,
      },
    });
    expect(wrapper.text()).toContain("Không tìm thấy kết quả đủ liên quan");
    expect(wrapper.text()).toContain("32%");
    await wrapper.get(".empty-results button").trigger("click");
    expect(wrapper.emitted("showAll")).toHaveLength(1);
  });
});
