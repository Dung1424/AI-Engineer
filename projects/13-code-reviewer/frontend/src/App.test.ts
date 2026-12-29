import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";
import App from "./App.vue";

const mockSamples = [
  {
    id: "pr-01-sqli-secret",
    title: "PR #101 — Thanh toán đơn hàng",
    description: "SQLi + Secret",
    badge: "vulnerable",
    expected_decision: "BLOCK",
    diff_preview_files: ["backend/payments.py"],
  },
];

const mockReport = {
  id: "rev_test_1",
  title: "PR #101 — Thanh toán đơn hàng",
  source_kind: "sample",
  created_at: "2026-12-28T03:00:00Z",
  ai_mode: "heuristic",
  model_used: "local-heuristic",
  score: 40,
  decision: "BLOCK",
  summary: "Phát hiện 1 lỗi nghiêm trọng cần chặn merge.",
  scanned_files_count: 1,
  files: [
    {
      path: "backend/payments.py",
      language: "python",
      added_count: 2,
      deleted_count: 0,
      hunks: [
        {
          header: "@@ -1,0 +1,2 @@",
          old_start: 1,
          new_start: 1,
          lines: [
            {
              kind: "add",
              old_line: null,
              new_line: 1,
              content: 'cursor.execute(f"SELECT * FROM orders WHERE id={order_id}")',
            },
          ],
        },
      ],
    },
  ],
  ast_impacts: [],
  findings: [
    {
      id: "f1",
      file: "backend/payments.py",
      line: 1,
      severity: "critical",
      category: "security",
      source: "static",
      rule_id: "SEC-002",
      title: "Nguy cơ SQL Injection",
      evidence: 'cursor.execute(f"SELECT * FROM orders WHERE id={order_id}")',
      explanation: "Dùng truy vấn tham số hóa.",
      suggested_patch: 'cursor.execute("SELECT * FROM orders WHERE id = ?", (order_id,))',
      verified: true,
    },
  ],
  dropped_hallucinations: 1,
  deduplicated_count: 0,
  timings: {
    t1_diff_ast_ms: 1.2,
    t2_static_ms: 0.8,
    t3_llm_ms: 2.1,
    t4_verify_ms: 0.4,
    total_ms: 4.5,
  },
  markdown_comment: "## Mây Guard Review: BLOCK",
};

const mockBenchmark = {
  total_cases: 6,
  passed_cases: 6,
  precision: 1.0,
  recall: 1.0,
  f1: 1.0,
  hallucinations_dropped: 0,
  cases: [
    {
      sample_id: "pr-01-sqli-secret",
      title: "PR #101",
      expected_rules: ["SEC-002"],
      matched_rules: ["SEC-002"],
      false_positives: 0,
      decision_expected: "BLOCK",
      decision_actual: "BLOCK",
      passed: true,
    },
  ],
};

describe("Mây Guard Web Studio (gọn 3 tab + upload repo)", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("hiện khu vực Tải Repo lên mặc định, chạy thử PR mẫu và mở tab Kỹ thuật chạy Benchmark", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        const method = init?.method ?? "GET";
        if (url.endsWith("/api/health/ready")) {
          return new Response(
            JSON.stringify({
              status: "ok",
              service: "may-guard-code-reviewer",
              cloudflare_ai_ready: false,
              model: "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
            }),
          );
        }
        if (url.endsWith("/api/samples")) {
          return new Response(JSON.stringify({ samples: mockSamples }));
        }
        if (url.endsWith("/api/reviews") && method === "GET") {
          return new Response(JSON.stringify({ reviews: [] }));
        }
        if (url.endsWith("/api/reviews") && method === "POST") {
          return new Response(JSON.stringify(mockReport));
        }
        if (url.includes("/api/benchmark/run")) {
          return new Response(JSON.stringify(mockBenchmark));
        }
        return new Response("{}", { status: 404 });
      }),
    );

    const wrapper = mount(App);
    await flushPromises();

    expect(wrapper.text()).toContain("Chọn thư mục Repo");
    expect(wrapper.text()).toContain("Tải Repo lên");

    const tryBtn = wrapper
      .findAll("button")
      .find((b) => b.text().includes("Chạy thử ngay"));
    expect(tryBtn).toBeTruthy();
    await tryBtn!.trigger("click");
    await flushPromises();

    expect(wrapper.text()).toContain("Chặn merge");
    expect(wrapper.text()).toContain("SEC-002");

    const detailsTab = wrapper
      .findAll("button")
      .find((b) => b.text().includes("Kỹ thuật & Lịch sử"));
    await detailsTab!.trigger("click");
    await flushPromises();

    const benchBtn = wrapper
      .findAll("button")
      .find((b) => b.text().includes("Chạy Benchmark"));
    await benchBtn!.trigger("click");
    await flushPromises();

    expect(wrapper.text()).toContain("6/6");
    expect(wrapper.text()).toContain("100%");
  });
});
