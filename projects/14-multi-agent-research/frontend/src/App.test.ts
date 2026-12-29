import { describe, expect, it, vi } from "vitest";
import { mount, flushPromises } from "@vue/test-utils";
import App from "./App.vue";

describe("Mây Research — Mini Anthropic Orchestrator–Worker Studio", () => {
  it("hiển thị phiên nghiên cứu với Subagent động, tỷ lệ nén ngữ cảnh, Báo cáo & Composer mở", async () => {
    const sampleRecord = {
      run_id: "res-demo01",
      query: "So sánh kiến trúc LangGraph và Anthropic Orchestrator–Worker",
      require_plan_approval: true,
      max_subagents: 4,
      use_ai: true,
      use_web_search: true,
      simulate_citation_demo: false,
      status: "completed",
      error: null,
      created_at: "2026-12-29T00:00:00Z",
      updated_at: "2026-12-29T00:00:03Z",
      plan: {
        complexity: "complex",
        effort_rationale: "Câu hỏi so sánh nhiều chiều → bung 3 Subagent song song.",
        research_goal: "Đối chiếu kiến trúc và hiệu năng.",
        subagents: [
          {
            subagent_id: "SA-1",
            name: "Kiến trúc Orchestrator–Worker",
            focus: "Phân tích tách context và nén ngữ cảnh",
            queries: ["Anthropic multi-agent research architecture"],
            expected_output: "Tóm tắt kèm [S#]",
          },
          {
            subagent_id: "SA-2",
            name: "Đồ thị trạng thái LangGraph",
            focus: "Phân tích checkpoint và HITL",
            queries: ["LangGraph production multi-agent"],
            expected_output: "Tóm tắt kèm [S#]",
          },
        ],
      },
      tasks: [
        {
          task_id: "PLAN",
          title: "Phân rã câu hỏi & Effort Scaling",
          description: "Lead Orchestrator",
          owner_agent: "lead_orchestrator",
          agent_label: "Lead Orchestrator",
          stage: "planning",
          status: "done",
          depends_on: [],
          model_tier: "lead",
          tool_calls: 0,
          duration_ms: 90,
          active_action: "Đẻ 2 Subagent",
          artifact_summary: "2 Subagent",
          artifact_data: {},
          started_at: null,
          finished_at: null,
        },
        {
          task_id: "SA-1",
          title: "Kiến trúc Orchestrator–Worker",
          description: "Subagent 1",
          owner_agent: "SA-1",
          agent_label: "SA-1 · Worker",
          stage: "subagent",
          status: "done",
          depends_on: ["PLAN"],
          model_tier: "worker",
          tool_calls: 2,
          duration_ms: 420,
          active_action: "Đã nén 82% ngữ cảnh",
          artifact_summary: "Nén 82%",
          artifact_data: {},
          started_at: null,
          finished_at: null,
        },
        {
          task_id: "SYNTH",
          title: "Tổng hợp Báo cáo Deep Research",
          description: "Lead Synthesizer",
          owner_agent: "lead_synthesizer",
          agent_label: "Lead Synthesizer",
          stage: "synthesis",
          status: "done",
          depends_on: ["SA-1"],
          model_tier: "lead",
          tool_calls: 0,
          duration_ms: 140,
          active_action: "Hoàn tất",
          artifact_summary: "2 mục",
          artifact_data: {},
          started_at: null,
          finished_at: null,
        },
        {
          task_id: "CITE",
          title: "Kiểm định trích dẫn độc lập",
          description: "Citation Verifier",
          owner_agent: "citation_verifier",
          agent_label: "Citation Verifier (0 AI)",
          stage: "citation",
          status: "done",
          depends_on: ["SYNTH"],
          model_tier: "code",
          tool_calls: 0,
          duration_ms: 15,
          active_action: "APPROVE 100/100",
          artifact_summary: "100/100",
          artifact_data: {},
          started_at: null,
          finished_at: null,
        },
      ],
      events: [
        {
          seq: 1,
          timestamp: "2026-12-29T00:00:00Z",
          event_type: "run_completed",
          agent_id: "lead_orchestrator",
          task_id: "",
          title: "Hoàn tất Deep Research",
          detail: "Grounding 100/100",
          payload: {},
        },
      ],
      sources: [
        {
          source_id: "S1",
          title: "How we built our multi-agent research system",
          url: "https://www.anthropic.com/engineering/built-multi-agent-research-system",
          domain: "anthropic.com",
          snippet: "Lead Agent phân rã tác vụ và Subagent nén ngữ cảnh cô lập.",
          full_excerpt: "Lead Agent spawns specialized subagents...",
          fetched_full_page: true,
          origin: "web",
          reliability: "high",
          retrieved_at: "",
          found_by_subagent: "SA-1 · Kiến trúc Orchestrator–Worker",
        },
      ],
      subagent_briefs: [
        {
          subagent_id: "SA-1",
          name: "Kiến trúc Orchestrator–Worker",
          focus: "Nén ngữ cảnh",
          compressed_summary: "Anthropic dùng Lead 70B + Subagent nén ngữ cảnh [S1].",
          key_findings: ["Subagent chạy song song ở context window cô lập [S1]."],
          evidence_quotes: [],
          gaps_found: [],
          source_ids: ["S1"],
          raw_chars_read: 5000,
          compressed_chars: 900,
          compression_ratio_pct: 82.0,
          model_used: "@cf/meta/llama-3.1-8b-instruct-fast",
          duration_ms: 420,
        },
      ],
      report_v1: null,
      citation_v1: {
        version: 1,
        decision: "APPROVE",
        grounding_score: 100,
        valid_citations: ["S1"],
        invalid_citations: [],
        unsupported_claims: [],
        claim_overlap_pct: 100,
        issues: [],
        summary: "Đạt chuẩn 100/100",
      },
      report_final: {
        version: 1,
        title: "So sánh kiến trúc Multi-Agent",
        executive_answer: "Anthropic dùng mô hình Orchestrator–Worker kết hợp nén ngữ cảnh [S1].",
        sections: [
          {
            heading: "SA-1 · Kiến trúc Orchestrator–Worker",
            content: "Tách cửa sổ ngữ cảnh giúp giảm 82% nhiễu [S1].",
            key_points: ["Mỗi Subagent nén web độc lập [S1]."],
            source_ids: ["S1"],
          },
        ],
        key_takeaways: ["Phân tầng model Lead/Worker tối ưu chi phí [S1]."],
        conflicts: [],
        limitations: [],
      },
      citation_final: {
        version: 1,
        decision: "APPROVE",
        grounding_score: 100,
        valid_citations: ["S1"],
        invalid_citations: [],
        unsupported_claims: [],
        claim_overlap_pct: 100,
        issues: [],
        summary: "Đạt chuẩn 100/100",
      },
      metrics: {
        total_duration_ms: 680,
        parallel_saved_ms: 210,
        total_tool_calls: 2,
        subagents_spawned: 2,
        followup_spawned: 0,
        revisions_triggered: 0,
        llm_calls_lead: 2,
        llm_calls_worker: 2,
        llm_used: true,
        crewai_executed: true,
        lead_model_name: "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        worker_model_name: "@cf/meta/llama-3.1-8b-instruct-fast",
        web_sources_count: 1,
        deep_pages_fetched: 1,
        raw_chars_total: 5000,
        compressed_chars_total: 900,
        compression_ratio_pct: 82.0,
      },
      markdown_report: "# Báo cáo Deep Research",
    };

    const mockFetch = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/health")) {
        return new Response(
          JSON.stringify({
            status: "ok",
            service: "may-research",
            architecture: "Anthropic Orchestrator–Worker",
            cloudflare_ai_ready: true,
            lead_model: "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
            worker_model: "@cf/meta/llama-3.1-8b-instruct-fast",
            max_subagents: 5,
          }),
        );
      }
      if (url.endsWith("/api/prompts")) {
        return new Response(
          JSON.stringify({
            prompts: [
              {
                id: "multi-agent-arch",
                category: "Kiến trúc AI",
                title: "So sánh LangGraph và Anthropic",
                query: sampleRecord.query,
              },
            ],
          }),
        );
      }
      if (url.endsWith("/api/runs")) {
        return new Response(
          JSON.stringify({
            runs: [
              {
                run_id: "res-demo01",
                query: sampleRecord.query,
                complexity: "complex",
                status: "completed",
                grounding_score: 100,
                decision: "APPROVE",
                subagents_count: 2,
                sources_count: 1,
                tasks_done: 4,
                tasks_total: 4,
                created_at: sampleRecord.created_at,
                updated_at: sampleRecord.updated_at,
              },
            ],
          }),
        );
      }
      return new Response(JSON.stringify(sampleRecord));
    });
    vi.stubGlobal("fetch", mockFetch);

    const wrapper = mount(App);
    await flushPromises();

    expect(wrapper.text()).toContain("Mây Research");
    expect(wrapper.text()).toContain("Lead Orchestrator");
    expect(wrapper.text()).toContain("SA-1");
    expect(wrapper.text()).toContain("Nén 82%");

    // Chuyển sang Báo cáo Deep Research
    const reportTab = wrapper.findAll(".view-tabs button")[1]!;
    await reportTab.trigger("click");
    expect(wrapper.text()).toContain("So sánh kiến trúc Multi-Agent");
    expect(wrapper.text()).toContain("82.0%");
    expect(wrapper.text()).toContain("100/100");

    // Mở Composer Nghiên cứu mới
    await wrapper.get(".new-run-btn").trigger("click");
    expect(wrapper.text()).toContain("Bạn muốn đội Subagent nghiên cứu sâu câu hỏi nào?");

    vi.unstubAllGlobals();
  });
});
