import type { CallDetail, Job, Report, Workspace } from "./types";

export function detail(id = "first", version = 1): CallDetail {
  return {
    id,
    title: "Kiểm tra đơn hàng",
    agent_name: "Nguyễn Thị Lan",
    duration_ms: 14000,
    revision: version,
    current_version: version,
    created_at: "2026-12-09T02:00:00Z",
    transcript: {
      version,
      source: "reference",
      engine: "fixture",
      fingerprint: "fixture",
      language: "vi",
      created_at: "",
      warnings: [],
      segments: [
        {
          id: 0,
          start: 0,
          end: 5,
          speaker: "agent",
          text: `Nội dung nguồn v${version}.`,
          flags: [],
        },
      ],
    },
    report: null,
    reports: [],
    versions: [],
    jobs: [],
    review_events: [],
  };
}

export function report(version = 1): Report {
  return {
    id: `report-${version}`,
    transcript_version: version,
    provider: "cloudflare_llm",
    engine: "fixture",
    fingerprint: "fixture",
    review_status: "draft",
    review_note: "",
    qa_score: 88,
    final_qa_score: null,
    sentiment_label: "positive",
    sentiment_score: 82,
    escalation_risk: "low",
    created_at: "",
    content: {
      summary: "Khách kiểm tra đơn hàng, nhân viên phản hồi rõ ràng.",
      speaker_labels: { "0": "agent" },
      key_points: [
        {
          text: "<script>alert(1)</script>",
          citations: [{ segment_id: 0, quote: `Nội dung nguồn v${version}.` }],
        },
      ],
      actions: [],
      decisions: [],
      agent_scorecard: {
        total_score: 88,
        grade: "Tốt",
        criteria: [
          {
            key: "greeting_politeness",
            label: "Chào hỏi & Lễ phép",
            score: 18,
            max_score: 20,
            reason: "Chào hỏi rõ ràng, lịch sự.",
            citations: [{ segment_id: 0, quote: `Nội dung nguồn v${version}.` }],
          },
        ],
        strengths: ["Giao tiếp lịch sự"],
        coaching_tips: ["Nhắc lại thời hạn giao hàng"],
      },
      customer_sentiment: {
        label: "positive",
        score: 82,
        escalation_risk: "low",
        summary: "Khách hàng hài lòng với hướng xử lý.",
        trajectory: {
          opening: "neutral",
          middle: "positive",
          closing: "positive",
        },
        signals: [
          {
            segment_id: 0,
            sentiment: "positive",
            quote: `Nội dung nguồn v${version}.`,
          },
        ],
      },
      warnings: [],
    },
  };
}

export const job: Job = {
  id: "job-1",
  kind: "summarize",
  provider: "cloudflare_llm",
  language: "vi",
  status: "running",
  error_code: "",
  error_message: "",
  duration_ms: 0,
  created_at: "",
  finished_at: "",
};

export function workspace(calls = [detail()]): Workspace {
  return {
    calls,
    samples: [],
    qa_summary: {
      total_calls: calls.length,
      analyzed_calls: 0,
      avg_qa_score: null,
      high_risk_calls: 0,
      negative_sentiment_calls: 0,
      low_qa_calls: 0,
      pending_review_calls: 0,
      reviewed_calls: 0,
    },
    capabilities: {
      ffmpeg: true,
      cloudflare: {
        ready: true,
        asr_ready: true,
        llm_ready: true,
        asr_model: "@cf/openai/whisper-large-v3-turbo",
        llm_model: "@cf/meta/llama-3.1-8b-instruct-fast",
      },
    },
  };
}
