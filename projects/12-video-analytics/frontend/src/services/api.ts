import type {
  AnalysisJob,
  AnalyticsProfileId,
  ProviderStatus,
  RuleType,
  TrackerEngine,
  VideoAsset,
  WorkspaceData,
  ZoneRule,
} from "../types";

async function requestJson<T>(url: string, init?: RequestInit): Promise<T> {
  const resp = await fetch(url, init);
  if (!resp.ok) {
    let msg = `Lỗi máy chủ (${resp.status})`;
    try {
      const err = await resp.json();
      if (err?.message) msg = err.message;
      else if (err?.detail) msg = typeof err.detail === "string" ? err.detail : JSON.stringify(err.detail);
    } catch {
      // ignore
    }
    throw new Error(msg);
  }
  return (await resp.json()) as T;
}

export const api = {
  provider: () => requestJson<ProviderStatus>("/api/provider"),
  workspace: () => requestJson<WorkspaceData>("/api/workspace"),
  resetWorkspace: () => requestJson<WorkspaceData>("/api/workspace/reset", { method: "POST" }),
  uploadVideo: async (file: File, title: string, analyticsProfile?: AnalyticsProfileId) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("title", title);
    if (analyticsProfile) {
      fd.append("analytics_profile", analyticsProfile);
    }
    return requestJson<{ video: VideoAsset; workspace: WorkspaceData }>("/api/videos/upload", {
      method: "POST",
      body: fd,
    });
  },
  updateVideoProfile: (videoId: string, analyticsProfile: AnalyticsProfileId) =>
    requestJson<{ video: VideoAsset; workspace: WorkspaceData }>(
      `/api/videos/${encodeURIComponent(videoId)}/profile`,
      {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ analytics_profile: analyticsProfile }),
      },
    ),
  createRule: (
    videoId: string,
    payload: {
      name: string;
      rule_type: RuleType;
      points: [number, number][];
      target_classes: string[];
      min_dwell_sec: number;
      cooldown_sec: number;
      real_width_m?: number;
      real_length_m?: number;
      speed_limit_kmh?: number;
      color: string;
    },
  ) =>
    requestJson<{ rule: ZoneRule; video: VideoAsset; workspace: WorkspaceData }>(
      `/api/videos/${encodeURIComponent(videoId)}/rules`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      },
    ),
  deleteRule: (videoId: string, ruleId: string) =>
    requestJson<{ video: VideoAsset; workspace: WorkspaceData }>(
      `/api/videos/${encodeURIComponent(videoId)}/rules/${encodeURIComponent(ruleId)}`,
      { method: "DELETE" },
    ),
  startJob: (payload: {
    video_id: string;
    engine: TrackerEngine;
    target_fps: number;
    confidence_threshold: number;
    focus_crop?: boolean;
    use_ai_summary: boolean;
  }) =>
    requestJson<{ job: AnalysisJob; workspace: WorkspaceData }>("/api/jobs", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  deleteVideo: (videoId: string) =>
    requestJson<{ deleted_video_id: string; workspace: WorkspaceData }>(
      `/api/videos/${encodeURIComponent(videoId)}`,
      { method: "DELETE" },
    ),
  deleteAllVideos: () =>
    requestJson<{ deleted_videos: number; deleted_jobs: number; workspace: WorkspaceData }>(
      "/api/videos",
      { method: "DELETE" },
    ),
  deleteJob: (jobId: string) =>
    requestJson<{ deleted_job_id: string; workspace: WorkspaceData }>(
      `/api/jobs/${encodeURIComponent(jobId)}`,
      { method: "DELETE" },
    ),
  deleteAllJobs: () =>
    requestJson<{ deleted_jobs: number; workspace: WorkspaceData }>("/api/jobs", {
      method: "DELETE",
    }),
  getJob: (jobId: string) => requestJson<AnalysisJob>(`/api/jobs/${encodeURIComponent(jobId)}`),
  exportUrl: (jobId: string, format: "markdown" | "csv" | "json") =>
    `/api/jobs/${encodeURIComponent(jobId)}/export?format=${format}`,
};
