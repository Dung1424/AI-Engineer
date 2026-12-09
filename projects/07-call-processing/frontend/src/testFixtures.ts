import type { CallDetail, Job, Report, Workspace } from "./types";
export function detail(id = "first", version = 1): CallDetail {
  return {
    id,
    title: "Kiểm tra đơn hàng",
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
          text: `Nội dung nguồn v${version}.`,
          flags: [],
        },
      ],
    },
    report: null,
    reports: [],
    versions: [],
    jobs: [],
  };
}
export function report(version = 1): Report {
  return {
    id: `report-${version}`,
    transcript_version: version,
    provider: "extractive",
    engine: "fixture",
    fingerprint: "fixture",
    review_status: "draft",
    review_note: "",
    created_at: "",
    content: {
      key_points: [
        {
          text: "<script>alert(1)</script>",
          citations: [{ segment_id: 0, quote: `Nội dung nguồn v${version}.` }],
        },
      ],
      actions: [],
      decisions: [],
      warnings: [],
    },
  };
}
export const job: Job = {
  id: "job-1",
  kind: "summarize",
  provider: "extractive",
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
    capabilities: {
      ffmpeg: true,
      whisper: { ready: true, model: "base", device: "cpu" },
      ollama: { ready: false, model: "qwen", digest: null },
      extractive: { ready: true },
    },
  };
}
